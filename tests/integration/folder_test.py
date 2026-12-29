from acceptance import call, until
from pathlib import Path
from uuid import uuid4
import subprocess

rid = call("/api/resources", "POST", {"name": "Folder " + uuid4().hex[:8]}, status=202)[
    0
]["id"]
print(rid, flush=True)
root = "/api/resources/" + rid
files = root + "/files/"
edits = root + "/file-metadata-overrides/"
raw = Path("tests/fixtures/test.tif").read_bytes()
names = ["one.tif", "nested/two.tif"]
for name in names:
    call(files + "survey/" + name, "PUT", raw, status=202)


def current():
    return {x["name"]: x for x in call(root + "/metadata")[0]["hasPart"]}


until(lambda: len(current()) == 2)
call(
    edits + "survey/one.tif",
    "PUT",
    {"unit": "mm"},
    status=202,
    **{"If-None-Match": "*"},
)
until(
    lambda: (
        current()["survey/one.tif"]["subjectOf"]["variableMeasured"][0].get("unit")
        == "mm"
    )
)
subprocess.run(["node", "tests/ui/folder.mjs", rid], check=True)
until(lambda: set(current()) == {"final/" + n for n in names})
for name in names:
    assert call(files + "final/" + name)[0] == raw
    call(files + "survey/" + name, status=404)
    call(files + "revised/" + name, status=404)
assert call(edits + "final/one.tif")[0] == {"unit": "mm"}
until(
    lambda: (
        "final/one.tif" in current()
        and current()["final/one.tif"]["subjectOf"]["variableMeasured"][0].get("unit")
        == "mm"
    )
)
print("PASS nested bytes and overrides")
