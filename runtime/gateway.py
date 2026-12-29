"""Deployment-specific policy around the existing proxy's ASGI application."""

from file_schema import is_sidecar, is_detail, RasterEdits
import hashlib
import re
from fastapi import Response
import json
import fastjsonschema
from settings import schema, AUTHORED, CANONICAL
from settings import configure, META, DATA, RID
import logging

configure()
from api.main import app  # noqa: E402 - proxy consumes S3_ZONE_CONFIG on import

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
    authored = bucket == META and re.fullmatch(
        rf"/{META}/{RID}/{re.escape(AUTHORED)}", path
    )
    key = path.split("/", 3)[-1]
    metadata = bool(re.fullmatch(rf"/{META}/{RID}/.+", path))
    file_edit = metadata and is_sidecar(key)
    authored = authored or file_edit
    data = re.fullmatch(rf"/{DATA}/{RID}/data/contents/[\w-][\w. -]*", path)
    canonical = request.method == "GET" and re.fullmatch(
        rf"/{META}/{RID}/{re.escape(CANONICAL)}", path
    )
    canonical = canonical or (metadata and request.method == "GET" and is_detail(key))
    if (
        not (authored or data or canonical)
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
            or (
                authored and re.fullmatch('"[0-9a-f]{32}"', headers.get("if-match", ""))
            )
        ):
            return error(412, "PreconditionFailed")
        if authored:
            try:
                value = json.loads(body.decode("utf8"))
                json.dumps(value, allow_nan=False)
                if file_edit:
                    RasterEdits.model_validate(value)
                else:
                    validate(value)
            except (ValueError, RecursionError, fastjsonschema.JsonSchemaException):
                return error(400, "InvalidArgument")
    return await call_next(request)
