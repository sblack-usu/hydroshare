import unittest
import time
from my_resources import listing
from test_editor import Mock, RID


class API(Mock):
    def call(self, path, *a, **kw):
        if path == "/hsapi/userInfo/":
            return dict(username="sblack", id=42)
        if path == "/my-resources/":
            raise PermissionError()
        if path == "/hsapi/resource/":
            self.query = kw["params"]
            return {
                "results": [
                    dict(resource_id=i * 32, resource_title="Demo " + i, abstract="omit") for i in "abcdef"
                ],
                "next": "https://invalid.example/",
            }
        rid = path.split("/")[3][0]
        if "permission" in path:
            return dict(permission=dict(a="owner", b="view", c="edit", d="none", e="view", f="view")[rid])
        if path.endswith("/access/"):
            return dict(
                users=[{"user": 42}] if rid in "bf" else [], groups=[{"group": 99}] if rid in "cf" else []
            )
        raise AssertionError()


class Tests(unittest.TestCase):
    def read(self, cat):
        api = API()
        page = listing(api, "test", time.time() + 30, dict(category=[cat], page=["2"], term=["Demo"]), RID)
        self.assertTrue(page["more"])
        self.assertEqual(api.query["page"], 2)
        self.assertEqual(api.query["full_text_search"], "Demo")
        self.assertNotIn("abstract", str(page))
        self.assertNotIn("99", str(page))
        return "".join(row["id"][0] for row in page["rows"])

    def test_permissions(self):
        self.assertEqual(self.read("owned"), "a")
        for cat in ("shared", "direct", "group", "accessible"):
            with self.assertRaises(PermissionError):
                self.read(cat)

    def test_expired(self):
        with self.assertRaises(PermissionError):
            listing(API(), "test", 0, {}, RID)

    def test_selected(self):
        from beta_page import private

        class Status(API):
            def call(self, path, *a, **kw):
                if "sharing_status" in path:
                    return dict(sharing_status=self.status)
                return super().call(path, *a, **kw)

        api = Status()
        for status in ("public", "published", "discoverable", "private"):
            api.status = status
            for i in "abcdef0":
                result = listing(api, "test", time.time() + 30, dict(selected=[i * 32]), RID)
                self.assertEqual(api.query["owner"], "sblack")
                self.assertEqual([r["id"] for r in result["rows"]], ["a" * 32] if i == "a" else [])
                self.assertFalse(any(r["pilot"] for r in result["rows"]))
            if status != "private":
                with self.assertRaises(PermissionError):
                    private(api, "test", "a" * 32)
            with self.assertRaises(PermissionError):
                private(api, "test", "b" * 32)
