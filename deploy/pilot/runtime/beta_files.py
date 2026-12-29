"""Read only. Sign for the beta host and route the signed request through hs_s3_proxy."""

from contextlib import closing, contextmanager
from urllib.parse import urlsplit, unquote
import time
import boto3
from botocore.config import Config
from beta_access import location, catalog
from beta_login import require
from settings import zones, safe_file


@contextmanager
def delegated(request, rid):
    api, token, _, _, deadline = request.state.beta
    loc = location(request, rid)
    endpoint = zones["beta"]["aws_s3_endpoint_url"]
    with api.credentials(rid, token, deadline, read_location=loc) as (key, secret, expires):
        with closing(
            boto3.client(
                "s3",
                endpoint_url=endpoint,
                region_name="us-east-1",
                aws_access_key_id=key,
                aws_secret_access_key=secret,
                config=Config(
                    signature_version="s3v4",
                    request_checksum_calculation="when_required",
                    response_checksum_validation="when_required",
                    proxies={},
                    connect_timeout=5,
                    read_timeout=25,
                    retries={"total_max_attempts": 1},
                    s3={"addressing_style": "path"},
                ),
            )
        ) as client:

            def relay(request, **kw):
                u = urlsplit(request.url)
                base = "/" + loc["bucket"]
                path = unquote(u.path, errors="strict")
                require(
                    request.method == "GET"
                    and request.url.startswith(endpoint + "/")
                    and (path.rstrip("/") == base or path.startswith(base + "/" + rid + "/data/contents/"))
                    and time.time() + 5 < expires
                )
                request.url = "http://s3-proxy:9000" + request.url[len(endpoint) :]

            client.meta.events.register("before-send.s3", relay)
            yield client, loc["bucket"]


class InventoryError(Exception):
    pass


def listing(client, base, bucket):
    result = {}
    args = dict(Bucket=bucket, Prefix=base, MaxKeys=1000)
    seen = set()
    for _ in range(100):
        page = client.list_objects_v2(**args)
        # The proxy routes aliases to its physical bucket and returns that Name.
        # Never use the echoed Name as a destination. Prefix and all keys remain mandatory.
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
        token = page.get("NextContinuationToken")
        if page.get("IsTruncated") is False and not token:
            return result
        if page.get("IsTruncated") is not True or not token or token in seen:
            raise InventoryError("Incomplete S3 listing")
        args["ContinuationToken"] = token
        seen.add(token)
    raise InventoryError("Inventory exceeded page bound")


def inventory(request, rid):
    api = request.state.beta[0]
    if api.scope == "read write":
        with delegated(request, rid) as (client, bucket):
            base = rid + "/data/contents/"
            keys = listing(client, base, bucket)
        names = [k[len(base) :] for k in keys if safe_file(k[len(base) :])]
        if names:
            return names
    return list(catalog(request, rid))


def read(request, rid, key):
    with delegated(request, rid) as (client, bucket):
        response = client.get_object(Bucket=bucket, Key=rid + "/" + key)
        with closing(response["Body"]) as stream:
            data = stream.read(10485761)
        return data
