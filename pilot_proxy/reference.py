"""Small local reference pipeline. Search is an in-memory test double."""

import json
import subprocess
from collections import Counter


def extract(data):
    # Only generated, trusted WGS84 north-up fixture rasters in this checkpoint.
    info = json.loads(
        subprocess.run(
            ["gdalinfo", "-json", "-if", "GTiff", "/vsistdin/"],
            input=data,
            capture_output=True,
            check=True,
            timeout=10,
        ).stdout
    )
    corners = info["cornerCoordinates"]
    return {
        "width": info["size"][0],
        "height": info["size"][1],
        "bounds": corners["lowerLeft"] + corners["upperRight"],
    }


class Reference:
    def __init__(self, rid, s3, permission, entitled):
        self.rid, self.s3 = rid, s3
        self.permission, self.entitled = permission, entitled
        self.index = {}
        self.manifest = self.canonical = None
        self.generation = 0

    def allowed(self, edit=False):
        roles = ("owner", "edit") if edit else ("owner", "edit", "view")
        return self.permission(self.rid) in roles and self.entitled()

    def register(self, title, *, prefix=None, keys=None):
        if not self.allowed(True):
            raise PermissionError
        if bool(prefix) == bool(keys):
            raise ValueError("Choose one selection")
        for path in ([prefix] if prefix else keys):
            if not path.startswith("demo/") or ".." in path.split("/"):
                raise PermissionError
        self.generation += 1
        self.manifest = (title, prefix, tuple(keys or ()))
        self.canonical = None
        self.refresh()

    def refresh(self):
        if not self.manifest or not self.allowed(True):
            raise PermissionError
        revision = self.generation
        title, prefix, keys = self.manifest
        if prefix:
            pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket="fixture", Prefix=prefix)
            keys = sorted(item["Key"] for page in pages for item in page.get("Contents", []))
        facts = []
        distribution = []
        for key in keys:
            if not self.allowed(True) or not key.startswith(prefix or "demo/"):
                raise PermissionError
            item = self.s3.get_object(Bucket="fixture", Key=key)
            data = item["Body"].read()
            alias = f"file-{len(facts)}.tif"
            raster = extract(data)
            distribution.append(
                {
                    "@type": "DataDownload",
                    "contentUrl": alias,
                    "contentSize": len(data),
                    "encodingFormat": "image/tiff",
                }
            )
            facts.append(
                {
                    "@id": "#" + alias,
                    "name": "GeoTIFF",
                    "members": [alias],
                    "status": "published",
                    "spatialCoverage": raster["bounds"],
                    "identifier": item.get("VersionId") or item["ETag"],
                    **raster,
                }
            )
        if revision != self.generation or not self.allowed(True):
            raise PermissionError
        self.canonical = {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "@id": "urn:hydroshare:" + self.rid,
            "name": title,
            "distribution": distribution,
            "keywords": ["GeoTIFF"] if facts else [],
            "hasPart": facts,
        }
        self.index[self.rid] = json.dumps(self.canonical)

    def landing(self):
        return self.canonical if self.manifest and self.allowed() else None

    def search(self, query):
        doc = self.landing()
        if not doc or self.index.get(self.rid) != json.dumps(doc) or query.lower() not in doc["name"].lower():
            return [], {}
        return [self.rid], dict(Counter(doc["keywords"]))

    def remove(self):
        if self.permission(self.rid) not in ("owner", "edit"):
            raise PermissionError
        self.generation += 1
        self.manifest = self.canonical = None
        self.index.pop(self.rid, None)
