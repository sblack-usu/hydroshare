"""Native GCS adapter for the repository's small, conditional object operations."""

import hashlib
import os
from functools import lru_cache
from io import BytesIO
from types import SimpleNamespace
from urllib.parse import quote
from xml.etree import ElementTree as xml

from botocore.exceptions import ClientError
from django.db import transaction
from fastapi import Response
from google.api_core.exceptions import NotFound, PreconditionFailed
from google.cloud import storage

from repository_api.db import lookup, frozen, PC, privilege, local_user
from repository_api.settings import META, DATA

PENDING = "pending"


def etag(blob):
    # Only the frozen-source importer can supply this value. New writes
    # replace metadata and use generation validators, including after deletion.
    if legacy := (blob.metadata or {}).get("hs-import-validator"):
        return '"' + legacy + '"'
    # Opaque 32-hex validator, including the generation to prevent delete/recreate ABA.
    return (
        '"'
        + hashlib.sha256(f"{blob.name}:{blob.generation}".encode()).hexdigest()[:32]
        + '"'
    )


def reject(code):
    name = {
        403: "AccessDenied",
        404: "NoSuchKey",
        412: "PreconditionFailed",
        416: "InvalidRange",
    }[code]
    raise ClientError(
        {"Error": {"Code": name}, "ResponseMetadata": {"HTTPStatusCode": code}},
        "Object",
    )


class Store:
    def __init__(self):
        client = storage.Client()
        self.buckets = {
            k: client.bucket(os.environ["HS_GCS_" + suffix])
            for k, suffix in [(DATA, "DATA"), (META, "METADATA"), (PENDING, "PENDING")]
        }

    def markers(self, prefix):
        return self.buckets[PENDING].list_blobs(prefix=prefix)

    def ack(self, marker):
        marker.delete(if_generation_match=marker.generation)

    def head_object(self, Bucket, Key):
        b = self.buckets[Bucket].get_blob(Key)
        if b is None:
            reject(404)
        return dict(
            ETag=etag(b),
            Metadata=b.metadata or {},
            ContentLength=b.size,
            generation=b.generation,
        )

    def get_object(self, Bucket, Key):
        head = self.head_object(Bucket, Key)
        try:
            data = (
                self.buckets[Bucket]
                .blob(Key)
                .download_as_bytes(if_generation_match=head["generation"])
            )
        except NotFound:
            reject(404)
        except PreconditionFailed:
            reject(412)
        return dict(head, Body=BytesIO(data))

    def condition(self, bucket, key, match):
        if match is None:
            return None
        b = self.buckets[bucket].get_blob(key)
        if b is None or etag(b) != match:
            reject(412)
        return b.generation

    def put_object(
        self,
        Bucket,
        Key,
        Body,
        ContentType="application/json",
        IfMatch=None,
        IfNoneMatch=None,
        Metadata=None,
    ):
        b = self.buckets[Bucket].blob(Key)
        b.metadata = Metadata
        version = 0 if IfNoneMatch == "*" else self.condition(Bucket, Key, IfMatch)
        try:
            b.upload_from_string(
                Body, content_type=ContentType, if_generation_match=version
            )
        except PreconditionFailed:
            reject(412)
        return {"ETag": etag(b)}

    def delete_object(self, Bucket, Key, IfMatch=None):
        try:
            self.buckets[Bucket].blob(Key).delete(
                if_generation_match=self.condition(Bucket, Key, IfMatch)
            )
        except NotFound:
            if IfMatch:
                reject(412)
        except PreconditionFailed:
            reject(412)

    def get_paginator(self, operation):
        if operation != "list_objects_v2":
            raise ValueError(operation)
        return SimpleNamespace(paginate=self.pages)

    def pages(self, Bucket, Prefix):
        for page in self.buckets[Bucket].list_blobs(prefix=Prefix).pages:
            yield {
                "Contents": [{"Key": item.name, "ETag": etag(item)} for item in page]
            }

    def listing(self, bucket, q):
        prefix = q["prefix"]
        limit = min(1000, max(1, int(q.get("max-keys", "1000"))))
        if "start-after" in q:
            reject(403)
        iterator = self.buckets[bucket].list_blobs(
            prefix=prefix,
            delimiter=q.get("delimiter"),
            page_size=limit,
            page_token=q.get("continuation-token"),
        )
        page = next(iterator.pages, [])
        root = xml.Element(
            "ListBucketResult", xmlns="http://s3.amazonaws.com/doc/2006-03-01/"
        )

        def field(parent, tag, value):
            xml.SubElement(parent, tag).text = str(value)

        encoding = q.get("encoding-type") == "url"
        if encoding:
            field(root, "EncodingType", "url")

        def encode(value):
            return quote(value, safe="/") if encoding else value

        field(root, "Name", bucket)
        field(root, "Prefix", encode(prefix))
        field(root, "MaxKeys", limit)
        field(root, "IsTruncated", "true" if iterator.next_page_token else "false")
        if iterator.next_page_token:
            field(root, "NextContinuationToken", iterator.next_page_token)
        count = 0
        for blob in page:
            if not blob.name.startswith(prefix):
                reject(403)
            node = xml.SubElement(root, "Contents")
            field(node, "Key", encode(blob.name))
            field(node, "Size", blob.size)
            field(node, "ETag", etag(blob))
            field(node, "LastModified", blob.updated.isoformat())
            count += 1
        for folder in iterator.prefixes:
            if not folder.startswith(prefix):
                reject(403)
            field(xml.SubElement(root, "CommonPrefixes"), "Prefix", encode(folder))
            count += 1
        field(root, "KeyCount", count)
        return Response(xml.tostring(root), media_type="application/xml")


