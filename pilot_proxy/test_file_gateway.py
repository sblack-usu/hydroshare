"""Exercise real session, delegation and S3 XML parsing without any beta connection."""

from test_beta_login import running, HTTPServer, Fake, Provider
from test_beta_s3_check import Stream
from botocore.awsrequest import AWSResponse
from local_editor import PilotServer, Editor
from remote_store import delegated, BASE, RID, BUCKET
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
from time import time
import unittest
import requests
import tempfile


class Listing(unittest.TestCase):
    def test_gateway(self):
        server = self.enterContext(running(HTTPServer(("127.0.0.1", 0), Fake)))
        server.scope, server.role, server.visibility, server.user = "read write", "owner", "private", "sblack"
        server.storage_ttl = 3600
        server.revoked = server.unexpected = 0
        server.issued = []
        api = Provider("fake-client", "fake-secret", server.scope, f"http://127.0.0.1:{server.server_port}")
        self.enterContext(patch("test_beta_login.RID", RID))
        original = api.call
        empty = False

        def call(path, *a, **kw):
            if path == "/hsapi/resource/" + RID + "/files/":
                page = kw["params"]["page"]
                name = "folder/d%C3%A9bit.txt" if page == 1 else ".hsmetadata/hidden"
                return dict(
                    count=2,
                    results=[dict(url="https://example.invalid/download/" + BASE + name, size=5)],
                    next="https://example.invalid/" if page == 1 else None,
                )
            if path.endswith("/sysmeta/"):
                return dict(
                    resource_id=RID, immutable=False, published=False, public=False, discoverable=False
                )
            if path.startswith("/hsapi/resource/s3/"):
                return dict(bucket=BUCKET, zone="hydroshare", prefix=BASE)
            return original(path, *a, **kw)

        api.call = call
        h = self.enterContext(running(PilotServer(api, 0)))
        h.home = True
        h.remote = delegated
        h.overlay = Path(self.enterContext(tempfile.TemporaryDirectory()))
        h.designated = RID
        h.RequestHandlerClass = Editor
        h.sessions["mock"] = ("fake-token", time() + 300)

        def response(request):
            u = urlsplit(request.url)
            assert request.method == "GET" and u.path.rstrip("/") == "/" + BUCKET
            assert parse_qs(u.query)["prefix"] == [BASE]
            xml = f"""<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
<Name>physical-bucket</Name><Prefix>{BASE}</Prefix><KeyCount>2</KeyCount><IsTruncated>false</IsTruncated>
              <Contents><Key>{BASE}nested/débit.txt</Key><ETag>"abc"</ETag><Size>5</Size></Contents>
              <Contents><Key>{BASE}.hsmetadata/hidden</Key><ETag>"def"</ETag><Size>3</Size></Contents>
</ListBucketResult>""".encode()
            if empty:
                xml = (
                    f"<ListBucketResult><Prefix>{BASE}</Prefix><KeyCount>0</KeyCount>"
                    "<IsTruncated>false</IsTruncated></ListBucketResult>"
                ).encode()
            return AWSResponse(request.url, 200, {"Content-Length": str(len(xml))}, Stream(xml))

        self.enterContext(patch("botocore.httpsession.URLLib3Session.send", side_effect=response))
        session = self.enterContext(requests.Session())
        session.trust_env = False
        session.cookies.set("pilot_session", "mock")

        def read():
            return session.get(h.origin + "/pilot-owned/", params={"list-type": 2, "prefix": BASE})

        r = read()
        self.assertEqual(r.status_code, 200)
        self.assertIn("nested/débit.txt", r.content.decode())
        self.assertNotIn(b"hidden", r.content)
        self.assertEqual(server.revoked, 1)
        self.assertEqual(len(server.issued), 1)
        empty = True
        result = read()
        self.assertEqual(result.status_code, 200)
        self.assertIn("folder/débit.txt", result.content.decode())
        self.assertNotIn(b"hidden", result.content)
        self.assertNotIn(b"ETag", result.content)
        self.assertEqual(server.revoked, 2)
        server.role = "none"
        self.assertEqual(read().status_code, 403)
        self.assertEqual(len(server.issued), 2)
