"""Run inside the worker. No storage connections are needed."""

import io
import json
import unittest
from unittest.mock import Mock
from repository_api.generations import Generation, merge_file, CANONICAL, encode


class Generations(unittest.TestCase):
    def test_merge(self):
        raw = {
            "subjectOf": {
                "variableMeasured": [{"name": "Temperature", "unit": "C"}],
                "name": "Extracted title",
                "keywords": [" Streamflow ", "Water"],
            }
        }
        authored = {"name": "Correction", "keywords": ["water"], "clear": ["unit"]}
        events = []

        def trace(*args):
            events.append(args)

        merged = merge_file(raw, authored, trace)["subjectOf"]
        self.assertEqual(merged["name"], "Correction")
        self.assertNotIn("unit", merged["variableMeasured"][0])
        self.assertEqual(merged["keywords"], ["water", "Streamflow"])
        self.assertTrue(any(e[1] == ["user", "extracted"] for e in events))
        authored["suppress"] = ["Streamflow"]
        raw["subjectOf"].update(
            name="Revised title", keywords=["groundwater", "streamflow"]
        )
        changed = merge_file(raw, authored, trace)["subjectOf"]
        self.assertEqual(changed["name"], "Correction")
        self.assertEqual(changed["keywords"], ["water", "groundwater"])
        self.assertEqual(merge_file(raw, {}, trace), raw)

    def test_failed_verification(self):
        client = Mock()
        previous = encode({"name": "Good", "hasPart": []})
        client.get_object.side_effect = lambda **kw: {
            "Body": io.BytesIO(previous if kw["Key"].endswith(CANONICAL) else b"{}"),
            "ETag": '"old"',
        }
        generation = Generation(client, "resource", "now")
        with self.assertRaisesRegex(ValueError, "verification"):
            generation.promote(json.loads(previous))
        for write in client.put_object.call_args_list:
            self.assertFalse(write.kwargs["Key"].endswith(CANONICAL))

    def test_missing_extraction(self):
        client = Mock()
        client.get_object.side_effect = lambda **kw: {
            "Body": io.BytesIO(
                b'{"hasPart":[{"name":"file.tif"}]}'
                if kw["Key"].endswith(CANONICAL)
                else b"{}"
            ),
            "ETag": '"old"',
        }
        generation = Generation(client, "resource", "now")
        with self.assertRaisesRegex(ValueError, "Missing extraction"):
            generation.promote({"hasPart": []})
        client.put_object.assert_not_called()


if __name__ == "__main__":
    unittest.main()
