"""Sign scoped browser operations with the existing S3 client. No direct MinIO access."""

import re
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, BotoCoreError
from fastapi import APIRouter, Depends, Request, HTTPException, Response
from settings import zone_for, secret, META, zones, safe_file
from schema import schema
import beta_files


def storage(user):
    return boto3.client(
        "s3",
        endpoint_url="http://s3-proxy:9000",
        region_name="us-east-1",
        aws_access_key_id=user,
        aws_secret_access_key=secret(user),
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            retries={"total_max_attempts": 1},
            connect_timeout=4,
            read_timeout=20,
        ),
    )


def allowed(name):
    return re.fullmatch(r"(?:[\w-][\w. -]*/)*[\w-][\w. -]*", name)


def routes(owner, db):
    api = APIRouter()

    def client(rid: str, user=Depends(owner)):
        if zone_for(rid) != user:
            raise HTTPException(404)
        return storage(user)

    @api.get("/api/resources/{rid}/files")
    def files(rid: str, request: Request, user=Depends(owner), s3=Depends(client)):
        if user == "overlay":
            try:
                names = beta_files.inventory(request, rid)
            except Exception:
                raise HTTPException(503, "Beta inventory unavailable") from None
        else:
            row = db.discovery.find_one({"_id": rid, "zone": user})
            names = [part["name"] for part in row["document"][0]["hasPart"]] if row else []
        return {"names": [n for n in names if safe_file(n)], "readOnly": user == "overlay"}

    @api.api_route("/s3/{rid}/{key:path}", methods=["GET", "PUT"])
    async def object_io(rid: str, key: str, request: Request, user=Depends(owner), s3=Depends(client)):
        from starlette.concurrency import run_in_threadpool

        authored = key == ".hsmetadata/user_metadata.json"
        remote = user == "overlay"
        if not authored and (
            not key.startswith("data/contents/") or not (safe_file(key[14:]) if remote else allowed(key[14:]))
        ):
            raise HTTPException(403)
        if remote and not authored:
            if request.method != "GET":
                raise HTTPException(403)
            try:
                data = await run_in_threadpool(beta_files.read, request, rid, key)
            except Exception:
                raise HTTPException(503, "Delegated beta download unavailable") from None
            if len(data) > 10485760:
                raise HTTPException(413)
            return Response(
                data,
                media_type="application/octet-stream",
                headers={"Content-Disposition": "attachment", "X-Content-Type-Options": "nosniff"},
            )
        target = dict(
            Bucket=META if authored else zones["beta" if remote else user]["bucket_name"], Key=rid + "/" + key
        )
        try:
            if request.method == "PUT":
                if remote and not authored:
                    raise HTTPException(403)
                if request.headers.get("x-pilot-write") != "1" or request.headers.get("origin") != str(
                    request.base_url
                ).rstrip("/"):
                    raise HTTPException(403)
                length = request.headers.get("content-length", "")
                if not length.isdigit() or not 0 < int(length) <= (65536 if authored else 10485760):
                    raise HTTPException(413)
                for header, param in [("if-match", "IfMatch"), ("if-none-match", "IfNoneMatch")]:
                    if header in request.headers:
                        target[param] = request.headers[header]
                result = await run_in_threadpool(s3.put_object, **target, Body=await request.body())
                return Response(status_code=202, headers={"ETag": result["ETag"]})
            result = await run_in_threadpool(s3.get_object, **target)
            with result["Body"] as stream:
                if result.get("ContentLength", 0) > 10485760:
                    raise HTTPException(413)
                body = await run_in_threadpool(stream.read, 10485761)
                if len(body) > 10485760:
                    raise HTTPException(413)
            return Response(
                body,
                media_type="application/json" if authored else "application/octet-stream",
                headers={
                    "ETag": result["ETag"],
                    "X-Content-Type-Options": "nosniff",
                    "Content-Disposition": "inline" if authored else "attachment",
                },
            )
        except ClientError as exc:
            raise HTTPException(exc.response["ResponseMetadata"]["HTTPStatusCode"]) from None
        except BotoCoreError:
            raise HTTPException(503) from None

    @api.get("/api/schema")
    def edit_schema(user=Depends(owner)):
        return schema

    return api
