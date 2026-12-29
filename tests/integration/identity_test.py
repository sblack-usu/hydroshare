"""Isolated regression for path reuse, same bytes and new files carrying old overrides."""

import subprocess
from pathlib import Path
from uuid import uuid4
from acceptance import call, until

rid = call(
    "/api/resources", "POST", {"name": "Identity " + uuid4().hex[:8]}, status=202
)[0]["id"]
print(rid, flush=True)
root = "/api/resources/" + rid
files = root + "/files/"
edits = root + "/file-metadata-overrides/"
first = Path("tests/fixtures/test.tif").read_bytes()
second = subprocess.check_output(
    ["docker", "compose", "exec", "-T", "worker", "python", "-"],
    input=Path("tests/fixtures/fixture.py")
    .read_text()
    .replace("[1, 2, 3]", "[77, 82, 93]")
    .encode(),
)
assert first != second


def doc():
    return call(root + "/metadata")[0]


def parts():
    return {p["name"]: p for p in doc()["hasPart"]}


name = "slope.tif"
_, tag = call(files + name, "PUT", first, status=202)
until(lambda: name in parts())
call(
    edits + name,
    "PUT",
    {"bandName": "Old", "unit": "cm"},
    status=202,
    **{"If-None-Match": "*"},
)
until(lambda: parts()[name]["subjectOf"]["variableMeasured"][0]["name"] == "Old")
original = doc()
manifest = call(original["hs:manifest"]["@id"])[0]
call(files + name, "DELETE", status=202, **{"If-Match": tag})
until(lambda: not parts())
_, next_tag = call(files + name, "PUT", second, status=202)
until(lambda: name in parts())
assert parts()[name]["subjectOf"]["variableMeasured"][0]["name"] == "Band 1", (
    "Inherited deleted raster override"
)
assert call(edits + name, status=204) == (b"", None)
assert call(original["hs:manifest"]["@id"])[0] == manifest
call(
    edits + name,
    "PUT",
    {"unit": "old"},
    status=409,
    **{
        "If-None-Match": "*",
        "X-File-Identity": original["hasPart"][0]["hs:fileIdentity"],
    },
)
call(edits + name, "PUT", {"bandName": "New"}, status=202, **{"If-None-Match": "*"})
for action, target in [("copy", "one.tif"), ("move", "two.tif")]:
    call(
        files + name,
        "POST",
        {"action": action, "destination": target},
        status=202,
        **{"If-Match": next_tag},
    )
    until(
        lambda: (
            target in parts()
            and parts()[target]["subjectOf"]["variableMeasured"][0]["name"] == "New"
        )
    )
until(lambda: name not in parts())
call(files + name, "PUT", second, status=202)
until(lambda: name in parts())
assert parts()[name]["subjectOf"]["variableMeasured"][0]["name"] == "Band 1"
assert call(edits + name, status=204) == (b"", None)
assert len({p["hs:fileIdentity"] for p in parts().values()}) == 3
print(
    "PASS two TIFFs, delete/recreate, retained manifest, move, copy, same bytes and no inherited overrides"
)
