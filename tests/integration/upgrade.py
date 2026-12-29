"""Seed on 88022a77d, then verify on the split release with the same disposable volumes."""

import hashlib
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
from acceptance import call, until

assert os.environ["COMPOSE_PROJECT_NAME"].startswith("hs-compat-lab-")
mode, state = sys.argv[1], Path(sys.argv[2])
science = call("/api/config")[0]["profile"] == "scientific"
payload = Path("tests/fixtures/test.tif").read_bytes()
name = "folder/elevation.tif"
if mode == "seed":
    rid = call(
        "/api/resources",
        "POST",
        {"name": "Upgrade fixture", "creator": "Sample lab"},
        status=202,
    )[0]["id"]
else:
    saved = json.loads(state.read_text())
    rid = saved["rid"]
root = "/api/resources/" + rid


def read(path, **kwargs):
    return call(root + path, **kwargs)[0]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def full():
    return read("/metadata")


def part():
    return next(p for p in full()["hasPart"] if p["name"] == name)


if mode == "seed":
    call(root + "/files/" + name, "PUT", payload, status=202)
    call(root + "/access/", "PUT", {"user_id": "bob", "privilege": 3}, status=202)
    until(lambda: full().get("hasPart"))
    if science:
        call(
            root + "/file-metadata-overrides/" + name,
            "PUT",
            {"bandName": "Historical snow"},
            status=202,
            **{"If-None-Match": "*"},
        )
        until(
            lambda: (
                part()["subjectOf"]["variableMeasured"][0]["name"] == "Historical snow"
            )
        )
    old = full()
    gen = old["hs:generation"]
    detail = read("/generations/" + gen)
    assert "traceRoot" not in detail
    state.write_text(
        json.dumps(
            dict(
                rid=rid,
                gen=gen,
                doc=digest(old),
                detail=digest(detail),
                part=digest(part()),
            )
        )
    )
    print("PASS persisted legacy seed", rid, gen)
    sys.exit()


def refs(summary):
    assert "hasPart" not in summary and summary["hs:fileCount"] == 1
    result = []
    for kind, node in zip(("files", "types"), summary["subjectOf"][:2]):
        link = urlsplit(node["@id"])
        assert (
            link.scheme == "https"
            and link.netloc == "127.0.0.1:" + os.environ["SNAPSHOT_PORT"]
        )
        assert (
            link.path == root + "/inventory/" + kind
            and link.query == "generation=" + summary["hs:generation"]
        )
        result.append(link.path + "?" + link.query)
    assert len(result) == 2
    return result


def edit(value):
    body, etag = call(root + "/authored")
    call(
        root + "/authored",
        "PUT",
        {**body, "description": value},
        status=202,
        **{"If-Match": etag},
    )
    until(lambda: full().get("description") == value)


def check_history():
    assert digest(read("/generations/" + saved["gen"])) == saved["detail"]
    assert digest(read("/metadata?generation=" + saved["gen"])) == saved["doc"]
    assert read("/files/" + name) == payload
    assert digest(part()) == saved["part"]
    if science:
        assert part()["subjectOf"]["variableMeasured"][0]["name"] == "Historical snow"


check_history()
if mode == "verify":
    assert digest(full()) == saved["doc"]
a = read("/summary")
linked = refs(a)
old = [call(link)[0] for link in linked]
assert read("/files/" + name, user="bob") == payload
assert read("/summary", user="bob") == a
edit("Revision B " + a["hs:generation"])
b = read("/summary")
assert read("/generations/" + b["hs:generation"])["predecessor"] == a["hs:generation"]
assert [call(link)[0] for link in linked] == old
assert read("/summary?generation=" + a["hs:generation"]) == a
check_history()
b_links = refs(b)
b_docs = [call(link)[0] for link in b_links]
edit("Revision C " + b["hs:generation"])
c = read("/summary")
assert b["hs:generation"] != c["hs:generation"]
assert [x["hs:indexDigest"] for x in b["subjectOf"]] == [
    x["hs:indexDigest"] for x in c["subjectOf"]
]
assert [call(link)[0] for link in b_links] == b_docs
for link in refs(c):
    call(link, user="bob")
call(root + "/access/?user_id=bob", "DELETE", status=202)
for link in linked + b_links + refs(c):
    call(link, user="bob", status=403)
check_history()
print(
    "PASS preserved old metadata, provenance, bytes, grants, A/B/C pins, index reuse and revocation"
)
