"""Disposable Atlas Local only. Use the sibling prototype's pinned helper functions."""

import hashlib
import json
import subprocess
from pathlib import Path


class Atlas:
    def __init__(self, container):
        self.container = container
        source = (
            Path(__file__).resolve().parents[2] / "hydroshare-file-discovery/prototypes/discovery/demo.js"
        )
        code = source.read_bytes()
        if (
            hashlib.sha256(code).hexdigest()
            != "b18c795fa13ebca56d7f45a2dbed146f5c51b222e99f50a5c494cb3082f31b3e"
        ):
            raise RuntimeError("Discovery helpers changed")
        self.helpers = code.decode().split("\nconst file =")[0]
        self.run("""
            database.createCollection('resources')
            rows.createSearchIndex('pilot', definition(hydro))
            until(()=>rows.getSearchIndexes()[0]?.queryable, 'index unavailable',90000,500)
            print(JSON.stringify(db.version()))
        """)

    def run(self, script, **payload):
        code = self.helpers + """
          const database = db.getSiblingDB("pilot_browser")
          const rows = database.getCollection("resources")
          const {doc, identity, q} = """ + json.dumps(payload) + ";\n" + script
        out = subprocess.run(
            ["docker", "exec", "-i", self.container, "mongosh", "--quiet", "--file", "/dev/stdin"],
            input=code,
            text=True,
            stdout=subprocess.PIPE,
            check=True,
            timeout=115,
        )
        return json.loads(out.stdout.strip().splitlines()[-1])

    def snapshot(self, app):
        doc = app.landing()
        if not doc:
            raise PermissionError
        return dict(doc=doc, identity=hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest())

    def index(self, app):
        self.run(
            """
            rows.deleteMany({rid:doc['@id']})
            rows.insertMany(project(doc,identity,hydro))
            until(()=>discover(rows,hydro,()=>[identity],()=>doc,{}).cards.length===1,
                  'indexing incomplete',30000,200)
            print('true')
        """,
            **self.snapshot(app)
        )

    def search(self, app, query):
        snapshot = self.snapshot(app)
        result = self.run(
            """
            const result = discover(rows, hydro, ()=>[identity], ()=>doc, {q})
            print(JSON.stringify([result.cards.map(c=>c._id),
                Object.fromEntries(result.kind.map(k=>[k._id,k.count]))]))
        """,
            q=query,
            **snapshot
        )
        return result if self.snapshot(app) == snapshot else ([], {})
