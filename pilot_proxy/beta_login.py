"""Opt-in loopback OAuth checkpoint. No fixture routes or provider secrets in logs."""

import argparse
import base64
import hashlib
import os
import re
import secrets
import stat
import time
from contextlib import contextmanager
from datetime import datetime
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import requests

BETA = "https://beta.hydroshare.org"
CALLBACK = "http://127.0.0.1:18762/auth/callback"
ACCOUNTS = "/hsapi/user/service/accounts/s3/"
INFO = "/hsapi/userInfo/"


def require(condition):
    if not condition:
        raise PermissionError("Beta check failed")


def settings(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "r") as stream:
        mode = os.fstat(stream.fileno())
        require(stat.S_ISREG(mode.st_mode) and mode.st_uid == os.getuid() and not mode.st_mode & 0o077)
        values = {}
        for line in stream:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, value = line.strip().split("=", 1)
            require(key not in values)
            values[key] = value.strip().strip("\"'")
    fixed = {
        "OAUTH_AUTHORIZE_URL": BETA + "/o/authorize/",
        "OAUTH_TOKEN_URL": BETA + "/o/token/",
        "OAUTH_REDIRECT_URI": CALLBACK,
        "USERINFO_URL": BETA + INFO,
        "S3_CREDENTIALS_URL": BETA + ACCOUNTS,
        "S3_CREDENTIALS_EXPIRY_DAYS": "1",
    }
    for name, expected in fixed.items():
        require(values.get("HYDROSHARE_" + name, expected) == expected)
    scope = values.get("HYDROSHARE_SCOPE", "read")
    require(scope in ("read", "read write"))
    client = values["HYDROSHARE_CLIENT_ID"]
    secret = values["HYDROSHARE_CLIENT_SECRET"]
    require(client and secret and not client.startswith("<") and not secret.startswith("<"))
    return client, secret, scope


def random_id():
    return secrets.token_urlsafe(32)


class Provider:
    def __init__(self, client, secret, scope, base=BETA):
        require(base == BETA or re.fullmatch(r"http://127\.0\.0\.1:[0-9]+", base))
        self.pool = requests.adapters.HTTPAdapter(pool_maxsize=12, pool_block=True, max_retries=0)
        self.base, self.client, self.secret, self.scope = base, client, secret, scope

    def call(self, path, method="GET", expected=200, token=None, **kw):
        headers = dict(kw.pop("headers", {}))
        if token:
            headers["Authorization"] = "Bearer " + token
        # Share only transport. Credentials and cookies stay request-local.
        session = requests.Session()
        session.trust_env = False
        session.mount(self.base + "/", self.pool)
        try:
            res = session.request(
                method, self.base + path, headers=headers, allow_redirects=False, timeout=10, **kw
            )
            require(res.status_code == expected)
            return res.json() if expected != 204 else None
        finally:
            session.adapters.pop(self.base + "/")
            session.close()

    def login(self, callback, state, verifier):
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        return (
            self.base
            + "/o/authorize/?"
            + urlencode(
                dict(
                    response_type="code",
                    client_id=self.client,
                    redirect_uri=callback,
                    state=state,
                    scope=self.scope,
                    code_challenge=challenge,
                    code_challenge_method="S256",
                )
            )
        )

    def exchange(self, callback, code, verifier):
        issued = self.call(
            "/o/token/",
            "POST",
            data=dict(
                grant_type="authorization_code",
                client_id=self.client,
                client_secret=self.secret,
                code=code,
                redirect_uri=callback,
                code_verifier=verifier,
            ),
        )
        require(issued["token_type"].lower() == "bearer")
        require(set(issued.get("scope", self.scope).split()) == set(self.scope.split()))
        token = issued["access_token"]
        deadline = time.time() + min(900, int(issued["expires_in"])) - 5
        require(token and deadline > time.time())
        require(self.call(INFO, token=token).get("username") == "sblack")
        return token, deadline

    @contextmanager
    def credentials(self, rid, token, deadline, *, record=None, read_location=None):
        require(self.scope == "read write" and re.fullmatch("[0-9a-f]{32}", rid))
        require(deadline > time.time() + 60)
        require(self.call(INFO, token=token).get("username") == "sblack")
        root = "/hsapi2/resource/" + rid
        require(self.call(root + "/permission/json/", token=token)["permission"] == "owner")
        if read_location is None:
            require(self.call(root + "/sharing_status/json/", token=token)["sharing_status"] == "private")
        location = self.call("/hsapi/resource/s3/" + rid + "/", token=token)
        require(location["prefix"].rstrip("/") == rid + "/data/contents" and location["bucket"])
        if read_location is not None:
            require(
                location["bucket"] == read_location["bucket"] and location["zone"] == read_location["zone"]
            )
        require(deadline > time.time() + 30)
        if record is not None:
            record.append("private_owner_verified" if read_location is None else "read_owner_verified")
        issued = self.call(ACCOUNTS, "POST", 201, token, json={"expiry": 1})
        if record is not None:
            record.append("account_issued")
        key = issued["access_key"]
        require(re.fullmatch(r"sblack:[A-Za-z0-9_-]+", key))
        try:
            expiry = datetime.fromisoformat(issued["expiry"].replace("Z", "+00:00"))
            require(expiry.tzinfo and 5 < expiry.timestamp() - time.time() <= 86460)
            require(issued["secret_key"] and deadline > time.time())
            yield key, issued["secret_key"], min(deadline, expiry.timestamp() - 5)
        finally:
            self.call(ACCOUNTS + quote(key, safe=":"), "DELETE", 204, token)
            if record is not None:
                record.append("account_deleted")


