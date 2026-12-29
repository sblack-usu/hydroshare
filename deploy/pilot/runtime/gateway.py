"""Deployment-specific policy around the existing proxy's ASGI application."""

import hashlib
import re
from fastapi import Response
import json
import fastjsonschema
from schema import schema
from settings import configure, META, beta, zones, zone_for, safe_file, RID
from urllib.parse import urlsplit
import logging
import httpx

configure()
from api.main import app  # noqa: E402 - proxy consumes S3_ZONE_CONFIG on import

from api.lib.s3_transport import forward_request  # noqa: E402
from api.routes.external import s3_proxy  # noqa: E402

logging.getLogger("httpx").setLevel(logging.WARNING)
validate = fastjsonschema.compile(schema, use_default=False)


def error(status, code):
    return Response(
        f"<Error><Code>{code}</Code></Error>", status, media_type="application/xml"
    )


@app.middleware("http")
async def restrict(request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    headers = request.headers
    path = request.url.path
    bucket = path.split("/")[1]
    if beta and bucket == zones["beta"]["bucket_name"]:
        return await beta_read(request, bucket)
    authored = bucket == META and re.fullmatch(
        rf"/pilot-metadata/{RID}/\.hsmetadata/user_metadata\.json", path
    )
    imported = (
        beta
        and bucket == META
        and re.fullmatch(
            r"/pilot-metadata/[a-f0-9]{32}/\.hsmetadata/import\.json", path
        )
    )
    data = re.fullmatch(
        rf"/[a-z0-9.-]+/{RID}/data/contents/(?:[\w-][\w. -]*/)*[\w-][\w. -]*", path
    )
    if (
        not (authored or imported or data)
        or request.method not in {"GET", "HEAD", "PUT"}
        or request.query_params
    ):
        return error(403, "AccessDenied")
    if not headers.get("authorization") or any(
        k.startswith("x-amz-copy") for k in headers
    ):
        return error(403, "AccessDenied")
    if request.method == "PUT":
        size = headers.get("content-length", "")
        if not size.isdigit() or not 0 < int(size) <= (
            65536 if authored else 1048576 if imported else 10485760
        ):
            return error(413, "EntityTooLarge")
        if headers.get("transfer-encoding") or headers.get("content-encoding"):
            return error(400, "InvalidRequest")
        body = await request.body()
        if hashlib.sha256(body).hexdigest() != headers.get("x-amz-content-sha256"):
            return error(400, "BadDigest")
        conditions = headers.getlist("if-match") + headers.getlist("if-none-match")
        if len(conditions) != 1 or not (
            headers.get("if-none-match") == "*"
            or (
                authored and re.fullmatch('"[0-9a-f]{32}"', headers.get("if-match", ""))
            )
        ):
            return error(412, "PreconditionFailed")
        if authored or imported:
            try:
                value = json.loads(body.decode("utf8"))
                json.dumps(value, allow_nan=False)
                if imported:
                    if not isinstance(value, dict) or not isinstance(
                        value.get("inventory"), list
                    ):
                        raise ValueError
                    validate(value.get("metadata"))
                else:
                    validate(value)
            except (ValueError, RecursionError, fastjsonschema.JsonSchemaException):
                return error(400, "InvalidArgument")
    return await call_next(request)


async def beta_read(request, bucket):
    """Preserve the short-lived beta signature. Beta verifies it against its own ACLs."""
    path = request.url.path
    headers = request.headers
    params = request.query_params
    if request.method != "GET" or not headers.get("authorization", "").startswith(
        "AWS4-HMAC-SHA256 Credential=sblack:"
    ):
        return error(403, "AccessDenied")
    if path.rstrip("/") == "/" + bucket:
        prefix = params.get("prefix", "")
        if (
            not re.fullmatch("[a-f0-9]{32}/data/contents/", prefix)
            or params.get("list-type") != "2"
            or set(params)
            - {"prefix", "list-type", "encoding-type", "continuation-token", "max-keys"}
            or len(params.multi_items()) != len(params)
        ):
            return error(403, "AccessDenied")
        rid = prefix[:32]
    else:
        key = path[len(bucket) + 2 :]
        rid = key[:32]
        if (
            params
            or not key.startswith(rid + "/data/contents/")
            or not safe_file(key[47:])
        ):
            return error(403, "AccessDenied")
    if zone_for(rid) != "overlay":
        return error(403, "AccessDenied")
    endpoint = zones["beta"]["aws_s3_endpoint_url"]
    target = endpoint + request.scope["raw_path"].decode("ascii")
    if params:
        target += "?" + request.scope["query_string"].decode("ascii")
    forwarded = {
        k: v
        for k, v in headers.items()
        if k
        in (
            "authorization",
            "x-amz-date",
            "x-amz-content-sha256",
            "x-amz-checksum-mode",
        )
    }
    forwarded["host"] = urlsplit(endpoint).netloc
    forwarded["accept-encoding"] = "identity"
    try:
        return await forward_request(s3_proxy._client, "GET", target, forwarded, b"")
    except httpx.HTTPError:
        return error(503, "ServiceUnavailable")
