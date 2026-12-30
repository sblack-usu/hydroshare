from hs_extract.hsextract.utils.s3 import _build_media_object
import hashlib
import os
import redis
from time import monotonic
from repository_api.inventory import revise, read
from repository_api.semantics import manifests
from repository_api.settings import AUTHORED, MANAGED
from repository_api.models.files import scope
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


if MANAGED:
    from repository_api.gcs import store

    s3 = store()
else:
    s3 = boto3.client(
        "s3",
        **{
            k.replace("aws_s3_endpoint_url", "endpoint_url"): v
            for k, v in config["files"].items()
            if k.startswith("aws_")
        },
    )
catalog = MongoClient(
    os.getenv("ATLAS_URI", "mongodb://atlas:27017/?directConnection=true")
).repository.discovery
app.conf.update(include=[], task_acks_late=True, worker_prefetch_multiplier=1)
retry = dict(
    autoretry_for=(Exception,), retry_backoff=True, max_retries=5, ignore_result=True
)


pending = redis.Redis.from_url(os.environ["CELERY_BROKER_URL"], decode_responses=True)


def changed(rid, token):
    if MANAGED:
        return
    if token:
        pending.sadd("dirty:" + rid, token)
    if pending.set("scheduled:" + rid, 1, nx=True, ex=600):
        sync.apply_async(args=[rid], countdown=0.6 if token else 0)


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
    return extract_current(bucket, object_path, **event)


def extract_current(bucket, object_path, **event):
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
            changed(rid, token)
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
    changed(
        rid,
        (
            scope(name.removeprefix("data/contents/"))
            if bucket == DATA
            else (None if name == AUTHORED else name.split("/")[2])
        ),
    )


@app.task(name="hs_event_s3.tasks.sync_discovery_collection", **retry)
def sync(rid):
    started = monotonic()
    pending.delete("scheduled:" + rid)
    dirty = pending.smembers("dirty:" + rid)
    response = requests.get("http://auth:8001/state/" + rid, timeout=5)
    response.raise_for_status()
    rebuild(rid, dirty, response.json(), started)


def rebuild(rid, dirty, state, started, batch=None):
    now = datetime.now(timezone.utc).isoformat()
    generation = Generation(s3, rid, now)
    authored = dict(generation.resource)
    refs, extent, files, delta = revise(generation, dirty)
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
        "hs:fileCount": refs["files"]["count"],
        **({"hs:preview": extent} if extent else {}),
        **authored,
        "subjectOf": list(manifests(rid, generation.id, UUID(hex=rid).urn, refs))
        + authored.get("subjectOf", []),
        "hs:inventoryVersion": 1,
        "creativeWorkStatus": "Published" if state["published"] else "Private",
    }
    if not MANAGED:
        latest = requests.get("http://auth:8001/state/" + rid, timeout=5)
        latest.raise_for_status()
        if state != latest.json():
            raise ValueError("Lifecycle changed")
    generation.promote(doc, batch=batch)
    indexed = monotonic()
    project(rid, doc, generation, refs, extent, files, previous, delta)
    if not MANAGED:
        timings(rid, dirty, generation, started, indexed)


def project(rid, doc, generation, refs, extent, files, previous=None, delta=True):
    old = catalog.find_one({"_id": rid}, {"generation": 1})
    card = {
        k: v
        for k, v in doc.items()
        if k != "subjectOf" and not k.startswith(("hs:", "prov:"))
    }
    people = [
        p["name"]
        for p in doc.get("creator", []) + doc.get("contributor", [])
        if p.get("name")
    ]
    funders = [
        f.get("funder", {}).get("name") or f.get("name") for f in doc.get("funding", [])
    ]
    raster = bool(refs["types"]["count"])
    card.update(
        people=people,
        funders=funders,
        raster=raster,
        firstAuthor=next(iter(people), ""),
        content_types=(["file"] if files else []) + (["GeoTIFF"] if raster else []),
        generation=doc["hs:generation"],
        fileCount=refs["files"]["count"],
        hasPart=[{"subjectOf": {"spatialCoverage": extent}}] if extent else [],
    )
    if (
        not old
        or old.get("generation") != (previous or {}).get("hs:generation")
        or delta
    ):
        card["files"] = [
            p["name"]
            for row in files.values()
            for p in read(generation, "files", row["sha256"]).values()
        ]
        catalog.replace_one({"_id": rid}, card, upsert=True)
    else:
        # Keep matching names in Atlas, avoid resending them for description/override changes.
        stale = {
            k: ""
            for k in (previous or {})
            if k not in card and not k.startswith(("hs:", "prov:"))
        }
        catalog.update_one({"_id": rid}, {"$set": card, "$unset": stale})


def timings(rid, dirty, generation, started, indexed):
    if dirty:
        pending.srem("dirty:" + rid, *dirty)
    pending.set(
        "timing:" + rid,
        json.dumps(
            {
                "dirty": len(dirty),
                "merge_s": indexed - started,
                "index_write_s": monotonic() - indexed,
                "generation": generation.id,
            }
        ),
        ex=3600,
    )
