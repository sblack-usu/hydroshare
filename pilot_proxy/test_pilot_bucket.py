"""Real boto3 against an in-process, loopback-only conditional object fixture."""

from pathlib import Path
import tempfile
import unittest
import os
from unittest.mock import patch
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
import test_owned
from test_owned import A
from test_beta_login import running
from pilot_bucket import config, Conflict
from owned import Registered, extra_hits


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, status, body=b"", digest=None):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        if digest:
            self.send_header("x-amz-meta-sha256", digest)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlsplit(self.path)
        if u.path.rstrip("/") == "/pilot-test":
            prefix = parse_qs(u.query)["prefix"][0]
            items = "".join(
                "<Contents><Key>" + k + "</Key></Contents>" for k in self.server.data if k.startswith(prefix)
            )
            return self.send(
                200,
                (
                    "<ListBucketResult><IsTruncated>false</IsTruncated>" + items + "</ListBucketResult>"
                ).encode(),
            )
        key = u.path.removeprefix("/pilot-test/")
        if key not in self.server.data:
            return self.send(404)
        self.send(200, *self.server.data[key])

    def do_PUT(self):
        key = self.path.removeprefix("/pilot-test/")
        if self.headers.get("If-None-Match") != "*" or key in self.server.data:
            return self.send(412)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.data[key] = (body, self.headers["x-amz-meta-sha256"])
        self.send(200)


class Bucket(unittest.TestCase):
    def setUp(self):
        self.s3 = self.enterContext(running(HTTPServer(("127.0.0.1", 0), Fixture)))
        self.s3.data = {}
        self.enterContext(
            patch.dict(
                os.environ,
                dict(
                    PATH=os.environ["PATH"],
                    PILOT_STORE="s3",
                    PILOT_STORE_BUCKET="pilot-test",
                    PILOT_STORE_PREFIX="isolated/v1",
                    PILOT_STORE_ACCESS_KEY_ID="synthetic",
                    PILOT_STORE_SECRET_ACCESS_KEY="fixture",
                    PILOT_STORE_ENDPOINT="http://127.0.0.1:" + str(self.s3.server_port),
                ),
                clear=True,
            )
        )
        self.t = test_owned.Owned()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.h = self.t.h
        self.h.pilot_store = config()
        self.h.pilot_store.restore(self.h.overlay)

    def restart(self):
        self.h.overlay = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.h.pilot_store = config()
        self.h.pilot_store.restore(self.h.overlay)

    def register(self):
        return self.t.session.post(
            self.h.origin + "/pilot-resources/" + A + "/register",
            headers={"Origin": self.h.origin, "X-Pilot-Register": A},
        ).status_code

    def test_restart(self):
        t = self.t
        self.h.remote.data[A + "/data/contents/basin.txt"] = b"stream bytes"
        before = dict(self.h.remote.data)
        self.assertEqual(self.register(), 200)
        self.assertEqual(self.h.remote.data, before)
        self.assertEqual(len(self.s3.data), 1)
        stale = self.h.pilot_store
        self.restart()
        self.assertEqual(Registered(self.h, "fixture", A).landing()["hasPart"][0]["name"], "basin.txt")
        self.assertEqual(len(extra_hits(self.h, "fixture", {}, False)), 1)
        self.assertEqual(self.h.remote.data, before)
        self.assertEqual(t.save(A, t.session.get(t.url(A)), name="Persisted"), 200)
        self.assertEqual(len(self.s3.data), 2)
        self.assertEqual(self.h.remote.data, before)
        with self.assertRaises(Conflict):
            stale.check(A)
        self.restart()
        self.assertEqual(t.session.get(t.url(A)).json()["name"], "Persisted")
        self.assertEqual(len(extra_hits(self.h, "fixture", {}, False)), 1)
        self.t.api.revoked = True
        self.assertEqual(extra_hits(self.h, "fixture", {}, False), [])

    def test_migration(self):
        store = self.h.pilot_store
        self.h.pilot_store = None
        self.assertEqual(self.register(), 200)
        with self.assertRaises(PermissionError):
            store.restore(self.h.overlay)
        store.import_one(self.h.overlay, A)
        with self.assertRaises(PermissionError):
            store.import_one(self.h.overlay, A)
        self.restart()
        self.assertEqual(Registered(self.h, "fixture", A).landing()["name"], "Owned sample 2")
        self.assertFalse(self.h.remote.data)

    def test_failure(self):
        with patch.object(self.h.pilot_store, "save", side_effect=OSError):
            self.assertNotEqual(self.register(), 200)
        self.assertFalse((self.h.overlay / A / "local").exists())
        self.assertFalse(self.h.remote.data)

    def test_bad_snapshot(self):
        self.assertEqual(self.register(), 200)
        key = next(iter(self.s3.data))
        self.s3.data[key] = (b"{}", self.s3.data[key][1])
        with self.assertRaises(PermissionError):
            self.restart()
        self.assertFalse((self.h.overlay / A).exists())
