from hs_extract.hsextract.utils.s3 import _build_media_object
import hashlib
from datetime import datetime, timezone
from uuid import UUID
import json
import re
import requests
import boto3
from pymongo import MongoClient
from settings import DATA, META, RID, ENABLED, configure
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


def read(key):
    return json.loads(s3.get_object(Bucket=META, Key=key)["Body"].read())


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
            return encode_raster_dataset(src).model_dump(
                mode="json", by_alias=True, exclude_none=True
            )


@app.task(name="hs_extract.tasks.extract_metadata", **retry)
def extract(bucket, object_path, **event):
    rid, _, name = object_path.partition("/")
    if not re.fullmatch(RID, rid):
        raise ValueError("Unknown resource key")
    if bucket == DATA and name.startswith("data/contents/"):
        data = s3.get_object(Bucket=DATA, Key=object_path)["Body"].read()
        part = _build_media_object(
            DATA,
            object_path,
            len(data),
            hashlib.sha256(data).hexdigest(),
            config["files"]["aws_s3_endpoint_url"],
        )
        part.pop("contentUrl", None)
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
    elif bucket != META or name != ".hsmetadata/user_metadata.json":
        raise ValueError("Unsupported input")
    sync.delay(rid)


@app.task(name="hs_event_s3.tasks.sync_discovery_collection", **retry)
def sync(rid):
    response = requests.get("http://auth:8001/state/" + rid, timeout=5)
    response.raise_for_status()
    state = response.json()
    authored = read(rid + "/.hsmetadata/user_metadata.json")
    parts = [
        read(row["Key"])
        for page in s3.get_paginator("list_objects_v2").paginate(
            Bucket=META, Prefix=rid + "/extracted/"
        )
        for row in page.get("Contents", [])
    ]
    if "GeoTIFF" not in ENABLED:
        for part in parts:
            part.pop("subjectOf", None)
    previous = catalog.find_one({"_id": rid}, {"dateCreated": 1, "datePublished": 1})
    now = datetime.now(timezone.utc).isoformat()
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
    put(rid + "/.hsjsonld/dataset_metadata.json", doc)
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
