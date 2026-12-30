"""Isolated VM worker test only. Stop the consumer before injecting failure."""

import os
from unittest.mock import patch
from repository_api.replay import reconcile, jobs, current
from repository_api.gcs import store, DATA, META
from repository_api.settings import CANONICAL
from botocore.exceptions import ClientError

assert os.environ["SNAPSHOT_ORIGIN"] == "https://127.0.0.1:19880"
rid = os.environ["PROBE"]
backend = store()
assert backend.markers(rid + "/")
try:
    backend.put_object(
        Bucket=DATA,
        Key=rid + "/data/contents/invalid.csv",
        Body=b"denied",
        IfNoneMatch="*",
    )
except ClientError as exc:
    assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403
else:
    raise AssertionError("worker data grant")
with patch.object(jobs, "project", side_effect=RuntimeError("offline")):
    try:
        reconcile(rid)
    except RuntimeError as exc:
        assert str(exc) == "offline"
    else:
        raise AssertionError("fault was not reached")
head = current(META, rid + "/" + CANONICAL)
assert backend.markers(rid + "/")
reconcile(rid)
reconcile(rid)
assert head == current(META, rid + "/" + CANONICAL)
assert not backend.markers(rid + "/")
assert "race.csv" in jobs.catalog.find_one({"_id": rid})["files"]
print(
    "PASS worker data denial, post-promotion failure recovery and duplicate suppression"
)
