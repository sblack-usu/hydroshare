from beta_login import LoginServer

"""Loopback only. No beta credentials, servers, files or database required."""

import json
import tempfile
import time
import unittest
from pathlib import Path
import requests
from test_editor import Mock, Editor, FakeRemote, RID, running

A, B = "c" * 32, "e" * 32


class API(Mock):
    revoked = False
    status = "private"
    station = "Valley"

    def call(self, path, *args, **kw):
        assert not args and kw.get("method", "GET") == "GET"
        assert not path.endswith("/" + A + "/json/")
        if path.endswith("/permission/json/") and self.revoked:
            return dict(permission="view")
        if path.endswith("/sharing_status/json/"):
            return dict(sharing_status=self.status)
        if path.endswith("/scimeta/custom/"):
            return {"Station": self.station}
        return super().call(path, *args, **kw)


class Owned(unittest.TestCase):
    def setUp(self):
        self.api = API()
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        h = self.enterContext(running(LoginServer(self.api, 0)))
        self.h = h
        h.RequestHandlerClass = Editor
        h.designated = RID
        h.remote = FakeRemote()
        h.home = True
        h.overlay = self.root
        h.atlas = None
        self.session = self.enterContext(requests.Session())
        self.session.trust_env = False
        self.session.cookies.set("pilot_session", "fixture")
        h.sessions["fixture"] = ("mock", time.time() + 180)

    def url(self, rid):
        return self.h.origin + "/pilot-owned/" + rid + "/.hsmetadata/user_metadata.json"

    def save(self, rid, res, **kw):
        headers = {
            "Origin": self.h.origin,
            "If-Match": res.headers["ETag"],
            "x-amz-meta-pilot-exclusive": rid,
        }
        return self.session.put(self.url(rid), headers=headers, json={**res.json(), **kw}).status_code

    def test_download_denied(self):
        key = A + "/data/contents/file.txt"
        self.h.remote.data[key] = b"private"
        url = self.h.origin + "/pilot-owned/" + key
        self.assertEqual(self.session.get(url).content, b"private")
        self.api.revoked = True
        self.assertEqual(self.session.get(url).status_code, 403)
        self.session.cookies.clear()
        self.assertEqual(self.session.get(url).status_code, 403)

    def test_boundary(self):
        req = self.session
        a = req.get(self.url(A))
        b = req.get(self.url(B))
        self.assertEqual(a.status_code, 200)
        self.assertNotEqual(a.headers["ETag"], b.headers["ETag"])
        self.assertEqual(self.save(B, a), 412)
        self.assertEqual(self.save(A, a, name=""), 400)
        self.assertEqual(self.save(A, a, provider={}), 403)
        self.assertEqual(
            req.put(
                self.url(A), headers={"Origin": self.h.origin, "If-Match": a.headers["ETag"]}, json=a.json()
            ).status_code,
            403,
        )
        self.api.station = "Drift"
        self.assertEqual(self.save(A, a), 412)
        self.assertFalse(list(self.root.iterdir()))
        self.assertFalse(self.h.remote.data)
        a = req.get(self.url(A))
        original = A + "/data/contents/existing.csv"
        self.h.remote.data[original] = b"original"
        self.assertEqual(self.save(A, a, name="First"), 200)
        self.assertEqual(self.save(A, a, name="stale"), 412)
        self.assertEqual(req.get(self.url(A)).json()["name"], "First")
        self.assertEqual(req.get(self.url(B)).json()["name"], "Inventory sample")
        self.assertFalse((self.root / B).exists())
        self.assertEqual(self.h.remote.data[original], b"original")
        self.assertEqual(self.h.remote.data, {original: b"original"})
        version = self.root / A / (self.root / A / "current").read_text()
        self.assertEqual(json.loads((version / "provenance.json").read_bytes())["changed_fields"], ["name"])
        self.assertEqual(
            json.loads((version / "dataset_metadata.json").read_bytes())["additionalProperty"][0]["value"],
            "Drift",
        )
        updated = req.get(self.url(A))
        self.assertEqual(self.save(A, updated, name="Next"), 200)
        self.assertEqual(self.save(A, updated, name="stale"), 412)
        updated = req.get(self.url(A))
        self.h.remote.data[original] = b"external"
        self.assertEqual(self.save(A, updated, name="Conflict"), 412)
        self.assertEqual(req.get(self.url(A)).json()["name"], "Next")
        self.api.revoked = True
        self.assertEqual(req.get(self.url(A)).status_code, 403)
        self.assertEqual(self.save(A, updated), 403)
        self.assertEqual(req.get(self.h.origin + "/hsapi/discovery-atlas/search").json(), [])
        self.assertEqual(self.h.remote.active, 0)

    def test_eligibility_reasons(self):
        from owned import edit_restriction

        valid = dict(public=False, immutable=False, published=False, discoverable=False)
        self.assertEqual(edit_restriction(valid, "private"), "")
        for flag in valid:
            self.assertIn(flag, edit_restriction({**valid, flag: True}, "private").lower())
            self.assertIn("could not confirm", edit_restriction({**valid, flag: None}, "private"))
        self.assertTrue(edit_restriction(valid, "unknown"))
        for status in ("public", "published", "discoverable"):
            self.api.status = status
            summary = self.session.get(self.h.origin + "/pilot-session?owned=" + B).json()
            self.assertFalse(summary["editable"])
            self.assertIn(status, summary["reason"].lower())
        self.assertFalse(list(self.root.iterdir()))
        self.assertFalse(self.h.remote.data)

    def test_publication(self):
        for status in ("published", "public", "discoverable"):
            self.api.status = status
            self.assertEqual(self.session.get(self.url(B)).status_code, 403)
            view = self.url(B).replace(".hsmetadata/user_metadata", ".hsjsonld/dataset_metadata")
            self.assertEqual(self.session.get(view).json()["creativeWorkStatus"]["name"].lower(), status)
        self.assertFalse(list(self.root.iterdir()))
        self.assertFalse(self.h.remote.data)

    def test_local_then_upload(self):
        req = self.session
        base = A + "/data/contents/"
        original = base + "original.txt"
        self.h.remote.data[original] = b"unchanged"
        self.h.remote.data[base + ".hsmetadata/existing.json"] = b"untouched"
        baseline = dict(self.h.remote.data)
        view = self.h.origin + "/pilot-owned/" + A + "/data/contents/"
        headers = {"Origin": self.h.origin, "X-Pilot-Register": A}
        link = self.h.origin + "/pilot-resources/" + A + "/register"
        self.assertEqual(req.post(link, headers=headers).status_code, 200)
        self.assertEqual(self.h.remote.data, baseline)
        self.assertFalse((self.root / A / "current").exists())
        self.assertTrue((self.root / A / "local/dataset_metadata.json").exists())
        self.assertEqual(req.get(view + "original.txt").content, b"unchanged")
        self.assertEqual(req.get(view + ".hsmetadata/hidden").status_code, 403)

        def upload(name):
            tag = req.get(self.url(A)).headers["ETag"]
            return req.put(
                view + name,
                data=b"test",
                headers={
                    "Origin": self.h.origin,
                    "X-Pilot-Revision": tag,
                    "If-None-Match": "*",
                    "x-amz-meta-pilot-exclusive": A,
                },
            ).status_code

        self.assertEqual(upload("original.txt"), 412)
        self.assertEqual(self.h.remote.data, baseline)
        self.assertEqual(upload("new.txt"), 200)
        self.assertEqual(upload("new.txt"), 412)
        self.assertEqual(self.h.remote.data[original], b"unchanged")
        self.assertEqual(self.h.remote.data[base + "new.txt"], b"test")
        self.assertEqual(self.h.remote.data, {**baseline, base + "new.txt": b"test"})
        self.assertEqual(self.h.remote.active, 0)
        self.assertTrue((self.root / A / "current").exists())
        self.api.revoked = True
        self.assertEqual(req.get(view + "new.txt").status_code, 403)

    def test_register_then_save(self):
        req = self.session
        url = self.h.origin + "/pilot-resources/" + B + "/register"
        headers = {"Origin": self.h.origin, "X-Pilot-Register": B}
        self.assertEqual(req.post(url, headers=headers).status_code, 200)
        self.assertFalse(self.h.remote.data)
        self.assertNotEqual(req.post(url, headers=headers).status_code, 200)
        self.assertFalse(self.h.remote.data)
        before = req.get(self.url(B))
        self.assertEqual(self.save(B, before, name="Transition"), 200)
        self.assertFalse(self.h.remote.data)
        self.assertEqual(req.get(self.url(B)).json()["name"], "Transition")
