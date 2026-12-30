"""One-time, frozen-source copy. Never overwrite, delete or emit object identifiers."""

import hashlib
import os
import re

import boto3
from google.cloud import storage

ROOT = "cuahsi-workflows-hs-check-scientific"
test = os.getenv("STORAGE_EMULATOR_HOST")
if test:
    assert test == "http://emu:4443" and os.environ["SOURCE"] == "http://legacy:5000"
    ROOT = "local"
else:
    import ipaddress
    from urllib.parse import urlsplit

    src = urlsplit(os.environ["SOURCE"])
    assert (
        src.scheme == "http"
        and src.port == 9000
        and ipaddress.ip_address(src.hostname).is_private
    )
old = boto3.client(
    "s3",
    endpoint_url=os.environ["SOURCE"],
    aws_access_key_id="repoadmin",
    aws_secret_access_key=os.environ["STORE_KEY"],
    region_name="us-east-1",
)
client = storage.Client(project="local-test" if test else "cuahsi-workflows")

for logical, suffix in (("repo-data", "data"), ("repo-metadata", "metadata")):
    target = client.bucket(ROOT + "-" + suffix)
    assert not old.get_bucket_versioning(Bucket=logical).get(
        "Status"
    ), "Version inventory needed"
    keys = set()
    size = 0
    for page in old.get_paginator("list_objects_v2").paginate(Bucket=logical):
        for item in page.get("Contents", []):
            key = item["Key"]
            assert re.match(r"^[0-9a-f]{32}/", key)
            source = old.get_object(Bucket=logical, Key=key, IfMatch=item["ETag"])
            data = source["Body"].read()
            assert len(data) == item["Size"]
            info = dict(source["Metadata"])
            assert "hs-import-validator" not in info
            assert re.fullmatch('"[a-f0-9]{32}"', item["ETag"])
            info["hs-import-validator"] = item["ETag"].strip('"')
            blob = target.get_blob(key)
            if blob is None:
                blob = target.blob(key)
                blob.metadata = info
                blob.upload_from_string(
                    data,
                    content_type=source.get("ContentType", "application/octet-stream"),
                    if_generation_match=0,
                )
                blob.reload()
            assert blob.metadata == info
            dest = blob.download_as_bytes(if_generation_match=blob.generation)
            assert hashlib.sha256(data).digest() == hashlib.sha256(dest).digest()
            keys.add(key)
            size += len(data)
    assert keys and keys == {b.name for b in target.list_blobs()}
    print(
        "PASS transferred and verified",
        suffix,
        len(keys),
        "objects",
        size,
        "bytes",
        flush=True,
    )
