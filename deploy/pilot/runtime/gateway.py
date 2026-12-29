"""Deployment-specific policy around the existing proxy's ASGI application."""

import hashlib
import re
from fastapi import Response
import json
from jsonschema import Draft7Validator
from schema import schema
from settings import configure, META

configure(remote=True)
from api.main import app  # noqa: E402 - proxy consumes S3_ZONE_CONFIG on import

validator = Draft7Validator(schema)


def error(status, code):
    return Response(f"<Error><Code>{code}</Code></Error>", status, media_type="application/xml")


@app.middleware("http")
async def restrict(request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    headers = request.headers
    path = request.url.path
    bucket = path.split("/")[1]
    authored = bucket == META and re.fullmatch(
        r"/pilot-metadata/[a-f0-9]{32}/\.hsmetadata/user_metadata\.json", path
    )
    data = re.fullmatch(r"/[a-z0-9.-]+/[a-f0-9]{32}/data/contents/(?:[\w-][\w. -]*/)*[\w-][\w. -]*", path)
    if not (authored or data) or request.method not in {"GET", "HEAD", "PUT"} or request.query_params:
        return error(403, "AccessDenied")
    if not headers.get("authorization") or any(k.startswith("x-amz-copy") for k in headers):
        return error(403, "AccessDenied")
    if request.method == "PUT":
        size = headers.get("content-length", "")
        if not size.isdigit() or not 0 < int(size) <= (65536 if authored else 10485760):
            return error(413, "EntityTooLarge")
        if headers.get("transfer-encoding") or headers.get("content-encoding"):
            return error(400, "InvalidRequest")
        body = await request.body()
        if hashlib.sha256(body).hexdigest() != headers.get("x-amz-content-sha256"):
            return error(400, "BadDigest")
        conditions = headers.getlist("if-match") + headers.getlist("if-none-match")
        if len(conditions) != 1 or not (
            headers.get("if-none-match") == "*"
            or (authored and re.fullmatch('"[0-9a-f]{32}"', headers.get("if-match", "")))
        ):
            return error(412, "PreconditionFailed")
        if authored:
            try:
                value = json.loads(body.decode("utf8"))
                json.dumps(value, allow_nan=False)
                if not validator.is_valid(value):
                    return error(400, "InvalidArgument")
            except (ValueError, RecursionError):
                return error(400, "InvalidArgument")
    return await call_next(request)
