"""Initialize only the disposable local emulator and Atlas Local."""

import json
import os
from pathlib import Path
from pymongo import MongoClient
from pymongo.operations import SearchIndexModel
from repository_api.gcs import store

assert os.environ["STORAGE_EMULATOR_HOST"] == "http://emu:4443"
for b in store().buckets.values():
    if not b.exists():
        b.create()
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
