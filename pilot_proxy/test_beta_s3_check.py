from unittest.mock import patch
from unittest import TestCase
from botocore.awsrequest import AWSResponse
from io import BytesIO
from time import time
from test_beta_login import running, HTTPServer, Fake, Provider
import beta_s3_check as check


class Stream(BytesIO):
    def stream(self, *args, **kwargs):
        yield self.read()


class Probe(TestCase):
    def setUp(self):
        self.p = p = self.enterContext(running(HTTPServer(("127.0.0.1", 0), Fake)))
        p.scope, p.role, p.visibility, p.user = "read write", "owner", "private", "sblack"
        p.storage_ttl = 3600
        p.revoked = p.unexpected = 0
        p.issued = []
        self.api = Provider("fake-client", "fake-secret", p.scope, f"http://127.0.0.1:{p.server_port}")
        self.enterContext(patch("test_beta_login.RID", check.RID))
        original = self.api.call

        def call(path, *a, **kw):
            if path.startswith("/hsapi/resource/s3/"):
                return dict(bucket=check.BUCKET, zone="hydroshare", prefix=check.RID + "/data/contents/")
            return original(path, *a, **kw)

        self.api.call = call
        self.enterContext(patch("botocore.httpsession.URLLib3Session.send", side_effect=self.respond))
        self.saved = None
        self.urls = set()

    def respond(self, request):
        self.urls.add(request.url)
        status, body = 200, b""
        if request.method == "PUT":
            if self.saved and (request.headers.get("If-Match") != b'"first"'):
                status = 412
            else:
                self.tag = '"second"' if self.saved else '"first"'
                self.saved = request.body.read()
        else:
            body = self.saved
        return AWSResponse(
            request.url, status, {"ETag": self.tag, "Content-Length": str(len(body))}, Stream(body)
        )

    def test_probe(self):
        key = check.verify(self.api, "fake-token", time() + 500, check.RID)
        self.assertEqual(self.urls, {check.ENDPOINT + "/" + check.BUCKET + "/" + key})
        self.assertEqual(self.p.revoked, 1)
        self.assertEqual(self.p.issued, [{"expiry": 1}])

    def test_deny(self):
        self.p.role = "view"
        with self.assertRaises(PermissionError):
            check.verify(self.api, "fake-token", time() + 500, check.RID)
        self.assertFalse(self.p.issued)

    def test_failure(self):
        self.saved = b"existing"
        self.tag = '"existing"'
        with self.assertRaises(check.ClientError):
            check.verify(self.api, "fake-token", time() + 500, check.RID)
        self.assertEqual(self.p.revoked, 1)
        self.assertEqual(self.saved, b"existing")

    def test_audit(self):
        import tempfile
        import json
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "last-storage-check.json"
            key = check.audited_verify(Path(tmp), self.api, "fake-token", time() + 500, check.RID)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(key, path.read_text())
            self.assertNotIn("fake", path.read_text())
            report = json.loads(path.read_text())
            self.assertEqual(report["outcome"], "passed")
            self.assertEqual(
                report["completed"],
                [
                    "private_owner_verified",
                    "account_issued",
                    "created",
                    "readback",
                    "duplicate_rejected",
                    "stale_rejected",
                    "unchanged",
                    "conditional_update_verified",
                    "account_deleted",
                ],
            )
            with self.assertRaises(check.ClientError):
                check.audited_verify(Path(tmp), self.api, "fake-token", time() + 500, check.RID)
            report = json.loads(path.read_text())
            self.assertEqual(
                report["completed"], ["private_owner_verified", "account_issued", "account_deleted"]
            )
            self.assertNotIn("fake", path.read_text())
