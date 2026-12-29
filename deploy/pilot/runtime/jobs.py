"""Standalone handlers for the existing two queues. No Django or source sidecars."""

import hashlib
import json

from pymongo import MongoClient
from settings import (
    configure,
    zone_for,
    owner_for,
    zones,
    META,
    creation_zones,
    local_guid,
)

configure()
from hs_event_s3.celery_app import celery_app as app  # noqa: E402
from hsextract.utils.s3 import (  # noqa: E402
    get_s3_client,
    zone_s3_config,
    _build_media_object,
    _create_s3_client,
)  # noqa: E402
from hsextract.content_types.raster.hs_cn_extraction import encode_raster_metadata  # noqa: E402

app.conf.update(include=[], task_acks_late=True, worker_prefetch_multiplier=1)
db = MongoClient("mongodb://atlas:27017/?directConnection=true").pilot
metadata = _create_s3_client(
    zone_s3_config["metadata"]
)  # output never emits input events
retry = dict(
    autoretry_for=(Exception,), retry_backoff=True, max_retries=3, ignore_result=True
)


def binding(bucket, key):
    rid, _, name = key.partition("/")
    zone = zone_for(rid)
    if not zone:
        raise ValueError("Unbound resource")
    if not (
        (bucket == META and name == ".hsmetadata/user_metadata.json")
        or (zone == "overlay" and bucket == META and name == ".hsmetadata/import.json")
        or (
            zone != "overlay"
            and bucket == zones[zone]["bucket_name"]
            and name.startswith("data/contents/")
        )
    ):
        raise ValueError("invalid zone or prefix")
    return zone, rid


@app.task(name="hs_event_s3.tasks.process_s3_event", **retry)
def receipt(bucket, object_path, username, **event):
    zone, rid = binding(bucket, object_path)
    if owner_for(rid) != username:
        raise ValueError("owner mismatch")
    db.receipts.update_one({"_id": rid}, {"$inc": {"accepted": 1}}, upsert=True)


@app.task(name="hs_event_s3.tasks.record_s3_download", ignore_result=True)
def downloaded(**event):
    # This deployment has no HydroShare visitor database.
    return


def read_json(key):
    try:
        return json.loads(metadata.get_object(Bucket=META, Key=key)["Body"].read())
    except metadata.exceptions.NoSuchKey:
        return {}


def put_json(key, value):
    metadata.put_object(
        Bucket=META,
        Key=key,
        Body=json.dumps(value, allow_nan=False).encode(),
        ContentType="application/ld+json",
    )


@app.task(name="hs_extract.tasks.extract_metadata", **retry)
def extract(bucket, object_path, **event):
    zone, rid = binding(bucket, object_path)
    if bucket != META:
        s3 = get_s3_client(zone)
        obj = s3.get_object(Bucket=bucket, Key=object_path)
        if obj["ContentLength"] > 10485760:
            raise ValueError("fixture size limit")
        data = obj["Body"].read()
        checksum = hashlib.sha256(data).hexdigest()
        key = (
            rid
            + "/extracted/"
            + hashlib.sha256(object_path.encode()).hexdigest()
            + ".json"
        )
        part = read_json(key)
        if part.get("sha256") != checksum:
            part = _build_media_object(bucket, object_path, len(data), checksum, zone)
            part.pop("contentUrl", None)
            part["name"] = object_path.split("/data/contents/", 1)[1]
            if object_path.lower().endswith((".tif", ".tiff")):
                import rasterio

                with (
                    rasterio.io.MemoryFile(data) as mem,
                    mem.open(driver="GTiff") as src,
                ):
                    if src.width * src.height * src.count > 8000000 or src.count > 32:
                        raise ValueError("fixture raster too large")
                # Upstream raster reader still expects the pre-normalization name.
                config = zone_s3_config[zone]
                config["endpoint_url"] = config["aws_s3_endpoint_url"]
                result = encode_raster_metadata(bucket + "/" + object_path, zone)
                part["subjectOf"] = result.model_dump(
                    mode="json", by_alias=True, exclude_none=True
                )
                part["description"] = "GeoTIFF · " + " × ".join(
                    str(d.shape) for d in result.dimensions
                )
            put_json(key, part)
    sync.apply_async(kwargs={"rid": rid}, queue="s3_events")


