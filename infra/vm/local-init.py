import json
from pathlib import Path
from repository_api.db import User, NATIVE
from django.core.management import call_command
from pymongo import MongoClient
from pymongo.operations import SearchIndexModel
import os

assert not NATIVE and os.environ["SNAPSHOT_ORIGIN"] == "https://127.0.0.1:19880"
call_command("migrate", run_syncdb=True, interactive=False, verbosity=0)
User.objects.get_or_create(username="visitor", defaults={"password": "!"})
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
