import re
from typing import Literal
import time
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from fastapi import FastAPI, Depends, Header, HTTPException, Response, Body, Request
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from pymongo import MongoClient
from db import Resource, Grant, PC, User, privilege, signing_key
from django.db import transaction
from settings import (
    DATA,
    META,
    PROFILE,
    RID,
    schema,
    Metadata,
    ENABLED,
    AUTHORED,
    CANONICAL,
)
from api.celery_app import celery_app

app = FastAPI(title="Standalone repository")
catalog = MongoClient(
    "mongodb://atlas:27017/?directConnection=true"
).repository.discovery
ROOT = "/hsapi/resource/{pk}/"
ACCESS = ROOT + "access/"


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method in ("POST", "PUT", "DELETE"):
        if request.headers.get("origin", str(request.base_url).rstrip("/")) != str(
            request.base_url
        ).rstrip("/"):
            return Response(status_code=403)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def current(credentials=Depends(HTTPBasic(auto_error=False))):
    if not credentials:
        return User.objects.get(username="visitor")
    user = User.objects.filter(username=credentials.username, is_active=True).first()
    if not user or not user.check_password(credentials.password):
        raise HTTPException(
            401, "Invalid local credentials", headers={"WWW-Authenticate": "Basic"}
        )
    return user


def member(user=Depends(current)):
    if user.username == "visitor":
        raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})
    return user


def resource_for(pk, user, needed=PC.VIEW):
    resource = Resource.objects.filter(pk=pk).first()
    if not resource or privilege(user, resource) > needed:
        raise HTTPException(403, "Insufficient access")
    return resource


def credentials(user, pk):
    key = f"{user.username}:{pk}:{int(time.time()) + 900}"
    return {"aws_access_key_id": key, "aws_secret_access_key": signing_key(key)}


@app.post("/api/resources/{pk}/credentials")
def scoped_credentials(pk: str, user=Depends(member)):
    """15-minute SigV4 key for this resource. Proxy checks current privileges on every request."""
    resource_for(pk, user)
    return credentials(user, pk)


def storage(user, pk, key, body=None, match=None):
    """All storage policy is enforced downstream by the signed proxy."""
    if not re.fullmatch(RID, pk):
        raise HTTPException(404)
    client = boto3.client(
        "s3",
        endpoint_url="http://proxy:9000",
        **credentials(user, pk),
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            retries={"total_max_attempts": 1},
        ),
    )
    target = dict(
        Bucket=META if key in (AUTHORED, CANONICAL) else DATA, Key=pk + "/" + key
    )
    try:
        if body is None:
            result = client.get_object(**target)
            return Response(
                result["Body"].read(),
                headers={"ETag": result["ETag"]},
                media_type={
                    AUTHORED: "application/json",
                    CANONICAL: "application/ld+json",
                }.get(key, "application/octet-stream"),
            )
        condition = {"IfMatch": match} if match else {"IfNoneMatch": "*"}
        result = client.put_object(**target, Body=body, **condition)
        return Response(status_code=202, headers={"ETag": result["ETag"]})
    except ClientError as exc:
        raise HTTPException(
            exc.response["ResponseMetadata"]["HTTPStatusCode"],
            exc.response["Error"]["Code"],
        ) from None


@app.get("/api/config")
def config():
    return {"profile": PROFILE, "types": list(ENABLED), "schema": schema}


@app.get("/signin")
def me(user=Depends(member)):
    return {"username": user.username, "id": user.pk}


@app.post("/api/resources", status_code=202)
def create(metadata: Metadata, user=Depends(member)):
    """Allocate a private UUID and submit the first authored object. Indexing is asynchronous."""
    with transaction.atomic():
        resource = Resource.objects.create(short_id=uuid4().hex)
        Grant.objects.create(
            resource=resource, user=user, grantor=user, privilege=PC.OWNER
        )
    try:
        storage(
            user,
            resource.pk,
            AUTHORED,
            metadata.model_dump_json(exclude_unset=True).encode(),
        )
    except HTTPException as e:
        if e.status_code in (400, 403, 413, 422):
            resource.delete()
        raise
    return {"id": resource.pk}


ETAG = {
    "headers": {
        "ETag": {"description": "Quoted object version", "schema": {"type": "string"}}
    }
}


@app.get(
    "/api/resources/{pk}/metadata",
    responses={
        200: {
            **ETAG,
            "content": {
                "application/ld+json": {
                    "schema": {
                        "type": "object",
                        "required": ["@context", "@type", "name", "hasPart"],
                    }
                }
            },
        },
        404: {"description": "Pending extraction"},
    },
)
def canonical(pk: str, user=Depends(current)):
    """Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes."""
    return storage(user, pk, CANONICAL)


@app.get("/api/resources/{pk}/authored", response_model=Metadata, responses={200: ETAG})
def authored(pk: str, user=Depends(current)):
    """Read editable fields and the quoted ETag required by PUT."""
    return storage(user, pk, AUTHORED)


