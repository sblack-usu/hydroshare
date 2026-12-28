from beta_login import LoginServer
import unittest
import requests
from test_editor import Mock, RID, Editor, running, tempfile, Path, time


class Home(unittest.TestCase):
    def test_visibility(self):
        api = Mock()
        host = self.enterContext(running(LoginServer(api, 0)))
        host.RequestHandlerClass = Editor
        host.home = True
        host.designated = RID
        host.overlay = Path(self.enterContext(tempfile.TemporaryDirectory()))
        session = self.enterContext(requests.Session())
        session.trust_env = False

        def summary():
            return session.get(host.origin + "/pilot-session", timeout=3).json()

        self.assertEqual(summary(), {})
        session.cookies.set("pilot_session", "sample")
        host.sessions["sample"] = ("test", time.time() + 60)
        self.assertFalse(summary()["bound"])
        host.fixture = ("sample", RID, {})
        self.assertTrue(summary()["bound"])
        api.call = lambda *a, **kw: {"permission": "none"}
        self.assertEqual(summary(), {"user": "sblack"})
        self.assertEqual(session.get(host.origin + "/hsapi/discovery-atlas/search").status_code, 403)
        host.sessions["sample"] = ("test", 0)
        self.assertEqual(summary(), {})
        self.assertEqual(session.get(host.origin + "/hsapi/discovery-atlas/search").status_code, 403)
