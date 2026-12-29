"""Deployment-specific policy around the existing proxy's ASGI application."""

from repository_api.models.files import valid_path, is_sidecar, is_detail, RasterEdits
from repository_api.models.files import split_key, trace_key
import asyncio
from uuid import uuid4
import hashlib
import re
from fastapi import Response
import json
import fastjsonschema
from repository_api.settings import schema, AUTHORED, CANONICAL
from repository_api.settings import configure, META, DATA, RID
import logging

configure()
from api.main import app  # noqa: E402 - proxy consumes S3_ZONE_CONFIG on import

logging.getLogger("httpx").setLevel(logging.WARNING)
# One Uvicorn process in Compose. Serialize file mutations through the backend HEAD/delete pair.
file_writes = asyncio.Lock()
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
    data = bool(re.fullmatch(rf"/{DATA}/{RID}/data/contents/.+", path)) and valid_path(
        key.removeprefix("data/contents/")
    )
    if request.method == "DELETE" and (
        not data
        or len(headers.getlist("if-match")) != 1
        or not re.fullmatch('"[0-9a-f]{32}"', headers.get("if-match", ""))
    ):
        return error(412, "PreconditionFailed")
    canonical = request.method == "GET" and re.fullmatch(
        rf"/{META}/{RID}/{re.escape(CANONICAL)}", path
    )
    canonical = canonical or (
        metadata
        and request.method == "GET"
        and (is_detail(key) or split_key(key) or trace_key(key))
    )
    q = request.query_params
    listing = (
        path in ("/" + DATA, "/" + DATA + "/")
        and request.method == "GET"
        and q.get("list-type") == "2"
        and re.fullmatch(rf"{RID}/data/contents/.*", q.get("prefix", ""))
        and len(q.multi_items()) == len(q)
        and set(q)
        <= {
            "prefix",
            "list-type",
            "delimiter",
            "max-keys",
            "continuation-token",
            "encoding-type",
            "start-after",
        }
    )

    if (
        not (authored or data or canonical or listing)
        or request.method not in {"GET", "HEAD", "PUT", "DELETE"}
        or (request.query_params and not listing)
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
    if data and request.method == "PUT":
        if "x-amz-meta-hs-file-id" in headers:
            return error(400, "InvalidArgument")
        # PUT is create-only. A replayed extraction reads the same identity from S3.
        request.state.new_file_id = uuid4().hex
    if data and request.method in {"PUT", "DELETE"}:
        if request.method == "DELETE":
            signed = re.search(r"SignedHeaders=([^, ]+)", headers["authorization"])
            if not signed or "if-match" not in signed.group(1).split(";"):
                return error(403, "AccessDenied")
        async with file_writes:
            return await call_next(request)
    return await call_next(request)
