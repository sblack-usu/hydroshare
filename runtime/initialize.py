from db import User, PC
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
from settings import LOCAL, configure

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


call_command("migrate", run_syncdb=True, interactive=False)
for name in ("alice", "bob", "visitor"):
    user, created = User.objects.get_or_create(username=name)
    if created:
        user.set_password(os.getenv(name.upper()) if name != "visitor" else None)
        user.save()

# Seed memberships once. Restarts must not undo an ACL administrator's changes.
for group_name, members in (
    ("researchers", ("alice", "bob")),
    ("alice-team", ("alice",)),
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
