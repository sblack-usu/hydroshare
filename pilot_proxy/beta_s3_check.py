"""One optional test on a new pilot-only metadata key. Never replace user_metadata.json."""

import secrets
import time
from contextlib import closing
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from beta_login import require
from beta_page import private

RID = "11111111111111111111111111111111"
BUCKET = "hydroshare-sandbox-dev-cloud-native-resource"
ENDPOINT = "https://s3.beta.hydroshare.org"


class ConditionIgnored(Exception):
    pass


def diagnosis(err):
    if isinstance(err, ConditionIgnored):
        return "Upstream accepted a duplicate create or stale update. Conditional protection failed."
    if isinstance(err, ClientError):
        status = err.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        action = "write" if err.operation_name == "PutObject" else "read"
        if status in (401, 403):
            return "S3 " + action + " denied. Check authorization, signing and beta edit settings."
        if status in (405, 501):
            return "S3 " + action + " operation or required headers unsupported."
        if status == 412:
            return "Unexpected S3 precondition failure."
        return "S3 " + action + " request failed."
    return "Storage routing, delegation, verification or credential cleanup incomplete."


def verify(api, token, deadline, rid, *, record=None):
    if record is None:
        record = []
    require(rid == RID and api.base.startswith("http://127.0.0.1:"))
    loc = api.call("/hsapi/resource/s3/" + rid + "/", token=token)
    require(
        loc["bucket"] == BUCKET and loc["zone"] == "hydroshare" and loc["prefix"] == rid + "/data/contents/"
    )
    target = dict(Bucket=BUCKET, Key=rid + "/.hsmetadata/pilot-test-" + secrets.token_hex(16) + ".json")
    with api.credentials(rid, token, deadline, record=record) as (key, secret, expiry):
        with closing(
            boto3.client(
                "s3",
                endpoint_url=ENDPOINT,
                region_name="us-east-1",
                aws_access_key_id=key,
                aws_secret_access_key=secret,
                config=Config(
                    request_checksum_calculation="when_required",
                    signature_version="s3v4",
                    s3={"addressing_style": "path"},
                    proxies={},
                    connect_timeout=4,
                    read_timeout=7,
                    retries={"total_max_attempts": 1},
                ),
            )
        ) as client:

            def guard(request, **kwargs):
                url = urlsplit(request.url)
                require(
                    url.scheme == "https"
                    and url.netloc == "s3.beta.hydroshare.org"
                    and url.path == "/" + BUCKET + "/" + target["Key"]
                    and not url.query
                    and request.method in ("GET", "PUT")
                )
                private(api, token, rid)
                require(time.time() + 15 < expiry)

            client.meta.events.register("before-send.s3", guard)

            def put(body, **condition):
                return client.put_object(**target, Body=body, ContentType="application/json", **condition)[
                    "ETag"
                ]

            def check(body, etag):
                obj = client.get_object(**target)
                with closing(obj["Body"]) as stream:
                    require(obj["ETag"] == etag and stream.read(256) == body)

            first = b'{"name":"Disposable pilot check"}'
            second = b'{"name":"Disposable pilot revision"}'
            etag = put(first, IfNoneMatch="*")
            record.append("created")
            check(first, etag)
            record.append("readback")
            for condition in ({"IfNoneMatch": "*"}, {"IfMatch": '"00000000000000000000000000000000"'}):
                try:
                    put(first, **condition)
                except ClientError as err:
                    if err.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
                        raise
                    record.append("duplicate_rejected" if "IfNoneMatch" in condition else "stale_rejected")
                else:
                    raise ConditionIgnored
            check(first, etag)
            record.append("unchanged")
            revised = put(second, IfMatch=etag)
            require(revised != etag)
            check(second, revised)
            record.append("conditional_update_verified")
    return target["Key"]


def audited_verify(directory, api, token, deadline, rid):
    import json
    import os
    import tempfile

    steps = []
    report = {"time": int(time.time()), "completed": steps, "outcome": "incomplete"}
    try:
        key = verify(api, token, deadline, rid, record=steps)
        report["outcome"] = "passed"
        return key
    except Exception as err:
        report["outcome"] = diagnosis(err)
        raise
    finally:
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
                json.dump(report, out)
            os.replace(out.name, directory / "last-storage-check.json")
        except OSError:
            print("Unable to save storage check status", flush=True)
