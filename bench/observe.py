"""Instrumentation only for the isolated benchmark project."""

import os
import time
import redis
from celery.signals import task_prerun, task_postrun
from repository_api.jobs import app, sync, extract

assert os.environ["TIFF_LAB"] == "isolated"
db = redis.Redis(host="redis")
starts = {}


def route(name, args, kwargs, options, **kw):
    if name == sync.name and not options.get("queue") and db.get("hold"):
        return {"queue": "held"}


app.conf.task_routes = (route,)


@task_prerun.connect
def start(sender, task_id, **kwargs):
    starts[task_id] = time.monotonic()


@task_postrun.connect
def end(sender, task_id, state, **kwargs):
    kind = "extracts" if sender.name == extract.name else "merges"
    db.rpush(kind, time.monotonic() - starts.pop(task_id))
    if state != "SUCCESS":
        db.incr("failures")
