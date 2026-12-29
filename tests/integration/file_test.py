"""Test actual file operations and extraction in local scientific Compose."""

from acceptance import call, until
from pathlib import Path
from uuid import uuid4

assert call("/api/config")[0]["doiMode"] == "mock"
rid = call("/api/resources", "POST", {"name": "Files " + uuid4().hex[:9]}, status=202)[
    0
]["id"]
print(rid, flush=True)
root = "/api/resources/" + rid
files = root + "/files/"
meta = root + "/file-metadata-overrides/"
src = "folder/observations.tif"
other = "copy.tif"
dest = "data/new/dem.tif"
raw = Path("tests/fixtures/test.tif").read_bytes()
_, tag = call(files + src, "PUT", raw, status=202)
match = {"If-Match": tag}
stale = {"If-Match": '"' + "0" * 32 + '"'}


def current():
    return {p["name"]: p for p in call(root + "/metadata")[0]["hasPart"]}


until(lambda: src in current())
assert call(files + src)[0] == raw
for path in [
    "a//file.txt",
    "folder/.hidden",
    "folder/%2E%2E/file",
    "folder/bad%5Cname",
]:
    call(files + path, "PUT", b"blocked", status=400)
call(files + src, "PUT", raw, status=412)
copy = {"action": "copy", "destination": other}
move = {"action": "move", "destination": dest}
call(files + src, "POST", copy, "bob", 403, **match)
call(files + src, "DELETE", user="bob", status=403, **match)
call(files + src, "POST", copy, status=412, **stale)
call(files + src, "DELETE", status=412, **stale)
if "GeoTIFF" in call("/api/config")[0]["types"]:
    call(
        meta + src, "PUT", {"bandName": "Height"}, status=202, **{"If-None-Match": "*"}
    )
call(files + src, "POST", copy, status=202, **match)
call(files + src, "POST", copy, status=412, **match)
assert call(files + other)[0] == raw
call(files + src, "POST", move, status=202, **match)
assert call(files + dest)[0] == raw
call(files + src, status=404)
until(lambda: set(current()) == {dest, other})
if "GeoTIFF" in call("/api/config")[0]["types"]:
    for name in [dest, other]:
        assert call(meta + name)[0] == {"bandName": "Height"}
        until(
            lambda: (
                current()[name]["subjectOf"]["variableMeasured"][0]["name"] == "Height"
            )
        )
call(files + other, "DELETE", status=202, **match)
until(lambda: set(current()) == {dest})
call(root + "/publish", "POST", status=202)
call(files + dest, "POST", copy, status=403, **match)
call(files + dest, "DELETE", status=403, **match)
assert call(files + dest, user=None)[0] == raw
print("PASS nested files, conditional copy/move/delete, metadata, ACL, publication")
