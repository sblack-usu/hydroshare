"""Run with uv run --with boto3 tests/integration/scoped_test.py against the loopback deployment."""

import os
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from acceptance import call, until


def denied(fn):
    try:
        fn()
    except ClientError as exc:
        assert exc.response["ResponseMetadata"]["HTTPStatusCode"] in (400, 403)
        return
    raise AssertionError("Unexpected S3 access")


def create():
    return call("/api/resources", "POST", {"name": "Scoped S3"}, status=202)[0]["id"]


assert call("/api/config")[0]["doiMode"] == "mock"
rid = create()
other = create()
access = "/api/resources/" + rid + "/access/"
call(access, "PUT", {"user_id": "bob", "privilege": 2}, status=202)
keys = call("/api/resources/" + rid + "/credentials", "POST", user="bob")[0]
client = boto3.client(
    "s3",
    endpoint_url="http://127.0.0.1:" + os.getenv("REPO_S3_PORT", "19191"),
    region_name="us-east-1",
    **keys,
    config=Config(
        s3={"addressing_style": "path"}, request_checksum_calculation="when_required"
    ),
)
key = rid + "/data/contents/direct.txt"
denied(
    lambda: client.put_object(
        Bucket="repo-data",
        Key=key,
        Body=b"example",
        IfNoneMatch="*",
        Metadata={"hs-file-id": "0" * 32},
    )
)
client.put_object(Bucket="repo-data", Key=key, Body=b"example", IfNoneMatch="*")
assert (
    len(client.get_object(Bucket="repo-data", Key=key)["Metadata"]["hs-file-id"]) == 32
)
assert client.get_object(Bucket="repo-data", Key=key)["Body"].read() == b"example"
until(lambda: call("/api/resources/" + rid + "/metadata")[0]["hasPart"])
try:
    client.delete_object(Bucket="repo-data", Key=key, IfMatch='"' + "0" * 32 + '"')
except ClientError as exc:
    assert exc.response["ResponseMetadata"]["HTTPStatusCode"] == 412
else:
    raise AssertionError("Stale S3 delete was accepted")
assert client.get_object(Bucket="repo-data", Key=key)["Body"].read() == b"example"
print("PASS scoped stale DELETE rejected and bytes preserved")
call(
    "/api/resources/" + other + "/access/",
    "PUT",
    {"user_id": "bob", "privilege": 3},
    status=202,
)
denied(
    lambda: client.get_object(
        Bucket="repo-metadata", Key=other + "/.hsmetadata/user_metadata.json"
    )
)
denied(
    lambda: client.put_object(
        Bucket="repo-metadata",
        Key=rid + "/.hsjsonld/dataset_metadata.json",
        Body=b"{}",
        IfNoneMatch="*",
    )
)
denied(
    lambda: client.put_object(
        Bucket="repo-metadata",
        Key=rid + "/.hsmetadata/user_metadata.json",
        Body=b'{"bad":1}',
        IfNoneMatch="*",
    )
)


def listing(resource):
    return client.list_objects_v2(
        Bucket="repo-data", Prefix=resource + "/data/contents/"
    )


assert [x["Key"] for x in listing(rid)["Contents"]] == [key]
denied(lambda: listing(other))
denied(lambda: client.list_objects_v2(Bucket="repo-data"))
summary = call("/api/resources/" + rid + "/summary")[0]
for node in summary["subjectOf"][:2]:
    pack = f"{rid}/.hsjsonld/split/{node['hs:kind']}/{node['hs:indexDigest']}.json"
    denied(lambda: client.get_object(Bucket="repo-metadata", Key=pack))
call(access + "?user_id=bob", "DELETE", status=202)
denied(lambda: listing(rid))
denied(lambda: client.get_object(Bucket="repo-data", Key=key))
print(
    "PASS direct signed PUT, extraction, resource scope, reserved keys, validation and live revocation"
)

call(access, "PUT", {"group_id": "researchers", "privilege": 2}, status=202)
assert client.get_object(Bucket="repo-data", Key=key)["Body"].read() == b"example"
call(access + "?group_id=researchers", "DELETE", status=202)
denied(lambda: client.get_object(Bucket="repo-data", Key=key))
call(access, "PUT", {"group_id": "researchers", "privilege": 2}, status=202)
call("/api/resources/" + rid + "/publish", "POST", status=202)
denied(
    lambda: client.put_object(
        Bucket="repo-data", Key=key + "2", Body=b"late", IfNoneMatch="*"
    )
)
print(
    "PASS previously issued S3 key follows group grant, revocation and publication freeze"
)
