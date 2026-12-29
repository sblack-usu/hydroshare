"""Immutable copy-on-write pages. Redis contains only pending paths, never inventory."""

from collections import defaultdict
import json
from botocore.exceptions import ClientError
from repository_api.models.files import shard, blob, detail_key, scope
from repository_api.generations import digest, encode, link
from repository_api.settings import META
from repository_api.semantics import indexes


def read(g, kind, sha):
    if not sha:
        return {}
    data = g.s3.get_object(Bucket=META, Key=g.root + blob(kind, sha))["Body"].read()
    if digest(data) != sha:
        raise ValueError("Snapshot page digest mismatch")
    return json.loads(data)


def store(g, kind, value, previous=None):
    data = encode(value)
    sha = digest(data)
    if sha == previous:
        return sha
    try:
        g.retain(blob(kind, sha), data)
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
            raise
        read(g, kind, sha)
    return sha


def revise(g, dirty):
    prev = g.previous or {}
    prior = indexes(prev)
    roots = {k: v["hs:indexDigest"] for k, v in prior.items()}
    if "hasPart" in prev:
        # An inline generation has no shard roots. Rebuild from current source
        # objects once, checking old names too so missing inputs cannot drop files.
        dirty = set(dirty) | {scope(p["name"]) for p in prev["hasPart"]}
        for page in g.s3.get_paginator("list_objects_v2").paginate(
            Bucket=META, Prefix=g.root + "extracted/"
        ):
            dirty.update(
                o["Key"].rsplit("/", 1)[1].removesuffix(".json")
                for o in page.get("Contents", [])
            )
        roots = {}
    elif prev:
        roots["traces"] = g.fetch(detail_key(prev["hs:generation"]))["traceRoot"]
    kinds = ["files", "types", "traces"]
    indices = {k: read(g, k, roots.get(k)) for k in kinds}
    groups = defaultdict(list)
    for token in dirty:
        groups[shard(token)].append(token)
    delta = {}
    for bucket, tokens in sorted(groups.items()):
        pages = {k: read(g, k, indices[k].get(bucket, {}).get("sha256")) for k in kinds}
        for token in sorted(tokens):
            old = pages["files"].get(token)
            removed = g.fetch(".hsmetadata/deleted/" + token + ".json", optional=True)
            if removed:
                for page in pages.values():
                    page.pop(token, None)
                if old:
                    delta[token] = (old["name"], None)
                continue
            saved = g.inputs, g.traces
            g.inputs, g.traces = {}, []
            part = g.file("extracted/" + token + ".json")
            specific = part.pop("subjectOf", None)
            fields = part.pop("hs:sources")
            part["hs:sources"] = [
                v for v in fields if not v["hs:field"].startswith("subjectOf/")
            ]
            if not old or old["name"] != part["name"]:
                delta[token] = (old and old["name"], part["name"])
            pages["files"][token] = part
            if specific:
                pages["types"][token] = {
                    "name": part["name"],
                    "subjectOf": specific,
                    "hs:sources": [
                        v for v in fields if v["hs:field"].startswith("subjectOf/")
                    ],
                }
            else:
                pages["types"].pop(token, None)
            pages["traces"][token] = {
                "@type": "prov:Entity",
                "generation": g.id,
                "inputs": g.inputs,
                "values": g.traces,
                "prov:wasGeneratedBy": g.activity,
                "prov:wasDerivedFrom": [link(s["@id"]) for s in g.inputs.values()],
            }
            g.inputs, g.traces = saved
        for kind, page in pages.items():
            if not page:
                indices[kind].pop(bucket, None)
                continue
            previous = indices[kind].get(bucket, {}).get("sha256")
            sha = store(g, kind, page, previous)
            row = {"sha256": sha, "count": len(page)}
            if kind == "types":
                extent = next(
                    (
                        v["subjectOf"]["spatialCoverage"]
                        for v in page.values()
                        if v["subjectOf"]
                        .get("spatialCoverage", {})
                        .get("srs", {})
                        .get("code")
                        == "EPSG:4326"
                    ),
                    None,
                )
                if extent:
                    row["extent"] = extent
            indices[kind][bucket] = row
    for kind, index in indices.items():
        roots[kind] = store(g, kind, index, roots.get(kind))
    g.trace_root = roots["traces"]
    refs = {
        k: {
            "sha256": roots[k],
            "count": sum(r["count"] for r in indices[k].values()),
        }
        for k in ("files", "types")
    }
    extent = next(
        (r["extent"] for _, r in sorted(indices["types"].items()) if "extent" in r),
        None,
    )
    return refs, extent, indices["files"], delta
