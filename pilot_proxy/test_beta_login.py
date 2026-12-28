import base64
import hashlib
import io
import json
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from beta_login import LoginServer, Provider, settings, ACCOUNTS, INFO

RID = "a" * 32


@contextmanager
def running(server):
    thread = threading.Thread(target=server.serve_forever, args=(0.03,))
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle_api(self):
        p = self.server
        path = urlsplit(self.path)
        status, payload, location = 200, {}, None
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if path.path == "/o/authorize/":
            p.flow = parse_qs(path.query)
            status = 302
            location = (
                p.flow["redirect_uri"][0] + "?" + urlencode(dict(code="fake-code", state=p.flow["state"][0]))
            )
        elif path.path == "/o/token/":
            p.exchanges += 1
            form = parse_qs(data.decode())
            digest = hashlib.sha256(form["code_verifier"][0].encode()).digest()
            p.valid = (
                base64.urlsafe_b64encode(digest).decode().rstrip("=") == p.flow["code_challenge"][0]
                and p.flow["code_challenge_method"] == ["S256"]
                and form["redirect_uri"] == p.flow["redirect_uri"]
                and form["client_secret"] == ["fake-secret"]
                and form["code"] == ["fake-code"]
            )
            status = p.status if p.valid else 400
            payload = dict(token_type="Bearer", access_token="fake-token", scope=p.scope, expires_in=p.ttl)
            if status == 302:
                location = "/unexpected"
        elif self.headers.get("Authorization") != "Bearer fake-token":
            status = 401
        elif path.path == INFO:
            payload = dict(username=p.user)
        elif path.path == f"/hsapi2/resource/{RID}/permission/json/":
            payload = dict(permission=p.role)
        elif path.path == f"/hsapi2/resource/{RID}/sharing_status/json/":
            payload = dict(sharing_status=p.visibility)
        elif path.path == f"/hsapi/resource/s3/{RID}/":
            payload = dict(bucket="fixture", prefix=RID + "/data/contents/")
        elif self.command == "POST" and path.path == ACCOUNTS:
            p.issued.append(json.loads(data))
            status = 201
            payload = dict(
                access_key="sblack:fake-key",
                secret_key="fake-storage",
                expiry=datetime.fromtimestamp(time.time() + p.storage_ttl, timezone.utc).isoformat(),
            )
        elif self.command == "DELETE" and path.path == ACCOUNTS + "sblack:fake-key":
            status = 204
            p.revoked += 1
        else:
            p.unexpected += 1
            status = 404
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.end_headers()
        if status != 204:
            self.wfile.write(json.dumps(payload).encode())

    do_GET = do_POST = do_DELETE = handle_api


