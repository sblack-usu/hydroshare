from hs_extract.hsextract.utils.s3 import _build_media_object
import hashlib
from repository_api.models.files import is_sidecar
from repository_api.generations import Generation
from datetime import datetime, timezone
from uuid import UUID
import json
import re
import requests
import boto3
from pymongo import MongoClient
from botocore.exceptions import ClientError
from repository_api.settings import DATA, META, RID, ENABLED, configure
from hs_event_s3.celery_app import celery_app as app

config = configure()


s3 = boto3.client(
    "s3",
    **{
        k.replace("aws_s3_endpoint_url", "endpoint_url"): v
        for k, v in config["files"].items()
        if k.startswith("aws_")
    },
)
catalog = MongoClient(
    "mongodb://atlas:27017/?directConnection=true"
).repository.discovery
app.conf.update(include=[], task_acks_late=True, worker_prefetch_multiplier=1)
retry = dict(
    autoretry_for=(Exception,), retry_backoff=True, max_retries=5, ignore_result=True
)


def put(key, value):
    s3.put_object(
        Bucket=META,
        Key=key,
        Body=json.dumps(value, allow_nan=False).encode(),
        ContentType="application/ld+json",
    )


def raster(data):
    import rasterio
    from hs_extract.standalone_raster import encode_raster_dataset

    with rasterio.Env(
        GDAL_PAM_ENABLED="NO",
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        PROJ_NETWORK="OFF",
    ):
        with rasterio.io.MemoryFile(data) as mem, mem.open(driver="GTiff") as src:
            if src.width * src.height * src.count > 8000000 or src.count > 32:
                raise ValueError("Raster exceeds demo limits")
            dataset = encode_raster_dataset(src).model_dump(
                mode="json", by_alias=True, exclude_none=True
            )
            band = dataset["variableMeasured"][0]
            if src.descriptions[0]:
                band["name"] = src.descriptions[0]
            if src.units[0]:
                band["unit"] = src.units[0]
            tags = src.tags()
            if tags.get("TIFFTAG_IMAGEDESCRIPTION"):
                dataset["description"] = tags["TIFFTAG_IMAGEDESCRIPTION"]
            if tags.get("KEYWORDS"):
                dataset["keywords"] = [
                    x.strip() for x in tags["KEYWORDS"].split(",") if x.strip()
                ]
            return dataset


@app.task(name="hs_extract.tasks.extract_metadata", **retry)
def extract(bucket, object_path, **event):
    rid, _, name = object_path.partition("/")
    if not re.fullmatch(RID, rid):
        raise ValueError("Unknown resource key")
    if bucket == DATA and name.startswith("data/contents/"):
        try:
            obj = s3.get_object(Bucket=DATA, Key=object_path)
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            # Recheck the actual key on every event, including stale deliveries.
            token = hashlib.sha256(name.encode()).hexdigest()
            put(
                rid + "/.hsmetadata/deleted/" + token + ".json",
                {"removed": datetime.now(timezone.utc).isoformat()},
            )
            s3.delete_object(Bucket=META, Key=rid + "/extracted/" + token + ".json")
            sync.delay(rid)
            return
        data = obj["Body"].read()
        part = _build_media_object(
            DATA,
            object_path,
            len(data),
            hashlib.sha256(data).hexdigest(),
            config["files"]["aws_s3_endpoint_url"],
        )
        part.pop("contentUrl", None)
        part["etag"] = obj["ETag"]
        if identity := obj["Metadata"].get("hs-file-id"):
            part["hs:fileIdentity"] = identity
        token = hashlib.sha256(name.encode()).hexdigest()
        s3.delete_object(
            Bucket=META, Key=rid + "/.hsmetadata/deleted/" + token + ".json"
        )
        part["name"] = name.removeprefix("data/contents/")
        if "GeoTIFF" in ENABLED and name.lower().endswith(
            tuple(ENABLED["GeoTIFF"]["extensions"])
        ):
            try:
                result = raster(data)
                json.dumps(result, allow_nan=False)
                part["subjectOf"] = result
            except Exception:
                part["description"] = "GeoTIFF extraction failed"
        put(
            rid + "/extracted/" + hashlib.sha256(name.encode()).hexdigest() + ".json",
            part,
        )
    elif bucket != META or (
        name != ".hsmetadata/user_metadata.json" and not is_sidecar(name)
    ):
        raise ValueError("Unsupported input")
    if event.get("content_sha256") and event.get("user_id"):
        fingerprint = hashlib.sha256(
            (name + "$" + event["content_sha256"]).encode()
        ).hexdigest()
        put(
            rid + "/.hsmetadata/receipts/" + fingerprint + ".json",
            {
                "user_id": event["user_id"],
                "observed": datetime.now(timezone.utc).isoformat(),
            },
        )
    sync.delay(rid)


@app.task(name="hs_event_s3.tasks.sync_discovery_collection", **retry)
def sync(rid):
    response = requests.get("http://auth:8001/state/" + rid, timeout=5)
    response.raise_for_status()
    state = response.json()
    now = datetime.now(timezone.utc).isoformat()
    generation = Generation(s3, rid, now)
    authored = dict(generation.resource)
    parts = [
        generation.file(row["Key"][len(rid) + 1 :])
        for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=META, Prefix=rid + "/extracted/"
        )
        for row in page.get("Contents", [])
    ]
    previous = generation.previous
    if isinstance(authored.get("creator"), str):
        authored["creator"] = [{"name": authored["creator"], "@type": "Person"}]
    doc = {
        "dateCreated": (previous or {}).get("dateCreated", now),
        "dateModified": now,
        **(
            {"datePublished": (previous or {}).get("datePublished") or now}
            if state["published"]
            else {}
        ),
        "@context": "https://schema.org",
        "@type": "Dataset",
        "@id": UUID(hex=rid).urn,
        "identifier": state["doi"] or rid,
        "hasPart": parts,
        **authored,
        "creativeWorkStatus": "Published" if state["published"] else "Private",
    }
    latest = requests.get("http://auth:8001/state/" + rid, timeout=5)
    latest.raise_for_status()
    if state != latest.json():
        raise ValueError("Lifecycle changed")
    generation.promote(doc)
    # Keep protected provenance and its summary out of the existing Discover projection.
    doc = {k: v for k, v in doc.items() if not k.startswith(("hs:", "prov:"))}
    doc["hasPart"] = [
        {
            "name": p["name"],
            **(
                {
                    "subjectOf": {
                        "spatialCoverage": p["subjectOf"].get("spatialCoverage", {})
                    }
                }
                if "subjectOf" in p
                else {}
            ),
        }
        for p in parts
    ]
    raster = any("subjectOf" in p for p in parts)
    people = [
        p["name"]
        for p in doc.get("creator", []) + doc.get("contributor", [])
        if p.get("name")
    ]
    funders = [
        f.get("funder", {}).get("name") or f.get("name") for f in doc.get("funding", [])
    ]
    types = (["file"] if parts else []) + (["GeoTIFF"] if raster else [])
    catalog.replace_one(
        {"_id": rid},
        {
            **doc,
            "raster": raster,
            "people": people,
            "funders": funders,
            "content_types": types,
            "firstAuthor": next(iter(people), ""),
            "files": [p["name"] for p in parts],
        },
        upsert=True,
    )
