from pathlib import Path
from unittest.mock import patch
import test_pilot_bucket
from test_owned import A
from owned import Registered
from raster_jobs import run, enqueue, FAILED

RASTER = Path(__file__).resolve().parents[2] / "metadata-extractor/tests/test_files/rasters/logan1.tif"


class Raster(test_pilot_bucket.Bucket):
    def test_raster_restart(self):
        key = A + "/data/contents/fixture.tif"
        self.h.remote.data[key] = RASTER.read_bytes()
        before = dict(self.h.remote.data)
        self.assertEqual(self.register(), 200)
        enqueue(self.h, "fixture", A).result(16)
        self.assertEqual(len(self.s3.data), 2)
        self.restart()
        doc = Registered(self.h, "fixture", A).landing()
        part = doc["hasPart"][0]
        self.assertEqual(part["subjectOf"]["dimensions"][0]["shape"], 110)
        self.assertEqual(doc["spatialCoverage"]["geo"]["box"], part["spatialCoverage"]["geo"]["box"])
        with patch("raster_jobs.probe") as called:
            run(self.h, "fixture", A)
            called.assert_not_called()
        self.assertEqual(len(self.s3.data), 2)
        self.assertEqual(self.h.remote.data, before)

    def test_revoked_and_drift(self):
        key = A + "/data/contents/fixture.tiff"
        self.h.remote.data[key] = RASTER.read_bytes()
        with patch("raster_jobs.enqueue"):
            self.assertEqual(self.register(), 200)
        self.t.api.revoked = True
        with self.assertRaises(PermissionError):
            run(self.h, "fixture", A)
        self.assertEqual(len(self.s3.data), 1)
        self.t.api.revoked = False
        self.h.remote.data[key] = b"changed"
        with patch("raster_jobs.probe") as called:
            run(self.h, "fixture", A)
            called.assert_not_called()
        doc = Registered(self.h, "fixture", A).landing()
        self.assertEqual(doc["hasPart"][0]["description"], FAILED)
        self.assertNotIn("spatialCoverage", doc)

    def test_catalog(self):
        data = RASTER.read_bytes()
        call = self.t.api.call

        def api(path, **kw):
            if path.endswith("/files/"):
                return dict(
                    count=1,
                    next=None,
                    results=[dict(url="/resource/" + A + "/data/contents/catalog.tif", size=len(data))],
                )
            return call(path, **kw)

        self.t.api.call = api
        with patch("raster_jobs.catalog_bytes", return_value=data) as fetch:
            self.assertEqual(self.register(), 200)
            enqueue(self.h, "fixture", A).result(16)
            fetch.assert_called_once()
        self.assertFalse(self.h.remote.data)
        self.assertIn("GeoTIFF", Registered(self.h, "fixture", A).landing()["hasPart"][0]["description"])