def import_parts(rid, record):
    """Resolve an inventory snapshot without giving workers upstream access."""
    from pathlib import Path
    import mimetypes
    import re
    from hsextract.content_types.raster.hs_cn_extraction import encode_raster_dataset

    parts = []
    for item in record["inventory"]:
        name = item["name"]
        part = {
            "@type": "MediaObject",
            "name": name,
            "pilotSource": "beta",
            "encodingFormat": mimetypes.guess_type(name)[0]
            or "application/octet-stream",
        }
        parts.append(part)
        if not item.get("pending"):
            continue
        key = rid + "/extracted/" + hashlib.sha256(name.encode()).hexdigest() + ".json"
        stage = item.get("scratch", "")
        if not re.fullmatch(rid + r"-[a-f0-9]{32}", stage):
            part["description"] = "Inventory only · raster outside extraction scope"
            continue
        path = Path("/scratch") / stage
        previous = read_json(key)
        if previous.get("sha256") == item["sha256"] and previous.get("subjectOf"):
            part.update(previous)
            path.unlink(missing_ok=True)
            continue
        try:
            import rasterio

            raw = path.read_bytes()
            if (
                not 0 < len(raw) <= 10485760
                or hashlib.sha256(raw).hexdigest() != item["sha256"]
            ):
                raise ValueError
            with rasterio.Env(
                GDAL_PAM_ENABLED="NO",
                GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                PROJ_NETWORK="OFF",
            ):
                with (
                    rasterio.io.MemoryFile(raw) as mem,
                    mem.open(driver="GTiff") as src,
                ):
                    if src.width * src.height * src.count > 8000000 or src.count > 32:
                        raise ValueError
                    result = encode_raster_dataset(src)
            part.update(
                sha256=item["sha256"],
                contentSize=str(len(raw)) + " bytes",
                subjectOf=result.model_dump(
                    mode="json", by_alias=True, exclude_none=True
                ),
                description="GeoTIFF · "
                + " × ".join(str(d.shape) for d in result.dimensions),
            )
            json.dumps(part, allow_nan=False)
        except Exception:
            part.pop("subjectOf", None)
            part["description"] = "Inventory only · raster extraction unavailable"
        put_json(key, part)
        path.unlink(missing_ok=True)
    return parts


@app.task(name="hs_event_s3.tasks.sync_discovery_collection", **retry)
def sync(rid):
    zone = zone_for(rid)
    if not zone:
        raise ValueError("Unbound resource")
    authored = read_json(rid + "/.hsmetadata/user_metadata.json")
    if zone in creation_zones and not authored:
        # No catalog entry until the resource has a validated authored title.
        return
    imported = read_json(rid + "/.hsmetadata/import.json") if zone == "overlay" else {}
    parts = (
        import_parts(rid, imported)
        if imported
        else [
            read_json(row["Key"])
            for page in metadata.get_paginator("list_objects_v2").paginate(
                Bucket=META, Prefix=rid + "/extracted/"
            )
            for row in page.get("Contents", [])
        ]
    )
    route = "/resource-v2/" + rid
    doc = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "@id": local_guid(rid) if zone in creation_zones else "urn:hydroshare:" + rid,
        "name": zone + " fixture",
        "description": "",
        "keywords": [],
        "hasPart": parts,
        "creator": []
        if zone == "overlay" or zone in creation_zones
        else [{"name": zone}],
        "contributor": [],
        **(authored or imported.get("metadata", {})),
        "identifier": [route],
        "url": route,
        "creativeWorkStatus": {"name": "Private"},
        "additionalType": "CompositeResource",
    }
    key = rid + "/.hsjsonld/dataset_metadata.json"
    if read_json(key) != doc:
        put_json(key, doc)
    db.discovery.replace_one(
        {"_id": rid},
        {
            "_id": rid,
            "zone": zone,
            "processing": (
                "Some rasters are inventory only"
                if any(
                    p.get("description", "").startswith("Inventory only") for p in parts
                )
                else None
            ),
            "owner": owner_for(rid),
            "document": [doc],
            "name": doc["name"],
            "description": doc["description"],
            "keywords": doc["keywords"],
            "content_types": [
                p["subjectOf"]["additionalType"] for p in parts if "subjectOf" in p
            ],
        },
        upsert=True,
    )
