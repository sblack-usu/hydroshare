"""Check a disposable S3 grant. Pass the real credentials response via stdin only."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tempfile
from urllib.request import urlopen
from urllib.error import HTTPError
import ssl

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

record = json.loads(sys.stdin.readline())
url = sys.argv[1]
assert url.startswith("https://")
ca = os.getenv("AWS_CA_BUNDLE")
ctx = ssl.create_default_context(cafile=ca)
rid = record["id"]
keys = record["keys"]
client = boto3.client(
    "s3",
    endpoint_url=url,
    region_name="us-east-1",
    **keys,
    config=Config(
        s3={"addressing_style": "path", "payload_signing_enabled": True},
        retries={"max_attempts": 2},
        request_checksum_calculation="when_required",
    ),
)
bucket = "repo-data"
prefix = rid + "/data/contents/"
key = prefix + "probe/Snow pack (3).csv"
data = b"day,depth_mm\n1,123\n2,128\n"


def denied(fn):
    try:
        fn()
    except ClientError as exc:
        assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403
        return
    raise AssertionError("Expected 403")


for path in (
    "/",
    "/api/config",
    "/docs",
    "/health",
    "/minio/health/live",
    "/repo-metadata/",
    "/repo-data/" + prefix + "test.csv",
):
    try:
        urlopen(url + path, context=ctx, timeout=30)
    except HTTPError as e:
        assert e.code == 403
    else:
        raise AssertionError("Unexpected anonymous access")
print("PASS anonymous and management paths denied", flush=True)


def listing():
    return client.list_objects_v2(Bucket=bucket, Prefix=prefix)


def read():
    return client.get_object(Bucket=bucket, Key=key)["Body"].read()


def put(name, body):
    return client.put_object(Bucket=bucket, Key=name, Body=body, IfNoneMatch="*")


invalid = boto3.client(
    "s3",
    endpoint_url=url,
    region_name="us-east-1",
    config=client.meta.config,
    aws_access_key_id=keys["aws_access_key_id"],
    aws_secret_access_key="invalid-test-only",
)
denied(lambda: invalid.list_objects_v2(Bucket=bucket, Prefix=prefix))
print("PASS invalid signature denied", flush=True)
listing()
print("PASS scoped ListObjectsV2", flush=True)
denied(
    lambda: client.list_objects_v2(
        Bucket=bucket, Prefix=record["other"] + "/data/contents/"
    )
)
denied(
    lambda: client.get_object(
        Bucket=bucket, Key=record["other"] + "/data/contents/private.csv"
    )
)
print("PASS other resource denied", flush=True)
if not any(item["Key"] == key for item in listing().get("Contents", [])):
    put(key, data)
assert read() == data
assert client.head_object(Bucket=bucket, Key=key)["ContentLength"] == len(data)
assert key in {item["Key"] for item in listing()["Contents"]}
print(
    "PASS boto3 create-only PUT, GET, HEAD and list with spaces and parentheses",
    flush=True,
)
with tempfile.TemporaryDirectory() as tmp:
    env = dict(
        os.environ,
        AWS_ACCESS_KEY_ID=keys["aws_access_key_id"],
        AWS_SECRET_ACCESS_KEY=keys["aws_secret_access_key"],
        AWS_EC2_METADATA_DISABLED="true",
    )
    for name in ["AWS_SESSION_TOKEN", "AWS_PROFILE", "AWS_SECURITY_TOKEN"]:
        env.pop(name, None)
    cli = ["aws", "--region", "us-east-1", "--endpoint-url", url, "s3api"]
    dest = Path(tmp) / "download.csv"
    for args in [
        ["list-objects-v2", "--bucket", bucket, "--prefix", prefix],
        ["get-object", "--bucket", bucket, "--key", key, str(dest)],
    ]:
        r = subprocess.run(cli + args, env=env, capture_output=True, timeout=45)
        assert r.returncode == 0, (args[0], r.returncode)
    assert hashlib.sha256(dest.read_bytes()).digest() == hashlib.sha256(data).digest()
print("PASS AWS CLI list and SHA-256 download", flush=True)
put(prefix + "probe/complete.txt", b"done")
for _ in range(20):
    time.sleep(2)
    try:
        listing()
    except ClientError:
        break
denied(listing)
denied(read)
denied(lambda: put(prefix + "probe/denied.txt", b"blocked"))
assert int(keys["aws_access_key_id"].split(":")[-1]) > time.time()
print(
    "PASS live revocation using same unexpired credentials for list, read and write",
    flush=True,
)
