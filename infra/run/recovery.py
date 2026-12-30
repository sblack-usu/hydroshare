"""With local worker stopped, exercise duplicate delivery and loss of queue state."""

import os
from unittest.mock import patch
from pathlib import Path

assert os.environ["STORAGE_EMULATOR_HOST"] == "http://emu:4443"
os.environ["CELERY_BROKER_URL"] = (
    "redis://:" + os.environ["REDIS_PASSWORD"] + "@redis:6379/0"
)
from repository_api.gcs import store, record, META, DATA, PENDING  # noqa: E402 - local broker first
from repository_api.replay import reconcile, jobs, current  # noqa: E402 - local broker first
from repository_api.settings import CANONICAL  # noqa: E402 - local broker first
from repository_api.db import resources  # noqa: E402 - local broker first

rid = Path("/tmp/local-probe").read_text()
assert resources().filter(short_id=rid, raccess__published=False).exists()
key = rid + "/data/contents/superseded.csv"
backend = store()
record(rid, DATA, key)
backend.put_object(Bucket=DATA, Key=key, Body=b"old")
record(rid, DATA, key)
last = backend.put_object(Bucket=DATA, Key=key, Body=b"current")
with patch.object(jobs, "project", side_effect=RuntimeError("offline")):
    try:
        reconcile(rid)
    except RuntimeError as exc:
        assert str(exc) == "offline"
    else:
        raise AssertionError("expected projection fault")
assert list(backend.buckets[PENDING].list_blobs(prefix=rid + "/"))
head = current(META, rid + "/" + CANONICAL)
reconcile(rid)
reconcile(rid)
assert current(META, rid + "/" + CANONICAL) == head
assert "superseded.csv" in jobs.catalog.find_one({"_id": rid})["files"]
assert not list(backend.buckets[PENDING].list_blobs(prefix=rid + "/"))
print(
    "PASS overwritten path, post-promotion failure, duplicate delivery preserved generation"
)
record(rid, DATA, key)
backend.delete_object(Bucket=DATA, Key=key, IfMatch=last["ETag"])
reconcile(rid)
assert "superseded.csv" not in jobs.catalog.find_one({"_id": rid})["files"]
print("PASS delete replay")
