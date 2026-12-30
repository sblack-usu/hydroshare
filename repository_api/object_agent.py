"""Local Unix-socket storage adapter. Only the isolated agent holds Google credentials."""

import base64
import json
import os
import re
from io import BytesIO
from types import SimpleNamespace

import httpx
from botocore.exceptions import ClientError
from fastapi import FastAPI, Response
from google.api_core.exceptions import NotFound, PreconditionFailed

from repository_api.gcs import Store, PENDING, reject
from repository_api.models.files import is_sidecar, valid_path
from repository_api.settings import AUTHORED, DATA, META, RID


def permitted(role, op, bucket, key, args):
    if op == "scan":
        return (
            role == "worker"
            and bucket == PENDING
            and (key == "" or re.fullmatch(RID + "/", key))
        )
    rid, _, name = key.partition("/")
    if not re.fullmatch(RID, rid):
        return False
    if bucket == PENDING:
        if not re.fullmatch("[a-f0-9]{64}", name):
            return False
        if role == "worker":
            return op in ("get", "ack")
        return role in ("proxy", "publish") and op == "put"
    if role == "publish":
        return False
    if bucket == DATA:
        if not name.startswith("data/contents/"):
            return False
        if op == "list":
            return role == "proxy" and args["query"]["prefix"] == key
        if not valid_path(name[14:]):
            return False
        return op in ("head", "get") or (
            role == "proxy"
            and (
                (op == "put" and args.get("IfNoneMatch") == "*")
                or (op == "delete" and bool(args.get("IfMatch")))
            )
        )
    if bucket != META:
        return False
    if op in ("head", "get"):
        return True
    if name == AUTHORED or is_sidecar(name):
        return (
            role == "proxy"
            and op == "put"
            and (args.get("IfMatch") or args.get("IfNoneMatch") == "*")
        )
    if role != "worker":
        return False
    if op == "pages":
        return name == "extracted/"
    if op == "delete":
        return name.startswith(("extracted/", ".hsmetadata/deleted/"))
    if op == "put":
        if name.startswith((".hsmetadata/generations/", ".hsjsonld/split/")):
            return args.get("IfNoneMatch") == "*"
        return name.startswith(("extracted/", ".hsmetadata/", ".hsjsonld/"))
    return False


def serve():
    role = os.environ["AGENT_ROLE"]
    assert role in ("publish", "worker", "proxy")
    backend = Store()
    api = FastAPI(openapi_url=None)

    @api.post("/")
    def request(payload: dict):
        op, bucket, key, args = (payload[k] for k in ("op", "bucket", "key", "args"))
        if not permitted(role, op, bucket, key, args):
            return Response(status_code=403)
        try:
            if op == "scan":
                return [
                    [b.name, b.generation]
                    for b in backend.buckets[PENDING].list_blobs(prefix=key)
                ]
            if op == "ack":
                backend.buckets[PENDING].blob(key).delete(
                    if_generation_match=int(args["generation"])
                )
                return {}
            if op == "pages":
                return list(backend.pages(bucket, key))
            if op == "list":
                return backend.listing(bucket, args["query"])
            if op == "get":
                item = backend.get_object(Bucket=bucket, Key=key)
                return Response(
                    item.pop("Body").read(), headers={"x-object": json.dumps(item)}
                )
            if op == "put":
                args["Body"] = base64.b64decode(args.pop("payload"), validate=True)
            method = {
                "put": backend.put_object,
                "delete": backend.delete_object,
                "head": backend.head_object,
            }[op]
            return method(Bucket=bucket, Key=key, **args) or {}
        except ClientError as exc:
            return Response(
                status_code=exc.response["ResponseMetadata"]["HTTPStatusCode"]
            )
        except (PreconditionFailed, NotFound):
            return Response(status_code=412)

    return api


class LocalStore:
    def __init__(self, path):
        self.client = httpx.Client(
            transport=httpx.HTTPTransport(uds=path), base_url="http://agent", timeout=90
        )

    def call(self, op, bucket, key, **args):
        res = self.client.post("/", json=dict(op=op, bucket=bucket, key=key, args=args))
        if res.status_code in (403, 404, 412):
            reject(res.status_code)
        return res.raise_for_status()

    def head_object(self, Bucket, Key):
        return self.call("head", Bucket, Key).json()

    def get_object(self, Bucket, Key):
        res = self.call("get", Bucket, Key)
        return dict(json.loads(res.headers["x-object"]), Body=BytesIO(res.content))

    def put_object(self, Bucket, Key, Body, **args):
        return self.call(
            "put", Bucket, Key, payload=base64.b64encode(Body).decode(), **args
        ).json()

    def delete_object(self, Bucket, Key, **args):
        self.call("delete", Bucket, Key, **args)

    def listing(self, bucket, q):
        return Response(
            self.call("list", bucket, q["prefix"], query=dict(q)).content,
            media_type="application/xml",
        )

    def get_paginator(self, operation):
        assert operation == "list_objects_v2"
        return SimpleNamespace(
            paginate=lambda Bucket, Prefix: self.call("pages", Bucket, Prefix).json()
        )

    def markers(self, prefix):
        return [
            SimpleNamespace(name=k, generation=g)
            for k, g in self.call("scan", PENDING, prefix).json()
        ]

    def ack(self, marker):
        self.call("ack", PENDING, marker.name, generation=marker.generation)
