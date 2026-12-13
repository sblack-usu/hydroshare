"""Read-only sizing benchmark for Discovery index layouts."""
import json
import mimetypes
import math
from pathlib import PurePosixPath

from bson import BSON
from django.core.management.base import BaseCommand, CommandError

from hs_core.hydroshare_atlas_discovery_collection import (
    MongoDBClient, _s3_client_for_bucket, _load_metadata,
)

MIB = 1024 * 1024
FIELDS = ("name", "description", "additionalType", "variableMeasured",
          "spatialCoverage", "temporalCoverage", "keywords", "measurementTechnique")


def project(metadata):
    return {key: metadata[key] for key in FIELDS if key in metadata}


def sizes(values):
    ordered = sorted(values)
    if not ordered:
        return {"count": 0}
    def percentile(p):
        return ordered[max(0, math.ceil(p * len(ordered)) - 1)]
    return {"count": len(ordered), "p50": percentile(.5),
            "p95": percentile(.95), "p99": percentile(.99),
            "max": ordered[-1], "total": sum(ordered),
            "over_8_mib": sum(v > 8 * MIB for v in ordered),
            "over_16_mib": sum(v > 16 * MIB for v in ordered)}


def candidate_sizes(resource, content, files):
    parent = dict(resource)
    parent.pop("_id", None)
    rid = parent["_s3_filepath"].split("/", 1)[0]
    root = {"resource_id": rid, "kind": "resource", "metadata": parent}
    children = [
        {"resource_id": rid, "kind": kind, "metadata": child}
        for kind, group in (("content", content), ("file", files))
        for child in group
    ]
    # Include an ObjectId-sized field in every candidate to approximate stored BSON.
    from bson import ObjectId
    def measure(doc):
        return len(BSON.encode({"_id": ObjectId(), **doc}))
    return {
        "embedded": [measure({**root, "content": content, "files": files})],
        "separate": [measure(root)] + [measure(c) for c in children],
        "denormalized": [measure(root)] + [
            measure({**c, "parent": project(parent),
                     "creator": parent.get("creator", [])}) for c in children],
    }


def inventory(bucket, rid):
    client = _s3_client_for_bucket(bucket)
    def objects(prefix):
        for page in client.get_paginator("list_objects_v2").paginate(
                Bucket=bucket, Prefix=prefix):
            yield from page.get("Contents", [])
    prefix = rid + "/data/contents/"
    files = []
    for obj in objects(prefix):
        path = obj["Key"][len(prefix):]
        if not path or path.endswith("/"):
            continue
        name = PurePosixPath(path).name
        files.append({"path": path, "name": name,
                      "extension": PurePosixPath(name).suffix.lower(),
                      "size": obj["Size"],
                      "inferred_media_type": mimetypes.guess_type(name)[0]})
    prefix = rid + "/.hsjsonld/"
    content = []
    for obj in objects(prefix):
        key = obj["Key"]
        relative = key[len(prefix):]
        if (not relative.endswith(".json") or
                relative in ("dataset_metadata.json", "has_parts.json") or
                PurePosixPath(relative).name == "file_manifest.json"):
            continue
        metadata = _load_metadata(bucket, key)
        if not isinstance(metadata, dict) or not metadata.get("additionalType"):
            continue
        content.append({"metadata_key": relative, **project(metadata)})
    return content, files


class Command(BaseCommand):
    help = "Measure candidate Discovery BSON sizes without writing to S3 or MongoDB."

    def add_arguments(self, parser):
        parser.add_argument("--bucket", required=True,
                            help="S3 bucket containing sampled resources")
        parser.add_argument("--sample", type=int, default=100)
        parser.add_argument("--resource-id", action="append", default=[],
                            help="Explicit resource IDs (e.g. largest inventories); overrides random sampling")

    def handle(self, *args, **options):
        if options["sample"] < 1:
            raise CommandError("--sample must be positive")
        collection = MongoDBClient.get_discovery_collection()
        public = {"creativeWorkStatus.name": {"$in": ["Public", "Published"]}}
        ids = options["resource_id"]
        if ids:
            query = {**public, "_s3_filepath": {"$in": [
                rid + "/.hsjsonld/dataset_metadata.json" for rid in ids]}}
            resources = collection.find(query)
        else:
            resources = collection.aggregate([
                {"$match": public}, {"$sample": {"size": options["sample"]}}])
        rows, errors = [], []
        totals = {key: [] for key in ("embedded", "separate", "denormalized")}
        for resource in resources:
            rid = resource["_s3_filepath"].split("/", 1)[0]
            try:
                # Verify the selected bucket actually contains the resource root.
                _s3_client_for_bucket(options["bucket"]).head_object(
                    Bucket=options["bucket"], Key=resource["_s3_filepath"])
                content, files = inventory(options["bucket"], rid)
                measured = candidate_sizes(resource, content, files)
                for key, values in measured.items():
                    totals[key].extend(values)
                rows.append({"resource_id": rid, "files": len(files),
                             "content_types": len(content),
                             "layouts": {key: sizes(values)
                                         for key, values in measured.items()}})
            except Exception as exc:
                errors.append({"resource_id": rid, "error_type": type(exc).__name__})
        report = {"bucket": options["bucket"], "sampled": len(rows),
                  "errors": errors, "file_counts": sizes([r["files"] for r in rows]),
                  "content_counts": sizes([r["content_types"] for r in rows]),
                  "layouts": {key: sizes(values) for key, values in totals.items()},
                  "resources": rows,
                  "limitations": ["Legacy JSON-LD layout only; not a publication snapshot.",
                                  "Media types inferred from names, not authoritative.",
                                  "BSON sizes are not Atlas index sizes or latency."]}
        self.stdout.write(json.dumps(report, indent=2))
        if not rows or errors:
            raise CommandError("Incomplete sample; see JSON report.")
