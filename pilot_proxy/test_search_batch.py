"""Synthetic beta authority and five independent pilot registrations."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from beta_login import INFO
from owned import extra_hits, Registered, index_saved, records
from full_discovery import ResourceIndex, discover


class Authority:
    delay = 0
    denied = None

    def __init__(self):
        self.requests = []

    def call(self, path, token):
        self.requests.append(path)
        time.sleep(self.delay)
        if path == INFO:
            return {"username": "sblack"}
        rid = path.split("/")[3]
        if "permission" in path:
            return {"permission": "view" if rid == self.denied else "owner"}
        if "sharing_status" in path:
            return {"sharing_status": "private"}
        assert "sysmeta" in path
        return dict(resource_id=rid, immutable=False, public=False, published=False, discoverable=False)


def fixture(root, atlas):
    for i in range(5):
        rid = f"{i:032x}"
        path = Path(root) / rid / "local"
        path.mkdir(parents=True)
        doc = {
            "@id": "urn:hydroshare:" + rid,
            "name": f"Example {i}",
            "creator": [{"name": "A"}],
            "keywords": ["water" if i % 2 else "rock"],
            "description": "example",
            "funding": [{"name": "Grant"}],
            "dateCreated": "2020-01-01",
        }
        (path / "dataset_metadata.json").write_text(json.dumps(doc))
    return SimpleNamespace(
        overlay=Path(root), sessions={"s": ("fixture", time.time() + 600)}, provider=Authority(), atlas=atlas
    )


class Scope(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.host = fixture(root.name, Mock())
        self.host.atlas.query_batch.side_effect = lambda docs, *args: [d["@id"] for d in docs]

    def test_pages_and_filters(self):
        def query(**kw):
            return extra_hits(self.host, "s", kw, False)

        a = query(pageSize=["2"])
        b = query(pageSize=["2"], paginationToken=[a[-1]["paginationToken"]])
        self.assertEqual(b, query(pageSize=["2"], pageNumber=["2"]))
        self.assertEqual(len({d["_id"] for d in a + b}), 4)
        self.assertEqual(len(query(keyword=["water"], fundingFunderName=["grant"])), 2)
        self.assertFalse(query(dateCreatedStart=["2021"]))

    def test_revocation(self):
        h = self.host
        h.provider.denied = "0" * 32

        def revoke(docs, *args):
            self.assertEqual(len(docs), 4)
            h.provider.denied = f"{1:032x}"
            return ["urn:hydroshare:" + "0" * 32] + [d["@id"] for d in docs]

        h.atlas.query_batch.side_effect = revoke
        hits = extra_hits(h, "s", {"term": ["example"]}, True)
        self.assertEqual([d["name"] for d in hits], ["Example 2", "Example 3", "Example 4"])

    def test_local_scope(self):
        from search_scope import Grants

        h = self.host
        h.local_search = True
        h.grants = Grants(h, "s")
        h.grants.refresh()
        h.provider.requests.clear()
        self.assertEqual(len(extra_hits(h, "s", {}, False)), 5)
        self.assertEqual(h.provider.requests, [])
        h.sessions["other"] = h.sessions["s"]
        with self.assertRaises(PermissionError):
            extra_hits(h, "other", {}, False)
        h.provider.denied = "0" * 32
        h.grants.refresh()
        self.assertEqual(len(extra_hits(h, "s", {}, False)), 4)
        h.grants.current = (0, *h.grants.current[1:])
        with self.assertRaises(PermissionError):
            extra_hits(h, "s", {}, False)
        h.grants.invalidate()
        with self.assertRaises(PermissionError):
            extra_hits(h, "s", {}, False)

    def test_failure(self):
        self.host.atlas.query_batch.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            extra_hits(self.host, "s", {}, False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        host = fixture(root, ResourceIndex(os.environ["PILOT_ATLAS"]))
        host.provider.delay = 0.02
        assert len(extra_hits(host, "s", {}, False)) == 5
        for mode in ("previous", "batch"):
            host.provider.requests.clear()
            start = time.monotonic()
            if mode == "previous":
                hits = []
                for rid in records(host):
                    app = Registered(host, "s", rid)
                    index_saved(app)
                    hits.extend(discover(app, host.atlas, {}, False))
            else:
                hits = extra_hits(host, "s", {}, False)
            assert len(hits) == 5
            print(mode, len(host.provider.requests), round(time.monotonic() - start, 3))
