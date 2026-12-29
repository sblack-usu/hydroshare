"""Public snapshot IRIs. Resolve through the configured HTTPS origin."""

import os
from uuid import UUID, uuid5
from urllib.parse import quote

ORIGIN = os.getenv("SNAPSHOT_ORIGIN", "https://127.0.0.1:19442").rstrip("/")
if not ORIGIN.startswith("https://"):
    raise ValueError("Snapshot IRIs require HTTPS")
HS = "https://www.hydroshare.org/terms/"
CONTEXT = ["https://schema.org", {"prov": "http://www.w3.org/ns/prov#", "hs": HS}]


def indexes(doc):
    return {
        node["hs:kind"]: node
        for node in doc.get("subjectOf", [])[:2]
        if node.get("hs:kind") in ("files", "types") and node.get("hs:indexDigest")
    }


def manifests(rid, generation, dataset, refs):
    for kind, title in [
        ("files", "File inventory"),
        ("types", "Content-type inventory"),
    ]:
        iri = f"{ORIGIN}/api/resources/{rid}/inventory/{kind}" + (
            f"?generation={generation}" if generation else ""
        )
        yield {
            "@id": iri,
            "@type": "MediaObject",
            "contentUrl": {"@id": iri},
            "name": title,
            "encodingFormat": "application/ld+json",
            "about": {"@id": dataset},
            "hs:kind": kind,
            "hs:indexDigest": refs[kind]["sha256"],
            "hs:itemCount": refs[kind]["count"],
        }


def media(rid, item):
    identity = item.get("hs:fileIdentity") or "legacy"
    url = (
        f"{ORIGIN}/api/resources/{rid}/files/"
        + quote(item["name"], safe="/")
        + "?identity="
        + identity
    )
    return {
        "@id": "urn:uuid:"
        + str(
            UUID(identity)
            if identity != "legacy"
            else uuid5(UUID(rid), item["name"] + ":" + item["sha256"])
        ),
        "@type": "MediaObject",
        "name": item["name"],
        "contentUrl": {"@id": url},
        "encodingFormat": item.get("encodingFormat") or "application/octet-stream",
        "contentSize": str(item["contentSize"]),
        "sha256": item["sha256"],
        "hs:sources": item.get("hs:sources", []),
    }


def scientific(file_id, typed):
    # Do not let custom raster vocabulary expand into invented schema.org terms.
    data = typed["subjectOf"]
    node = {
        "@id": file_id + "#scientific",
        "@type": "Dataset",
        "about": {"@id": file_id},
        "additionalType": {"@id": HS + "GeoTIFF"},
        "hs:sources": typed["hs:sources"],
    }
    for k in ("name", "description", "keywords"):
        if k in data:
            node[k] = data[k]
    node["hs:raster"] = {"@type": "@json", "@value": data}
    return node