@lru_cache
def store():
    if path := os.getenv("HS_GCS_SOCKET"):
        from repository_api.object_agent import LocalStore

        return LocalStore(path)
    return Store()


def record(rid, bucket, key):
    # One outstanding work item per path. A later operation replaces the marker.
    marker = hashlib.sha256((bucket + "/" + key).encode()).hexdigest()
    store().put_object(
        Bucket=PENDING, Key=f"{rid}/{marker}", Body=f"{bucket}/{key}".encode()
    )


@transaction.atomic
def mutate(bucket, key, method, headers, body, identity, username, uid):
    rid = key.split("/")[0]
    obj = lookup(rid, lock=True)
    actor = local_user(username)
    if (
        not obj
        or not actor
        or actor.pk != uid
        or frozen(obj)
        or privilege(actor, obj) > PC.CHANGE
    ):
        reject(403)
    # Reject known conflicts without queuing a redundant extraction. The GCS
    # generation precondition below also covers a concurrent backend change.
    try:
        current = store().head_object(Bucket=bucket, Key=key)["ETag"]
    except ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        current = None
    if (headers.get("if-none-match") == "*" and current is not None) or headers.get(
        "if-match"
    ) != current:
        reject(412)
    # The worker takes the same database lock, so an early scan cannot lose a write.
    record(rid, bucket, key)
    if method == "DELETE":
        store().delete_object(Bucket=bucket, Key=key, IfMatch=headers["if-match"])
        return Response(status_code=204)
    metadata = {"actor": str(uid)}
    if identity:
        metadata["hs-file-id"] = identity
    result = store().put_object(
        Bucket=bucket,
        Key=key,
        Body=body,
        Metadata=metadata,
        ContentType=(
            "application/octet-stream" if bucket == DATA else "application/json"
        ),
        IfMatch=headers.get("if-match"),
        IfNoneMatch=headers.get("if-none-match"),
    )
    result_headers = {"ETag": result["ETag"]}
    if identity:
        result_headers["x-amz-meta-hs-file-id"] = identity
    return Response(headers=result_headers)


def handle(method, bucket, key, headers, query, body, identity, username, uid):
    """Called only after gateway validation, signature verification and live ACL evaluation."""
    from django.db import close_old_connections

    try:
        if query:
            return store().listing(bucket, query)
        if method in ("PUT", "DELETE"):
            return mutate(bucket, key, method, headers, body, identity, username, uid)
        obj = (store().get_object if method == "GET" else store().head_object)(
            Bucket=bucket, Key=key
        )
        out = {
            "ETag": obj["ETag"],
            "Content-Length": str(obj["ContentLength"]),
            "Accept-Ranges": "bytes",
        }
        if fid := obj["Metadata"].get("hs-file-id"):
            out["x-amz-meta-hs-file-id"] = fid
        if method == "HEAD":
            return Response(headers=out)
        data = obj["Body"].read()
        if "range" in headers:
            import re

            m = re.fullmatch(r"bytes=(\d*)-(\d*)", headers["range"])
            if not m or not any(m.groups()):
                reject(416)
            start = int(m[1]) if m[1] else max(0, len(data) - int(m[2]))
            end = min(int(m[2]), len(data) - 1) if m[1] and m[2] else len(data) - 1
            if end < start:
                reject(416)
            out.update(
                {
                    "Content-Range": f"bytes {start}-{end}/{len(data)}",
                    "Content-Length": str(end - start + 1),
                }
            )
            return Response(data[start : end + 1], 206, headers=out)
        return Response(data, headers=out)
    except ClientError as e:
        return Response(
            f"<Error><Code>{e.response['Error']['Code']}</Code></Error>",
            e.response["ResponseMetadata"]["HTTPStatusCode"],
            media_type="application/xml",
        )
    finally:
        close_old_connections()
