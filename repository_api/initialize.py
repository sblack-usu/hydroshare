from repository_api.fold_groups import upgrade
from django.conf import settings
from repository_api.db import NATIVE, User, PC, Resource
from django.contrib.auth.models import Group
from hs_access_control.models import GroupAccess, UserGroupPrivilege
from django.core.management import call_command
import os
import json
from pathlib import Path
import time
import boto3
from pymongo import MongoClient
from pymongo.operations import SearchIndexModel
from repository_api.settings import LOCAL, configure

s3 = boto3.client(
    "s3",
    endpoint_url=LOCAL,
    aws_access_key_id="repoadmin",
    aws_secret_access_key=os.environ["STORE_KEY"],
)
for i in range(45):
    try:
        present = {b["Name"] for b in s3.list_buckets()["Buckets"]}
        break
    except Exception:
        if i == 44:
            raise
        time.sleep(1)
for zone in configure().values():
    if zone["bucket_name"] not in present:
        s3.create_bucket(Bucket=zone["bucket_name"])
db = MongoClient("mongodb://atlas:27017/?directConnection=true").repository
if "discovery" not in db.list_collection_names():
    db.create_collection("discovery")
if not list(db.discovery.list_search_indexes("fuzzy_search")):
    definition = json.loads(
        Path("hs_discover/search_indexes/fuzzy_search.json").read_text()
    )
    db.discovery.create_search_index(
        SearchIndexModel(name="fuzzy_search", definition=definition)
    )


if NATIVE:
    # PostgreSQL initialization belongs solely to a new, empty Docker volume.
    if User.objects.exists() or os.environ.get("NATIVE_EXISTING") == "1":
        raise SystemExit(0)
else:
    upgrade(Path(settings.DATABASES["default"]["NAME"]))
    call_command("migrate", run_syncdb=True, interactive=False)
if os.environ.get("CHECKPOINT_USERS"):
    if os.environ.get("LOCAL_LOOPBACK_DEMO") == "1":
        raise RuntimeError("Conflicting bootstrap modes")
    from repository_api.colleagues import provision

    provision(os.environ["CHECKPOINT_USERS"])
    raise SystemExit(0)
if os.environ.get("LOCAL_LOOPBACK_DEMO") != "1" or os.getenv("K_SERVICE"):
    raise RuntimeError("Demo bootstrap requires local loopback Compose")
if not User.objects.filter(username="asdf").exists():
    old = User.objects.filter(username="alice", pk=1).first()
    if old:
        old.username = "asdf"
        old.set_password("asdf")
        old.save()
for name in ("asdf", "bob", "visitor"):
    user, created = User.objects.get_or_create(username=name)
    if created:
        user.set_password(
            "asdf" if name == "asdf" else os.environ["BOB"] if name == "bob" else None
        )
        user.save()

# Seed memberships once. Restarts must not undo an ACL administrator's changes.
for group_name, members in (
    ("researchers", ("asdf", "bob")),
    ("alice-team", ("asdf",)),
    ("bob-team", ("bob",)),
):
    group, created = Group.objects.get_or_create(name=group_name)
    if created:
        GroupAccess.objects.create(group=group)
        grantor = User.objects.get(username=members[0])
        for name in members:
            UserGroupPrivilege.objects.create(
                user=User.objects.get(username=name),
                group=group,
                grantor=grantor,
                privilege=PC.OWNER if name == members[0] else PC.VIEW,
            )

# Reproject only pre-Discover local records after upgrading a demo volume.
from celery import Celery  # noqa: E402

queue = Celery(broker=os.environ["CELERY_BROKER_URL"])
for rid in db.discovery.distinct("_id", {"content_types": {"$exists": False}}):
    if Resource.objects.filter(short_id=rid).exists():
        queue.send_task(
            "hs_event_s3.tasks.sync_discovery_collection", args=[rid], queue="s3_events"
        )