class LoginServer(HTTPServer):
    def __init__(self, provider, port, rid=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.callback = self.origin + "/auth/callback"
        require(provider.base != BETA or self.callback == CALLBACK)
        self.provider, self.rid = provider, rid
        self.pending, self.sessions = {}, {}

    def handle_error(self, request, client_address):
        print("Local request failed", flush=True)

    def get_request(self):
        sock, peer = super().get_request()
        sock.settimeout(8)
        return sock, peer


class Handler(BaseHTTPRequestHandler):
    session_path = "/auth/"
    extra = ""

    def log_message(self, *args):
        pass

    def reply(self, status, body="", location=None, cookie=None):
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "same-origin" if self.path == "/auth/session" else "no-referrer")
        self.send_header(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if location:
            self.send_header("Location", location)
        if cookie:
            self.send_header("Set-Cookie", cookie + "; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(body.encode())

    def process(self):
        server = self.server
        try:
            require("http://" + self.headers["Host"] == server.origin)
            for cache in (server.pending, server.sessions):
                for key in list(cache):
                    if cache[key][1] <= time.time():
                        del cache[key]
            cookies = SimpleCookie(self.headers.get("cookie", ""))
            path = urlsplit(self.path)
            if self.command == "GET" and path.path == "/auth/login":
                require(not path.query and len(server.pending) < 32)
                state, verifier, binding = random_id(), random_id(), random_id()
                server.pending[state] = (binding, time.time() + 300, verifier)
                return self.reply(
                    302,
                    location=server.provider.login(server.callback, state, verifier),
                    cookie="pilot_flow=" + binding + "; Path=/auth/callback; Max-Age=300",
                )
            if self.command == "GET" and path.path == "/auth/callback":
                args = parse_qs(path.query)
                require(len(args["state"]) == 1)
                binding, expiry, verifier = server.pending.pop(args["state"][0])
                require(secrets.compare_digest(binding, cookies["pilot_flow"].value))
                require("error" not in args and len(args["code"]) == 1)
                token, deadline = server.provider.exchange(server.callback, args["code"][0], verifier)
                sid = random_id()
                server.sessions.clear()
                server.sessions[sid] = (token, deadline)
                if getattr(server, "local_search", False):
                    from search_scope import start

                    start(server, sid)
                    from raster_jobs import resume

                    resume(server, sid)
                return self.reply(
                    303,
                    location="/" if getattr(server, "home", False) else "/auth/session",
                    cookie=f"pilot_session={sid}; Path={self.session_path}; Max-Age={int(deadline - time.time())}",
                )
            sid = cookies["pilot_session"].value
            token, deadline = server.sessions[sid]
            if self.command == "GET" and path.path == "/auth/session":
                body = (
                    'Beta identity verified: sblack. <form method="post" action="/auth/logout"><but'
                    "ton>End local session</button></form>"
                )
                if server.rid:
                    body += (
                        '<form method="post" action="/auth/probe"><button>Issue '
                        "and revoke one test S3 account</button></form>"
                    )
                return self.reply(200, body + self.extra)
            require(self.command == "POST" and self.headers.get("Origin") == server.origin)
            if path.path == "/auth/logout":
                del server.sessions[sid]
                if getattr(server, "home", False):
                    server.fixture = None
                    return self.reply(303, location="/", cookie="pilot_session=; Path=/; Max-Age=0")
                return self.reply(
                    200, "Local session ended", cookie=f"pilot_session=; Path={self.session_path}; Max-Age=0"
                )
            if path.path == "/auth/probe" and server.rid:
                with server.provider.credentials(server.rid, token, deadline):
                    pass
                return self.reply(200, "Issued and revoked test account. No object requests.")
        except Exception:
            pass
        self.reply(
            403,
            "Authentication or permission check failed. Restart login. If probing, verify account cleanup.",
        )

    do_GET = do_POST = process


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--beta", required=True, action="store_true")
    parser.add_argument("--probe-s3", metavar="DISPOSABLE_RESOURCE_ID")
    args = parser.parse_args()
    try:
        provider = Provider(*settings(Path.home() / ".config/hydroshare-pilot/beta.env"))
        if args.probe_s3:
            require(provider.scope == "read write" and re.fullmatch("[0-9a-f]{32}", args.probe_s3))
        with LoginServer(provider, 18762, args.probe_s3) as host:
            print(host.origin + "/auth/login", flush=True)
            host.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError:
        raise SystemExit("Cannot start login. Check private config and port 18762 availability.") from None
    except Exception:
        raise SystemExit("Check beta client settings and requested scope.") from None