class LoginTests(unittest.TestCase):
    def setUp(self):
        self.p = p = self.enterContext(running(HTTPServer(("127.0.0.1", 0), Fake)))
        p.scope, p.role, p.visibility, p.user = "read write", "owner", "private", "sblack"
        p.status, p.ttl, p.storage_ttl = 200, 600, 3600
        p.exchanges = p.revoked = p.unexpected = 0
        p.issued = []
        self.api = Provider("fake-client", "fake-secret", p.scope, f"http://127.0.0.1:{p.server_port}")
        self.host = self.enterContext(running(LoginServer(self.api, 0, RID)))
        self.browser = self.enterContext(requests.Session())
        self.browser.trust_env = False

    def request(self, path, method="GET", **kw):
        return self.browser.request(method, self.host.origin + path, timeout=3, allow_redirects=False, **kw)

    def start(self):
        url = self.request("/auth/login").headers["Location"]
        self.assertTrue(url.startswith(self.api.base + "/o/authorize/?"))
        location = self.browser.get(url, timeout=3, allow_redirects=False).headers["Location"]
        self.assertTrue(location.startswith(self.host.callback + "?"))
        return location[len(self.host.origin) :]

    def test_roundtrip(self):
        callback = self.start()
        r = self.request(callback + "&next=https://invalid.test")
        self.assertTrue(self.p.valid)
        self.assertEqual((r.status_code, r.headers["Location"]), (303, "/auth/session"))
        self.assertIn("HttpOnly", r.headers["Set-Cookie"])
        self.assertEqual(self.request(callback).status_code, 403)
        self.assertEqual(self.p.exchanges, 1)
        self.assertIn("sblack", self.request("/auth/session").text)
        self.assertFalse(self.p.issued)
        self.assertEqual(self.request("/auth/probe", "POST").status_code, 403)
        for path in ("probe", "logout"):
            r = self.request("/auth/" + path, "POST", headers={"Origin": self.host.origin})
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("fake-", r.text)
        self.assertEqual(self.p.issued, [{"expiry": 1}])
        self.assertEqual(self.p.revoked, 1)
        self.assertEqual(self.request("/auth/session").status_code, 403)

    def test_binding_and_expiry(self):
        callback = self.start()
        self.browser.cookies.clear()
        self.assertEqual(self.request(callback).status_code, 403)
        callback = self.start()
        self.assertEqual(self.request(callback.replace("state=", "state=wrong")).status_code, 403)
        self.host.pending.clear()
        self.assertEqual(self.request(callback).status_code, 403)
        self.assertEqual(self.p.exchanges, 0)
        self.assertEqual(self.request(self.start()).status_code, 303)
        sid = next(iter(self.host.sessions))
        self.host.sessions[sid] = ("fake-token", time.time() - 1)
        self.assertEqual(self.request("/auth/session").status_code, 403)

    def test_failure_redaction(self):
        capture = io.StringIO()
        with redirect_stderr(capture), redirect_stdout(capture):
            for key, val in [
                ("status", 302),
                ("status", 400),
                ("scope", "read write admin"),
                ("ttl", 0),
                ("user", "other"),
            ]:
                old = getattr(self.p, key)
                setattr(self.p, key, val)
                r = self.request(self.start())
                self.assertEqual(r.status_code, 403)
                self.assertNotIn("fake-", r.text + str(r.headers))
                setattr(self.p, key, old)
        self.assertEqual(self.p.unexpected, 0)
        self.assertNotIn("fake-", capture.getvalue())

    def test_credential_bounds(self):
        def probe():
            return self.api.credentials(RID, "fake-token", time.time() + 180)

        for key, val in [("visibility", "public"), ("role", "view")]:
            old = getattr(self.p, key)
            setattr(self.p, key, val)
            with self.assertRaises(PermissionError), probe():
                pass
            setattr(self.p, key, old)
        self.api.scope = "read"
        with self.assertRaises(PermissionError), probe():
            pass
        self.assertFalse(self.p.issued)
        self.api.scope = "read write"
        for ttl in (-1, 90000):
            self.p.storage_ttl = ttl
            with self.assertRaises(PermissionError), probe():
                pass
        self.p.storage_ttl = 3600
        with self.assertRaises(RuntimeError), probe() as grant:
            self.assertLessEqual(grant[2], time.time() + 180)
            raise RuntimeError()
        self.assertEqual(self.p.revoked, 3)

    def test_login_only(self):
        self.host.rid = None
        self.api.scope = self.p.scope = "read"
        self.assertEqual(self.request("/auth/login?next=https://invalid.test").status_code, 403)
        self.assertEqual(self.request(self.start()).status_code, 303)
        self.assertEqual(self.p.flow["scope"], ["read"])
        self.assertNotIn("probe", self.request("/auth/session").text)
        self.assertEqual(
            self.request("/auth/probe", "POST", headers={"Origin": self.host.origin}).status_code, 403
        )
        self.assertFalse(self.p.issued)

    def test_fake_config(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "beta.env"
            path.write_text("HYDROSHARE_CLIENT_ID=fake-client\nHYDROSHARE_CLIENT_SECRET=fake-secret\n")
            path.chmod(0o600)
            self.assertEqual(settings(path)[2], "read")
            with path.open("a") as f:
                f.write("HYDROSHARE_OAUTH_TOKEN_URL=https://invalid.test/\n")
            with self.assertRaises(PermissionError):
                settings(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
