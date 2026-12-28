import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from botocore.stub import Stubber
from check import RID, client
from beta import Beta
from reference import Reference


class Checkpoint(unittest.TestCase):
    def test_beta_contract(self):
        session = Mock()
        role = "owner"
        calls = []
        path = "/hsapi/user/service/accounts/s3/"
        routes = {
            ("GET", "/hsapi/userInfo/"): (200, {"username": "sblack"}),
            ("GET", f"/hsapi/resource/s3/{RID}/"): (
                200,
                {"bucket": "fixture", "prefix": RID + "/", "zone": "mock"},
            ),
            ("POST", path): (
                201,
                {"access_key": "sblack:fixture", "secret_key": "local", "expiry": "fixture"},
            ),
            ("DELETE", path + "sblack:fixture"): (204, None),
        }

        def request(method, url, **kw):
            self.assertFalse(kw["allow_redirects"])
            self.assertTrue(url.startswith(Beta.base + "/"))
            route = url[len(Beta.base) :]
            calls.append(method)
            if method == "POST":
                self.assertEqual(kw["json"], {"expiry": 1})
            if route == f"/hsapi2/resource/{RID}/permission/json/":
                return Mock(status_code=200, json=lambda: {"permission": role})
            status, payload = routes[method, route]
            return Mock(status_code=status, json=lambda: payload)

        session.request.side_effect = request
        api = Beta(session)
        with api.connection(RID, Beta.base, "us-east-1") as obj:
            with Stubber(obj.s3) as stub:
                target = dict(Bucket="fixture", Key=RID + "/.hsmetadata/user_metadata.json")
                body = b'{"title":"test"}'
                stub.add_response("put_object", {"ETag": '"1"'}, dict(**target, Body=body, IfNoneMatch="*"))
                obj.put_object(**target, Body=body, IfNoneMatch="*")
                stub.assert_no_pending_responses()
                role = "none"
                with self.assertRaises(PermissionError):
                    obj.get_object(**target)
        self.assertEqual(calls[-1], "DELETE")
        with self.assertRaises(PermissionError):
            with api.connection(RID, Beta.base, "us-east-1"):
                self.fail()
        self.assertEqual(calls.count("POST"), 1)

    def test_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.tif"
            subprocess.run(
                [
                    "gdal_create",
                    "-of",
                    "GTiff",
                    "-outsize",
                    "2",
                    "2",
                    "-a_srs",
                    "EPSG:4326",
                    "-a_ullr",
                    "-112",
                    "42",
                    "-111",
                    "41",
                    "-burn",
                    "7",
                    str(path),
                ],
                check=True,
            )
            data = path.read_bytes()
        source = {"demo/one.tif": data, "outside/other": b"private"}
        before = dict(source)
        s3 = client("http://127.0.0.1:1", "reader")
        audit = []
        s3.meta.events.register("before-parameter-build.s3", lambda model, **kw: audit.append(model.name))
        role, entitled = "owner", True
        app = Reference(RID, s3, lambda rid: role, lambda: entitled)
        key = "demo/one.tif"
        with Stubber(s3) as stub:
            stub.add_response(
                "list_objects_v2", {"Contents": [{"Key": key}]}, {"Bucket": "fixture", "Prefix": "demo/"}
            )
            for version in ["1", "1", "2"]:
                stub.add_response(
                    "get_object",
                    {"Body": io.BytesIO(source[key]), "VersionId": version},
                    {"Bucket": "fixture", "Key": key},
                )
            with self.assertRaises(PermissionError):
                app.register("Denied", keys=["outside/other"])
            app.register("Watershed", prefix="demo/")
            self.assertEqual(app.search("water"), ([RID], {"GeoTIFF": 1}))
            self.assertEqual(app.landing()["hasPart"][0]["bounds"], [-112, 41, -111, 42])
            if os.getenv("PRINT_ATLAS_FIXTURE") == "1":
                print("const doc = " + json.dumps(app.landing()) + ";")
            print("Local result:", app.search("water"), app.landing()["hasPart"])
            for role, entitled in [("none", True), ("owner", False)]:
                self.assertIsNone(app.landing())
                self.assertEqual(app.search("water"), ([], {}))
            entitled = True
            app.register("Explicit", keys=[key])
            app.refresh()
            self.assertEqual(app.landing()["hasPart"][0]["identifier"], "2")
            stub.assert_no_pending_responses()
            stale = app.index.copy()
            app.remove()
            self.assertFalse(app.index)
            app.index.update(stale)
            self.assertEqual(app.search("Explicit"), ([], {}))
        self.assertEqual(source, before)
        self.assertEqual(audit, ["ListObjectsV2"] + ["GetObject"] * 3)
        print("Stubbed source calls:", audit)


if __name__ == "__main__":
    unittest.main(verbosity=2)
