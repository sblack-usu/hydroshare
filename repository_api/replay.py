"""Reconcile proxy intents after queue loss, stale delivery or an interrupted projection."""

import hashlib
import re
from datetime import datetime, timezone
from time import monotonic

from botocore.exceptions import ClientError
from django.db import transaction, close_old_connections

from repository_api import jobs
from repository_api.db import lookup
from repository_api.gcs import PENDING, store
from repository_api.generations import Generation
from repository_api.inventory import read
from repository_api.models.files import scope, is_sidecar
from repository_api.semantics import indexes
from repository_api.settings import AUTHORED, CANONICAL, DATA, META, RID

app = jobs.app
app.conf.beat_schedule = {
    "scan": {"task": "repository.scan", "schedule": 30.0, "options": {"expires": 29}}
}


@app.task(name="repository.scan", ignore_result=True)
def scan():
    seen = set()
    for item in store().markers(""):
        rid = item.name.split("/")[0]
        if rid not in seen and re.fullmatch(RID, rid):
            seen.add(rid)
            if jobs.pending.set("dispatch:" + rid, 1, nx=True, ex=120):
                deliver.delay(rid)


@app.task(name="repository.deliver", ignore_result=True)
def deliver(rid):
    try:
        reconcile(rid)
    finally:
        close_old_connections()
        jobs.pending.delete("dispatch:" + rid)


def current(bucket, key):
    try:
        return store().head_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        return {}


@transaction.atomic
def reconcile(rid):
    started = monotonic()
    obj = lookup(rid, lock=True)
    if not obj or obj.doi == "pending":
        raise ValueError("Resource unavailable")
    root = rid + "/"
    markers = list(store().markers(root))
    if not markers:
        return
    state = {"published": obj.published, "doi": obj.doi if obj.published else ""}
    dirty = set()
    inputs = []
    for marker in markers:
        item = store().get_object(Bucket=PENDING, Key=marker.name)
        if item["generation"] != marker.generation:
            raise ValueError("Intent changed")
        path = item["Body"].read().decode()
        bucket, resource, name = path.split("/", 2)
        if (
            resource != rid
            or marker.name != root + hashlib.sha256(path.encode()).hexdigest()
        ):
            raise ValueError("Invalid intent")
        if bucket == DATA and name.startswith("data/contents/"):
            dirty.add(scope(name.removeprefix("data/contents/")))
        elif bucket == META and is_sidecar(name):
            dirty.add(name.split("/")[2])
        elif bucket != META or name != AUTHORED:
            raise ValueError("Unknown input")
        info = current(bucket, root + name)
        inputs.append((bucket, root + name, info.get("generation"), marker.generation))
    batch = hashlib.sha256(repr((state, inputs)).encode()).hexdigest()
    if current(META, root + CANONICAL).get("Metadata", {}).get("batch") == batch:
        g = Generation(store(), rid, datetime.now(timezone.utc).isoformat())
        doc = g.previous
        idx = indexes(doc)
        files = read(g, "files", idx["files"]["hs:indexDigest"])
        refs = {k: {"count": v["hs:itemCount"]} for k, v in idx.items()}
        jobs.project(rid, doc, g, refs, doc.get("hs:preview"), files)
    else:
        for bucket, key, version, _ in inputs:
            event = {}
            if version:
                source = store().get_object(Bucket=bucket, Key=key)
                event.update(
                    user_id=source["Metadata"].get("actor"),
                    content_sha256=hashlib.sha256(source["Body"].read()).hexdigest(),
                )
            jobs.extract_current(bucket, key, **event)
        jobs.rebuild(rid, dirty, state, started, batch)
    for marker in markers:
        store().ack(marker)
