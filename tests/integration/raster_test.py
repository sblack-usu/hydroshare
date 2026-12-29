"""Run in the isolated scientific Compose project with a local Chromium build."""

from pathlib import Path
import subprocess
from uuid import uuid4
from acceptance import call, until

assert call("/api/config")[0]["profile"] == "scientific"
rid = call("/api/resources", "POST", {"name": "Raster " + uuid4().hex[:8]}, status=202)[
    0
]["id"]
root = "/api/resources/" + rid
key = root + "/files/elevation.tif"
edits = root + "/file-metadata-overrides/elevation.tif"
print(rid, flush=True)
call(key, "PUT", Path("tests/fixtures/test.tif").read_bytes(), status=202)


def doc():
    return call(root + "/metadata")[0]


def part():
    return doc()["hasPart"][0]


def band():
    return part()["subjectOf"]["variableMeasured"][0]["name"]


def trace():
    return call(doc()["hs:manifest"]["@id"])[0]


def ui(action):
    subprocess.run(["node", "tests/ui/raster.mjs", rid, action], check=True)


until(lambda: doc()["hasPart"])
assert band() == "Band 1"
assert call(edits, status=204) == (b"", None)
call(root + "/file-metadata-overrides/absent.tif", status=404)
call(edits, "PUT", {"sha256": "spoof"}, status=422, **{"If-None-Match": "*"})
call(edits, "PUT", {}, status=428)
call(edits, user="bob", status=403)
ui("override")
assert band() == "Snow depth"
auth, tag = call(edits)
assert auth == {"bandName": "Snow depth"}, auth
call(edits, "PUT", {}, status=412, **{"If-None-Match": "*"})
call(edits, "PUT", {}, status=412, **{"If-Match": '"' + "0" * 32 + '"'})
current = doc()
manifest = trace()
scope = part()["hs:scope"]
assert (
    manifest["inputs"][scope + ":extracted"]["value"]["subjectOf"]["variableMeasured"][
        0
    ]["name"]
    == "Band 1"
)
assert manifest["inputs"][scope + ":user"]["value"] == auth
assert current["@context"][1]["prov"] == "http://www.w3.org/ns/prov#"
value = next(t for t in manifest["values"] if t["hs:field"].endswith("band:1/name"))
assert value["hs:selection"] == "overridden" and value["hs:superseded"]
assert value["prov:wasGeneratedBy"] == current["prov:wasGeneratedBy"]
call("/api/resources/" + rid + "/share/view/user/bob/", "POST", status=204)
call(current["hs:manifest"]["@id"], user="bob", status=403)
call(edits, "PUT", {}, user="bob", status=403, **{"If-Match": tag})
subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "worker",
        "python",
        "-c",
        f'from repository_api.jobs import extract,DATA;extract.delay(DATA,"{rid}/data/contents/elevation.tif")',
    ],
    check=True,
)
until(lambda: doc()["hs:generation"] != current["hs:generation"])
assert band() == "Snow depth"
assert trace()["predecessor"] == current["hs:generation"]
ui("reset")
assert band() == "Band 1" and call(edits)[0] == {}
assert call(current["hs:manifest"]["@id"])[0] == manifest
print(
    "PASS raw input, source links, protected grants, stale edits, re-extraction, reset and retained manifest"
)
assert manifest["inputs"][scope + ":user"]["receipt"]["user_id"]
assert call("/api/config")[0]["doiMode"] == "mock"
call(root + "/publish", "POST", status=202)
until(lambda: doc()["creativeWorkStatus"] == "Published")
public = call(root + "/metadata", user=None)[0]
assert ".hsmetadata/" not in str(public) and "user_id" not in str(public)
call(public["hs:manifest"]["@id"], user=None, status=403)
call(edits, user=None, status=403)
call(edits, "PUT", {"unit": "cm"}, status=403, **{"If-Match": call(edits)[1]})
print("PASS public privacy, actor receipt and freeze")
