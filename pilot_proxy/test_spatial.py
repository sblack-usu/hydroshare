import unittest
from spatial import normalize, merge_files


class Spatial(unittest.TestCase):
    def test_precedence(self):
        facts = [dict(spatialCoverage=[-112, 40, -111, 41], identifier="v1")]
        named = normalize({"spatialCoverage": {"name": "Logan"}})
        self.assertEqual(merge_files(named, facts)["spatialCoverage"]["geo"]["box"], "41 -111 40 -112")
        point = normalize({"spatialCoverage": {"geo": {"latitude": 0, "longitude": 0}}})
        self.assertEqual(merge_files(point, facts)["spatialCoverage"], point["spatialCoverage"])
        self.assertEqual(facts[0]["spatialCoverage"], [-112, 40, -111, 41])
        self.assertEqual(merge_files({}, facts)["hasPart"], facts)

    def test_invalid(self):
        for geo in (
            {"box": "0 0 5 6"},
            {"box": "90 181 -10 0"},
            {"box": "1 2 0 0", "validate_bbox": False},
            {"latitude": 93, "longitude": 0},
            {"box": "1 2 0 0", "latitude": 1},
            {"box": "1 2 0"},
        ):
            with self.assertRaises(ValueError):
                normalize({"spatialCoverage": {"geo": geo}})
