import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fake_remote import FakeRemote
from remote_store import prepare, Conflict, BASE, verify_cache


class RemoteTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.client = FakeRemote()
        self.handler = SimpleNamespace(
            server=SimpleNamespace(remote=self.client, draft={}), check_write=lambda: None
        )
        self.files = {"user_metadata.json": b"{}", "dataset_metadata.json": b"{}", "provenance.json": b"{}"}

    def test_drift(self):
        prepare(self.handler, self.root, self.files)()
        self.client.data[BASE + "external.txt"] = b"changed"
        with self.assertRaises(Conflict):
            prepare(self.handler, self.root, self.files)
        self.assertEqual(len(self.client.data), 1)
        self.assertEqual(self.client.active, 0)

    def test_uncertain(self):
        prepare(self.handler, self.root, self.files)()
        before = dict(self.client.data)
        self.handler.file_upload = (b"new", {"name": "new.txt"})
        with patch.object(self.client, "get_object", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                prepare(self.handler, self.root, self.files)
        self.assertTrue(before.items() <= self.client.data.items())
        with self.assertRaises(Conflict):
            verify_cache(self.root, self.client)
        self.assertEqual(self.client.active, 0)

    def test_listing_compatibility(self):
        from remote_store import listing, InventoryError

        page = dict(Prefix=BASE, IsTruncated=False)
        with patch.object(self.client, "list_objects_v2", return_value=page):
            self.assertEqual(listing(self.client), {})
            for key, value in [
                ("KeyCount", 1),
                ("IsTruncated", True),
                ("Prefix", "other"),
                ("NextContinuationToken", "more"),
                ("Contents", [{"Key": BASE + "x"}]),
            ]:
                with patch.dict(page, {key: value}), self.assertRaises(InventoryError):
                    listing(self.client)

    def test_pages(self):
        from remote_store import listing, InventoryError

        a = dict(
            Prefix=BASE,
            IsTruncated=True,
            NextContinuationToken="page-two",
            Contents=[dict(Key=BASE + "a", ETag="1", Size=1)],
        )
        b = dict(
            Prefix=BASE, IsTruncated=False, Contents=[dict(Key=BASE + "Basín/測定.txt", ETag="2", Size=2)]
        )
        with patch.object(self.client, "list_objects_v2", side_effect=[a, b]) as call:
            self.assertEqual(len(listing(self.client)), 2)
            self.assertEqual(call.call_args.kwargs["ContinuationToken"], "page-two")
        with patch.object(self.client, "list_objects_v2", side_effect=[a, a]), self.assertRaises(
            InventoryError
        ):
            listing(self.client)
