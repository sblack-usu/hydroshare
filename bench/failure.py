"""Add one invalid file to a separate, small resource under normal queue handling."""

from bench.run import db, create, upload, wait, http, report

assert not db.llen("held")
db.delete("hold")
rid = create("Invalidtest")
upload(rid, 0, 2, True)
before = db.llen("merges")
path = f"resources/{rid}/"
http(
    path + "files/broken.tif",
    "PUT",
    data=b"invalid GeoTIFF",
    headers={"Content-Type": "application/octet-stream"},
)
wait("merges", before + 1)
parts = http(path + "metadata").json()["hasPart"]
assert len(parts) == 3 and sum("subjectOf" in p for p in parts) == 2
assert any(p.get("description") == "GeoTIFF extraction failed" for p in parts)
report(valid=2, flagged=1, celery_failures=int(db.get("failures") or 0))
