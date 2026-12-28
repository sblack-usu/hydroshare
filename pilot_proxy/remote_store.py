"""Exclusive writer experiment. No overwrite, delete or arbitrary destination."""

import json
import time
from contextlib import closing, contextmanager
from urllib.parse import urlsplit, unquote
import boto3
from botocore.config import Config
from beta_s3_check import RID, BUCKET, ENDPOINT
from beta_login import require
from conditional_store import Conflict
from pilot_files import parts

BASE = RID + "/data/contents/"
META = BASE + ".hsmetadata/"
REV = META + "revisions/"


@contextmanager
def delegated(handler):
    host = handler.server
    sid, rid, loc = getattr(handler, "owned", None) or host.fixture
    base = rid + "/data/contents/"
    read_location = loc if getattr(handler, "browse_only", False) else None
    bucket = loc["bucket"]
    require(
        loc["prefix"] == base
        and (bucket == BUCKET and loc["zone"] == "hydroshare" or (read_location and handler.read_only))
    )
    token, deadline = host.sessions[sid]
    with host.provider.credentials(
        rid, token, deadline, record=handler.inventory_steps, read_location=read_location
    ) as (key, secret, expiry):
        config = Config(
            signature_version="s3v4",
            request_checksum_calculation="when_required",
            proxies={},
            connect_timeout=4,
            read_timeout=10,
            retries={"total_max_attempts": 1},
            s3={"addressing_style": "path"},
        )
        with closing(
            boto3.client(
                "s3",
                endpoint_url=ENDPOINT,
                region_name="us-east-1",
                config=config,
                aws_access_key_id=key,
                aws_secret_access_key=secret,
            )
        ) as client:

            def guard(request, **kw):
                # Default deny. Only the single explicitly selected ordinary file may be written.
                if request.method == "PUT":
                    target = getattr(handler, "approved_data_key", None)
                    require(
                        target
                        and not urlsplit(request.url).query
                        and unquote(urlsplit(request.url).path) == "/" + BUCKET + "/" + target
                        and ordinary_file(target, base)
                    )
                url = urlsplit(request.url)
                require(
                    url.scheme == "https"
                    and url.netloc == "s3.beta.hydroshare.org"
                    and (
                        url.path.startswith("/" + bucket + "/" + base)
                        or (request.method == "GET" and url.path.rstrip("/") == "/" + bucket)
                    )
                )
                require(
                    time.time() + 15 < expiry
                    and request.method
                    in (("GET",) if getattr(handler, "read_only", False) else ("GET", "PUT"))
                )

            client.meta.events.register("before-send.s3", guard)
            handler.inventory_steps.append("client_ready")
            yield client


class InventoryError(Exception):
    pass


def listing(client, base=BASE, sizes=None, bucket=BUCKET, metrics=None):
    result = {}
    args = dict(Bucket=bucket, Prefix=base, MaxKeys=1000)
    seen = set()
    for _ in range(100):
        page = client.list_objects_v2(**args)
        # The proxy routes aliases to its physical bucket and returns that Name.
        # Never use the echoed Name as a destination. Prefix and all keys remain mandatory.
        if metrics is not None:
            metrics["pages"] = _ + 1
            metrics["alias"] = int(page.get("Name", bucket) != bucket)
        if page.get("Prefix") != base or page.get("CommonPrefixes"):
            raise InventoryError("S3 listing prefix mismatch")
        rows = page.get("Contents", [])
        if page.get("KeyCount", len(rows)) != len(rows):
            raise InventoryError("S3 listing count mismatch")
        for row in rows:
            key = row["Key"]
            if not key.startswith(base) or key in result or not row.get("ETag"):
                raise InventoryError("Missing tag, duplicate or out-of-scope key")
            result[key] = row["ETag"]
            if sizes is not None:
                sizes[key] = int(row["Size"])
        token = page.get("NextContinuationToken")
        if page.get("IsTruncated") is False and not token:
            return result
        if page.get("IsTruncated") is not True or not token or token in seen:
            raise InventoryError("Incomplete S3 listing")
        args["ContinuationToken"] = token
        seen.add(token)
    raise InventoryError("Inventory exceeded page bound")


def diagnostic(err, steps):
    from botocore.exceptions import ClientError

    if isinstance(err, InventoryError):
        message = str(err)
    elif isinstance(err, Conflict):
        message = "Inventory conflicts with the verified cache or reserved metadata already exists"
    elif isinstance(err, ClientError):
        status = err.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        message = "S3 listing failed" + (" (HTTP %d)" % status if type(status) is int else "")
    else:
        message = "Storage verification failed at " + (steps[-1] if steps else "location or authorization")
    if "account_issued" in steps and "account_deleted" not in steps:
        message += ". Account cleanup unconfirmed"
    return message


def verify_cache(root, client, base=BASE):
    if (root / "uncertain").exists():
        raise Conflict
    state = root / "verified.json"
    current = listing(client, base)
    if state.exists():
        if current != json.loads(state.read_text()):
            raise Conflict
    elif (root / "current").exists() or parts(root):
        raise Conflict
    return current


def ordinary_file(key, base):
    from owned_files import visible

    name = key[len(base) :]
    return key.startswith(base) and visible(name) and "/" not in name and "%" not in name


def prepare(handler, root, files):
    """Pilot metadata never goes to the upstream client. Only new ordinary files do."""
    rid = getattr(handler, "owned", (None, RID))[1]
    base = rid + "/data/contents/"
    store = getattr(handler.server, "pilot_store", None)
    if store:
        store.check(rid)
    pending = root / "uncertain"
    upload = getattr(handler, "file_upload", None)
    handler.read_only = not upload
    with handler.server.remote(handler) as client:
        inventory = verify_cache(root, client, base)
        if getattr(handler, "baseline", inventory) != inventory:
            raise Conflict
        if upload:
            raw, fact = upload
            key = base + fact["name"]
            require(ordinary_file(key, base))
            if key in inventory or any(k.startswith(key + "/") for k in inventory):
                raise Conflict
            if hasattr(handler, "owned"):
                from owned_files import catalog, visible

                if not any(visible(k[len(base) :]) for k in inventory):
                    token = handler.server.sessions[handler.owned[0]][0]
                    known = catalog(handler, rid, token, base)
                    if any(visible(k[len(base) :]) for k in known):
                        raise Conflict
            handler.check_write()
            if listing(client, base) != inventory:
                raise Conflict
            with pending.open("x") as f:
                f.write("Verifying new data file")
            handler.approved_data_key = key
            try:
                result = client.put_object(Bucket=BUCKET, Key=key, Body=raw, IfNoneMatch="*")
            finally:
                handler.approved_data_key = None
            obj = client.get_object(Bucket=BUCKET, Key=key)
            with closing(obj["Body"]) as stream:
                require(stream.read(len(raw) + 1) == raw and obj["ETag"] == result["ETag"])
            inventory[key] = obj["ETag"]
            require(listing(client, base) == inventory)
    handler.check_write()
    if not upload:
        with pending.open("x") as f:
            f.write("Publishing pilot metadata")
    if store:
        store.save(rid, files, inventory)

    def finish():
        pending.write_text(json.dumps(inventory))
        pending.replace(root / "verified.json")

    return finish
