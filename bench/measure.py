"""Time one real queued sync after draining extraction in a single-resource test."""

import sys
import time
from pathlib import Path
from bench.run import (
    GENERIC,
    db,
    name,
    clock,
    report,
    wait,
    http,
)
from repository_api.settings import META, DATA, CANONICAL
from repository_api.jobs import sync, extract, catalog, s3

rid = db.get("rid").decode()
root = f"resources/{rid}/"
n = int(sys.argv[1])
case = sys.argv[2]
assert db.get("hold") and not db.llen("extract")
if case == "edit":
    before = db.llen("extracts")
    start = clock()
    http(
        root + "file-metadata-overrides/" + name(0),
        "PUT",
        json={"bandName": "Corrected depth"},
        headers={"If-None-Match": "*"},
    )
    wait("extracts", before + 1)
    report(edit_accept_s=clock() - start)
if case == "replay":
    before = db.llen("extracts")
    start = clock()
    for i in range(100):
        extract.apply_async(
            args=[DATA, rid + "/data/contents/" + name(i)], queue="extract"
        )
    wait("extracts", before + 100)
    report(replay_100_s=clock() - start)


def rss():
    return int(Path("/proc/1/status").read_text().split("VmRSS:")[1].split()[0])


if case != "inspect":
    held = db.llen("held")
    assert held > 0
    target = db.llen("merges") + 1
    peak = baseline = rss()
    start = clock()
    sync.apply_async(args=[rid], queue="s3_events")
    while db.llen("merges") < target:
        assert clock() - start < 300 and not db.get("failures")
        peak = max(peak, rss())
        time.sleep(0.05)
    wall = clock() - start
    assert not db.get("failures") and db.llen("held") == held
    db.delete("held")
    report(
        n=n,
        case=case,
        coalesced=held,
        wall_s=wall,
        merge_s=float(db.lindex("merges", -1)),
        rss_kib=baseline,
        peak_kib=peak,
    )
rows = {}
for bucket in [DATA, META]:
    for page in s3.get_paginator("list_objects_v2").paginate(
        Bucket=bucket, Prefix=rid + "/"
    ):
        for obj in page.get("Contents", []):
            rows[obj["Key"][len(rid) + 1 :]] = obj["Size"]
stats = next(
    catalog.aggregate(
        [
            {"$match": {"_id": rid}},
            {
                "$project": {
                    "bytes": {"$bsonSize": "$$ROOT"},
                    "files": {"$size": "$files"},
                }
            },
        ]
    )
)
assert stats["files"] == n
start = clock()
response = http(root + "metadata")
http_s = clock() - start
doc = response.json()
parts = doc["hasPart"]
assert len(parts) == n and sum("subjectOf" in p for p in parts) == (0 if GENERIC else n)
assert {p["name"] for p in parts} == {name(i) for i in range(n)}
content_type = "file" if GENERIC else "GeoTIFF"
if case == "edit":
    assert (
        next(p for p in parts if p["name"] == name(0))["subjectOf"]["variableMeasured"][
            0
        ]["name"]
        == "Corrected depth"
    )
manifest = ".hsmetadata/generations/" + doc["hs:generation"] + "/manifest.json"
report(
    n=n,
    case=case,
    rid=rid,
    objects=len(rows),
    stored=sum(rows.values()),
    canonical=rows[CANONICAL],
    manifest=rows[manifest],
    history=sum(v for k, v in rows.items() if "/generations/" in k),
    data=sum(v for k, v in rows.items() if k.startswith("data/")),
    bson=stats["bytes"],
    http_s=http_s,
)
for route in ["search", "facets"]:
    times = []
    for i in range(4):
        start = clock()
        r = http("discover/" + route + "?term=Basinlab&contentType=" + content_type)
        times.append(round((clock() - start) * 1000, 2))
        if i == 3:
            assert (
                r.json()["total"] == [{"count": 1}]
                if route == "facets"
                else r.json()[0]["_id"] == rid
            )
        time.sleep(0.3)
    report(route=route, ms=times, size=len(r.content))
