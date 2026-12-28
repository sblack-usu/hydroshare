"""Permission recheck at query time, including when access changes mid-search."""

from unittest import TestCase, main
from unittest.mock import Mock
from full_discovery import discover
from reference import Reference


class Visibility(TestCase):
    def test_denied_before_and_after_index_read(self):
        for hints in (False, True):
            for role, source in (("none", True), ("owner", False)):
                app = Reference("demo", None, lambda rid: role, lambda: source)
                app.manifest = ("test", None, ["demo/example.tif"])
                app.canonical = {"name": "test"}
                index = Mock()
                self.assertEqual(discover(app, index, {"term": ["test"]}, hints), [])
                index.matches.assert_not_called()
                app.permission = lambda rid: "owner"
                app.entitled = lambda: True

                def revoke(*args):
                    app.permission = lambda rid: role
                    app.entitled = lambda: source
                    return True

                index.matches.side_effect = revoke
                self.assertEqual(discover(app, index, {"term": ["test"]}, hints), [])
                index.matches.assert_called_once()


if __name__ == "__main__":
    main()
