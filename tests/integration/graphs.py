"""Small real HTTP graph/ACL smoke test. No remote context or certificate bypass."""

import os
import json
import ssl
import hashlib
import subprocess
import time
from pathlib import Path
from urllib.request import install_opener, build_opener, HTTPSHandler
from uuid import uuid4
from pyld import jsonld
import acceptance as a
from acceptance import call, until

assert os.environ["COMPOSE_PROJECT_NAME"].startswith("hs-compat-lab-")
a.host = "https://127.0.0.1:" + os.environ["SNAPSHOT_PORT"]
install_opener(
    build_opener(
        HTTPSHandler(context=ssl.create_default_context(cafile=".lab-tls/cert.pem"))
    )
)
ctx = Path("tests/fixtures/schema.jsonld").read_bytes()
assert (
    hashlib.sha256(ctx).hexdigest()
    == "65d0c5d17def9b171b7697bb0929eed17aa32f19af539e15302b6c20479b8930"
)


def loader(url, *args):
    assert url == "https://schema.org", url
    return dict(documentUrl=url, contextUrl=None, document=json.loads(ctx))


opts = dict(documentLoader=loader, processingMode="json-ld-1.1")


def run(code):
    return (
        subprocess.check_output(
            [
                "docker",
                "compose",
                "exec",
                "-T",
                "worker",
                "python",
                "-c",
                "from repository_api.jobs import catalog; " + code,
            ]
        )
        .decode()
        .strip()
    )


science = os.environ["PROFILE"] == "scientific"
ext = "tif" if science else "csv"
data = Path("tests/fixtures/test.tif").read_bytes() if science else b"a,b\n1,2\n"
title = "Graph" + uuid4().hex[:9]
rid = call(
    "/api/resources",
    "POST",
    {"name": title, "creator": "Sample survey", "keywords": ["sample"]},
    status=202,
)[0]["id"]
root = "/api/resources/" + rid
meta = root + "/summary"


def doc():
    return call(meta)[0]


time.sleep(2)
for folder in ["north", "south"]:
    call(root + "/files/" + folder + "/sample." + ext, "PUT", data, status=202)
    if folder == "north":
        assert call(root + "/directory?folder=north")[0]["items"]
        call(root + "/parts/north/sample." + ext, status=404)
until(lambda: doc()["hs:fileCount"] == 2)
d = doc()
gen = d["hs:generation"]
links = d["subjectOf"]
assert {x["hs:kind"] for x in links} == {"files", "types"}


def local(iri):
    assert iri.startswith(a.host + root + "/")
    return iri[len(a.host) :]


paths = []
for x in links:
    assert x["@type"] == "MediaObject" and x["encodingFormat"] == "application/ld+json"
    assert x["about"] == {"@id": d["@id"]} and x["contentUrl"] == {"@id": x["@id"]}
    path = local(x["@id"])
    assert path == root + "/inventory/" + x["hs:kind"] + "?generation=" + gen
    paths.append(path)
paths.append(root + "/inventory/export?generation=" + gen)
files, types, export = [call(p)[0] for p in paths]
for x, g in zip(links, [files, types]):
    assert g["@graph"][0] == x and "hasPart" not in x
    assert g["@graph"][1]["@id"] == d["@id"] and g["@graph"][1]["@type"] == "Dataset"
parts = export["hasPart"]
assert len({p["@id"] for p in parts}) == 2
for p in parts:
    assert (
        p["@type"] == "MediaObject" and call(local(p["contentUrl"]["@id"]))[0] == data
    )
    if science:
        assert (
            p["subjectOf"]["about"]["@id"] == p["@id"]
            and p["subjectOf"]["@type"] == "Dataset"
        )
    else:
        assert "subjectOf" not in p
for item in [d, files, types, export]:
    expanded = jsonld.expand(item, opts)
    assert expanded and jsonld.to_rdf(item, opts)
    assert not any(
        word in json.dumps(item)
        for word in [".hsmetadata/", ".hsjsonld/", "X-Amz-", "receipt", "minio:"]
    )


def nquads(o):
    return jsonld.normalize(
        o, {**opts, "algorithm": "URDNA2015", "format": "application/n-quads"}
    )


q = nquads(export)
union = nquads([node for o in [d, files, types] for node in jsonld.expand(o, opts)])
if union != q:
    print(len(q), len(union), list(set(union.splitlines()) - set(q.splitlines()))[:2])
assert q == union
assert q.count("<http://schema.org/hasPart>") == 2 and q.count(
    "<http://schema.org/subjectOf>"
) == (4 if science else 2)
assert "http://schema.org/srs" not in q
print(
    "PASS JSON-LD expansion, RDF, typed edges, authorized HTTPS byte links, duplicate basename, graph equivalence",
    len(q.splitlines()),
    flush=True,
)
call(root + "/inventory/files?generation=" + uuid4().hex, status=404)
call(paths[0], user=None, status=403)
assert run('print(catalog.delete_one({"_id":"' + rid + '"}).deleted_count)') == "1"
call(root + "/access/", "PUT", {"user_id": "bob", "privilege": 3}, status=202)
assert rid in [r["id"] for r in call("/api/my-resources", user="bob")[0]["resources"]]
assert call(meta, user="bob")[0]["name"] == title
subprocess.run(["node", "tests/ui/split-workspace.mjs", title], check=True)
for path in paths:
    call(path, user="bob")
call(root + "/generations/" + gen, user="bob", status=403)
call(root + "/access/?user_id=bob", "DELETE", status=202)
for path in paths + [root + "/directory", root + "/parts/north/sample." + ext]:
    call(path, user="bob", status=403)
assert rid not in [
    r["id"] for r in call("/api/my-resources", user="bob")[0]["resources"]
]
auth = root + "/authored"
body, etag = call(auth)
call(
    auth,
    "PUT",
    {**body, "description": "Test revision"},
    status=202,
    **{"If-Match": etag},
)
call(auth, "PUT", body, status=412, **{"If-Match": etag})
until(lambda: doc().get("description") == "Test revision")
assert [call(p)[0] for p in paths] == [files, types, export]
print(
    "PASS pending visibility, missing generation, Atlas-independent sharing, revocation, stale ETag, immutable history",
    flush=True,
)
doi = call(root + "/publish", "POST", status=202)[0]["doi"]
assert doi.startswith("mock:")
until(lambda: doc()["identifier"] == doi)
assert "hs:manifest" not in doc()
call(root + "/files/new.csv", "PUT", data, status=403)
call(paths[0], user=None, status=403)
for node in doc()["subjectOf"]:
    call(local(node["@id"]), user=None)
assert len(call(root + "/metadata", user=None)[0]["hasPart"]) == 2
print("PASS mock DOI, public links, history protected, freeze")
