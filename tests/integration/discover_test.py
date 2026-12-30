"""Create synthetic samples and exercise the Vue API, including post-revoke visibility."""

from uuid import uuid4
from acceptance import call, until
from pathlib import Path

prefix = "/api/discover/"
token = "Canyon" + uuid4().hex[:8]
scientific = "GeoTIFF" in call("/api/config")[0]["types"]
doc = {
    "name": token + " • Elevation survey",
    "description": "Field observations and elevation samples.",
    "creator": [{"@type": "Person", "name": "Ada Rivera"}],
    "contributor": [{"name": "Alex Chen"}],
    "keywords": ["terrain", token],
    "funding": [{"name": "Elevation survey", "funder": {"name": "Mountain Institute"}}],
    "relation": [
        {"name": "Related field notes", "url": "https://example.org/survey"},
        {"name": "This resource updates and replaces a previous version", "url": "https://example.org/previous"},
    ],
    "additionalProperty": [{"name": "Station", "value": "Upper reach"}],
    "temporalCoverage": {
        "startDate": "2020-01-01T00:00:00Z",
        "endDate": "2022-12-31T00:00:00Z",
    },
}
if not scientific:
    doc["spatialCoverage"] = {
        "geo": {"@type": "GeoCoordinates", "latitude": 41, "longitude": -112}
    }
rid = call("/api/resources", "POST", doc, status=202)[0]["id"]
print(rid, token, flush=True)
root = "/api/resources/" + rid
call(root + "/files/elevation.tif", "PUT", Path("tests/fixtures/test.tif").read_bytes(), status=202)
until(lambda: call(root + "/metadata")[0]["hasPart"])
query = "?term=" + token


def results(extra="", user="asdf"):
    return call(prefix + "search" + query + extra, user=user)[0]


until(lambda: results())
for extra in [
    "keyword=terrain",
    "creatorName=Chen",
    "fundingFunderName=Mountain",
    "creativeWorkStatus=Private",
    "dataCoverageStart=2019&dataCoverageEnd=2023",
    "dateCreatedStart=2010",
    "contentType=file",
    "associatedMediaName=elevation",
]:
    assert results("&" + extra), extra
for extra in [
    "keyword=other",
    "creatorName=unknown",
    "publishedStart=2000",
    "dataCoverageStart=2024",
    "dateCreatedEnd=2010",
]:
    assert not results("&" + extra), extra
facets = call(prefix + "facets" + query)[0]
assert facets["total"] == [{"count": 1}]
assert ("GeoTIFF" in str(facets)) == scientific
if scientific:
    assert results("&contentType=GeoTIFF")
else:
    call(prefix + "search?contentType=GeoTIFF", status=400)
acl = "/api/resources/" + rid + "/access/"
call(acl, "PUT", {"group_id": "researchers", "privilege": 3}, status=202)
assert results(user="bob")
assert call(prefix + "typeahead" + query, user="bob")[0]
call(acl + "?group_id=researchers", "DELETE", status=202)
for who in ("bob", None):
    assert not results(user=who)
    assert not any(call(prefix + "facets" + query, user=who)[0].values())
    assert not call(prefix + "typeahead" + query, user=who)[0]
print("PASS Discover search, filters, facets and revocation")