@app.put(
    "/api/resources/{pk}/authored",
    status_code=202,
    responses={
        202: ETAG,
        412: {"description": "Stale ETag"},
        403: {"description": "Read only"},
    },
)
def edit(
    pk: str,
    metadata: Metadata,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously."""
    return storage(
        user,
        pk,
        AUTHORED,
        metadata.model_dump_json(exclude_unset=True).encode(),
        if_match,
    )


def file_key(name):
    if not re.fullmatch(r"[\w-][\w. -]*", name):
        raise HTTPException(400, "Use a simple filename")
    return "data/contents/" + name


@app.put("/api/resources/{pk}/files/{name}", status_code=202)
def upload(
    pk: str,
    name: str,
    data: bytes = Body(media_type="application/octet-stream"),
    user=Depends(member),
):
    """Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event."""
    return storage(user, pk, file_key(name), data)


@app.get("/api/resources/{pk}/files/{name}")
def download(pk: str, name: str, user=Depends(current)):
    result = storage(user, pk, file_key(name))
    result.headers["Content-Disposition"] = "attachment"
    return result


class Entry(BaseModel):
    id: int
    user: int
    grantor: int
    resource: str
    privilege: Literal["Owner", "Change", "View"]


class ACL(BaseModel):
    users: list[Entry]
    groups: list


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: int | str
    privilege: int = Field(
        ge=1, le=4, description="1 owner, 2 change, 3 view, 4 revoke"
    )


ACL_ERRORS = {
    400: {"description": "Unknown user, self change or unsupported group"},
    401: {"description": "Sign in with a local account"},
    403: {"description": "Insufficient resource privilege"},
}


class Success(BaseModel):
    success: str


class EffectivePermission(BaseModel):
    permission: Literal["none", "view", "edit", "owner"]


@app.get(ACCESS, response_model=ACL, responses=ACL_ERRORS)
def access(pk: str, user=Depends(member)):
    """Owners see all user grants. Other readers see their own. Groups are unsupported."""
    resource = resource_for(pk, user)
    grants = Grant.objects.filter(resource=resource)
    if privilege(user, resource) != PC.OWNER:
        grants = grants.filter(user=user)
    return {
        "groups": [],
        "users": [
            dict(
                id=g.pk,
                user=g.user_id,
                resource=pk,
                grantor=g.grantor_id,
                privilege=PC.NAMES[g.privilege],
            )
            for g in grants
        ],
    }


@transaction.atomic
def change(pk, user, target, level):
    resource = resource_for(pk, user, PC.OWNER)
    if str(target).isdigit() and len(str(target)) > 10:
        raise HTTPException(400, "Invalid user ID")
    recipient = (
        User.objects.exclude(username="visitor")
        .filter(
            **({"pk": int(target)} if str(target).isdigit() else {"username": target})
        )
        .first()
    )
    if not recipient or recipient == user:
        raise HTTPException(400, "Choose another local user")
    grants = Grant.objects.filter(resource=resource, user=recipient)
    if level == PC.NONE:
        grants.delete()
    else:
        Grant.objects.update_or_create(
            resource=resource,
            user=recipient,
            defaults=dict(grantor=user, privilege=level),
        )


@app.put(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def grant(pk: str, body: Change, user=Depends(member)):
    """Owner sets another local user's privilege by ID or username."""
    change(pk, user, body.user_id, body.privilege)
    return {"success": "Resource access privileges added."}


@app.delete(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def revoke(pk: str, user_id: str, request: Request, user=Depends(member)):
    """Owner removes a local user's grant. Published resources remain readable."""
    if "group_id" in request.query_params:
        raise HTTPException(400, "Groups unsupported")
    change(pk, user, user_id, PC.NONE)
    return {"success": "Resource access privileges removed."}


@app.post(
    ROOT + "share/{privilege}/user/{user_id}/", status_code=204, responses=ACL_ERRORS
)
def share(
    pk: str,
    privilege: Literal["owner", "edit", "view", "none"],
    user_id: str,
    user=Depends(member),
):
    """Owner grants access by username or numeric ID. Use none to revoke."""
    change(pk, user, user_id, PC.from_string(privilege))


@app.get("/hsapi2/resource/{pk}/permission/json/", response_model=EffectivePermission)
def permission(pk: str, user=Depends(current)):
    """Effective privilege for this request including public read access."""
    resource = Resource.objects.filter(pk=pk).first()
    level = privilege(user, resource) if resource else PC.NONE
    return {"permission": ["", "owner", "edit", "view", "none"][level]}


def register_mock_doi(pk):
    """Local deterministic registration only. No resolver, provider or network calls."""
    return "mock:10.0000/" + pk


@app.post("/api/resources/{pk}/publish", status_code=202)
def publish(pk: str, user=Depends(member)):
    """Owner freezes content and enables public reads. Only a local mock DOI is issued."""
    resource = resource_for(pk, user, PC.OWNER)
    storage(user, pk, CANONICAL)
    resource.published = True
    resource.doi = register_mock_doi(pk)
    resource.save()
    celery_app.send_task(
        "hs_event_s3.tasks.sync_discovery_collection", args=[pk], queue="s3_events"
    )
    return {"doi": resource.doi}


@app.get("/api/discover")
def discover(q: str = "", geotiff: bool = False, user=Depends(current)):
    """Filter Atlas candidates through current DB grants before exposing any hits."""
    scientific = "GeoTIFF" in ENABLED
    if geotiff and not scientific:
        raise HTTPException(400, "GeoTIFF facet disabled")
    pipeline = (
        [
            {
                "$search": {
                    "index": "fuzzy_search",
                    "text": {"query": q, "path": ["name", "description", "keywords"]},
                }
            }
        ]
        if q
        else []
    )
    if geotiff:
        pipeline.append({"$match": {"raster": True}})
    hits = []
    for row in catalog.aggregate(pipeline):
        resource = Resource.objects.filter(pk=row["_id"]).first()
        if resource and privilege(user, resource) <= PC.VIEW:
            hits.append(
                {
                    "id": resource.pk,
                    "name": row["name"],
                    "published": resource.published,
                    **({"geotiff": row["raster"]} if scientific else {}),
                }
            )
    return hits


app.mount("/", StaticFiles(directory="/vue", html=True))
