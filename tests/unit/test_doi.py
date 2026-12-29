"""Run in the local API container. No network transport to DataCite."""

import base64
import json
import unittest
from unittest.mock import patch

import httpx
from repository_api import doi

PK = "a" * 32
DOC = {
    "name": "Water",
    "creator": "A. Scientist",
    "keywords": ["demo"],
    "description": "A sample",
}
SETTINGS = {
    "DATACITE_TEST_" + key: value
    for key, value in {
        "REPOSITORY": "test.repo",
        "PASSWORD": "dummy",
        "PREFIX": "10.12345",
        "LANDING": "https://example.invalid/repository",
        "PUBLISHER": "Example University",
    }.items()
}


class Contract(unittest.TestCase):
    def setUp(self):
        self.payload, self.auth = doi.prepare(
            PK, DOC, mode="test", settings=SETTINGS, year=2026
        )

    def test_post(self):
        calls = []

        def respond(request):
            calls.append(request)
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url), "https://api.test.datacite.org/dois")
            self.assertEqual(
                request.headers["Authorization"],
                "Basic " + base64.b64encode(b"test.repo:dummy").decode(),
            )
            self.assertEqual(request.headers["Accept"], "application/vnd.api+json")
            self.assertEqual(request.headers["Content-Type"], "application/json")
            data = json.loads(request.content)["data"]
            self.assertEqual(data["type"], "dois")
            self.assertEqual(data["relationships"]["client"]["data"]["id"], "test.repo")
            attrs = data["attributes"]
            self.assertEqual(attrs["event"], "publish")
            self.assertEqual(attrs["doi"], "10.12345/hs." + PK + "-test")
            self.assertEqual(attrs["url"], "https://example.invalid/repository/#" + PK)
            self.assertEqual(attrs["titles"], [{"title": "Water"}])
            self.assertEqual(attrs["creators"], [{"name": "A. Scientist"}])
            self.assertEqual(attrs["publicationYear"], 2026)
            self.assertEqual(attrs["publisher"]["name"], "Example University")
            self.assertEqual(attrs["types"]["resourceTypeGeneral"], "Dataset")
            self.assertEqual(attrs["subjects"], [{"subject": "demo"}])
            self.assertEqual(attrs["descriptions"][0]["description"], "A sample")
            return doi.mock_response(request)

        result = doi.deposit(
            self.payload, self.auth, transport=httpx.MockTransport(respond)
        )
        self.assertEqual(result, "10.12345/hs." + PK + "-test")
        self.assertEqual(len(calls), 1)

    def test_fail_closed(self):
        def timeout(request):
            raise httpx.ConnectTimeout("timeout")

        for case in [200, 401, 422, 500, 307, "malformed", "wrong", "draft", "timeout"]:
            with self.subTest(case=case):
                calls = []

                def respond(request):
                    calls.append(request)
                    if case == "timeout":
                        return timeout(request)
                    if case == "malformed":
                        return httpx.Response(201, content=b"invalid")
                    if case in ("wrong", "draft"):
                        data = doi.mock_response(request).json()["data"]
                        if case == "wrong":
                            data["id"] = "incorrect"
                        else:
                            data["attributes"]["state"] = "draft"
                        return httpx.Response(201, json={"data": data})
                    return httpx.Response(
                        case,
                        json=doi.mock_response(request).json(),
                        headers={"Location": "https://example.invalid/"},
                    )

                with self.assertRaises(doi.DepositError):
                    doi.deposit(
                        self.payload, self.auth, transport=httpx.MockTransport(respond)
                    )
                self.assertEqual([r.url.host for r in calls], ["api.test.datacite.org"])

    def test_configuration(self):
        for key in SETTINGS:
            with self.assertRaises(ValueError):
                doi.prepare(
                    PK, DOC, mode="test", settings={**SETTINGS, key: ""}, year=2026
                )
        for mode in ("test", "production"):
            with self.assertRaises(ValueError):
                doi.prepare(
                    PK, {"name": "water"}, mode=mode, settings=SETTINGS, year=2026
                )
        with (
            patch.object(doi, "MODE", "mock"),
            patch("httpx.HTTPTransport.handle_request", side_effect=AssertionError),
        ):
            self.assertEqual(doi.register(PK, DOC), "mock:10.0000/" + PK)


if __name__ == "__main__":
    unittest.main()
