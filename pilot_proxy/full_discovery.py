"""One-resource adapter for the upstream discovery-atlas search and typeahead routes."""

import hashlib
import json
import subprocess


class ResourceIndex:
    def __init__(self, container):
        self.container = container
        self.run("""
        database.createCollection('discovery')
        rows.createSearchIndex('fuzzy_search', {mappings:{dynamic:false,fields:{
          hasPart:{type:'document',fields:{description:{type:'string'},subjectOf:{type:'document',fields:{additionalType:{type:'string'},variableMeasured:{type:'document',fields:{dataType:{type:'string'}}}}}}},
          revision:{type:'token'}, name:{type:'string'}, description:{type:'string'}, keywords:{type:'string'},
          creator:{type:'document',fields:{name:{type:'string'}}},
          contributor:{type:'document',fields:{name:{type:'string'}}}
        }}})
        waitUntil(()=>rows.getSearchIndexes()[0]?.queryable)
        print('true')
        """)

    def run(self, script, **args):
        js = """
        const database=db.getSiblingDB('pilot_full')
        const rows=database.getCollection('discovery')
        function waitUntil(test) {
          const deadline=Date.now()+90000
          while(!test()){if(Date.now()>deadline) throw Error('Atlas timeout');sleep(200)}
        }
        const {doc,revision,term,paths,changed,allowed}=""" + json.dumps(args) + ";\n" + script
        result = subprocess.run(
            ["docker", "exec", "-i", self.container, "mongosh", "--quiet", "--file", "/dev/stdin"],
            input=js,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            timeout=110,
        )
        return json.loads(result.stdout.strip().splitlines()[-1])

    @staticmethod
    def revision(doc):
        return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()

    def index(self, app):
        doc = app.landing()
        if not doc:
            raise PermissionError
        self.run(
            """
          rows.replaceOne({_id:doc['@id']},{...doc,revision},{upsert:true})
          waitUntil(()=>rows.aggregate([{$search:{index:'fuzzy_search',equals:{path:'revision',value:revision}}}]).hasNext())
          print('true')
        """,
            doc=doc,
            revision=self.revision(doc),
        )

    def query_batch(self, docs, cache, term, paths):
        revisions = {d["@id"]: self.revision(d) for d in docs}
        changed = [
            dict(d, _id=d["@id"], revision=revisions[d["@id"]])
            for d in docs
            if cache.get(d["@id"].split(":")[-1]) != revisions[d["@id"]]
        ]
        if not docs:
            return []
        hits = self.run(
            """
          if(changed.length) {
            rows.bulkWrite(changed.map(d=>({replaceOne:{filter:{_id:d._id},replacement:d,upsert:true}})))
            const fresh=changed.map(d=>d.revision)
            waitUntil(()=>rows.aggregate([{$search:{index:'fuzzy_search',in:{path:'revision',value:fresh}}},
              {$match:{revision:{$in:fresh}}},{$count:'n'}]).toArray()[0]?.n===fresh.length)
          }
          const compound={filter:[{in:{path:'revision',value:Object.values(allowed)}}]}
          if(term) compound.must=[{text:{path:paths,query:term}}]
          const start=Date.now()
          const hits=rows.aggregate([{$search:{index:'fuzzy_search',compound}},
            {$project:{_id:1,revision:1,score:{$meta:'searchScore'}}},{$sort:{score:-1,_id:1}}]).toArray()
          print(JSON.stringify({query_ms:Date.now()-start,keys:hits.filter(d=>allowed[d._id]===d.revision).map(d=>d._id)}))
        """,
            changed=changed,
            allowed=revisions,
            term=term,
            paths=paths,
        )
        cache.update({k.split(":")[-1]: v for k, v in revisions.items()})
        print("pilot_atlas query_ms=%d" % hits["query_ms"], flush=True)
        return hits["keys"]

    def matches(self, doc, term, paths):
        return self.run(
            """
          const compound={filter:[{equals:{path:'revision',value:revision}}]}
          if(term) compound.must=[{text:{path:paths,query:term}}]
          const hits=rows.aggregate([
            {$search:{index:'fuzzy_search',compound}},
            {$match:{_id:doc['@id'],revision}},{$limit:1}
          ]).toArray()
          print(JSON.stringify(hits.length===1))
        """,
            doc=doc,
            revision=self.revision(doc),
            term=term,
            paths=paths,
        )


def discover(app, index, params, hints):
    # Single synthetic resource. Require current resource and source authority
    # before search and again before returning any result or suggestion.
    doc = app.landing()
    if not doc:
        return []

    def arg(key):
        return params.get(key, [""])[0].strip()

    if arg("pageNumber") not in ("", "1") or arg("paginationToken"):
        return []
    paths = ["name", "description", "keywords", "creator.name", "contributor.name"]
    if hints:
        paths = {
            "creator": ["creator.name", "contributor.name"],
            "subject": ["keywords"],
            "funder": ["funding.funder.name"],
        }.get(arg("field"), paths)
    term = arg("term")
    if hints and not term:
        return []
    for key, values in params.items():
        if key in ("term", "field", "sortBy", "order", "pageNumber", "pageSize", "paginationToken"):
            continue
        if key == "keyword":
            if arg(key).lower() not in [x.lower() for x in doc["keywords"]]:
                return []
        elif key == "creatorName":
            if not any(arg(key).lower() in x["name"].lower() for x in doc["creator"]):
                return []
        elif key in ("creativeWorkStatus", "contentType"):
            value = (
                doc["creativeWorkStatus"]["name"] if key == "creativeWorkStatus" else doc["additionalType"]
            )
            if value.lower() not in [x.lower() for x in values]:
                return []
        else:
            return []
    if index:
        if not index.matches(doc, term, paths):
            return []
    elif term.casefold() not in " ".join([doc["name"], doc["description"], *doc["keywords"]]).casefold():
        return []
    if app.landing() != doc:
        return []
    if hints:
        return [
            {
                **{
                    k: doc.get(k, [])
                    for k in ("name", "description", "keywords", "creator", "contributor", "funding")
                },
                "highlights": [],
            }
        ]
    return [{"_id": doc["@id"], "document": [doc], "highlights": [], "paginationToken": None}]
