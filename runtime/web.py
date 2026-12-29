from file_schema import valid_path, RasterEdits, scope, sidecar, detail_key
import contracts
import fastjsonschema
import json
import doi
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
from django.contrib.auth.models import Group
from hs_access_control.models import GroupResourcePrivilege as GroupGrant
from settings import (
    DATA,
    META,
    PROFILE,
    RID,
    schema,
    ENABLED,
    AUTHORED,
    CANONICAL,
)
from api.celery_app import celery_app

app = FastAPI(title="HydroShare standalone repository", docs_url=None, redoc_url=None)
contracts.install(app)
catalog = MongoClient(
    "mongodb://atlas:27017/?directConnection=true"
).repository.discovery
ROOT = "/api/resources/{pk}/"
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


def storage(user, pk, key, body=None, match=None, delete=False):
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
        Bucket=DATA if key.startswith("data/contents/") else META, Key=pk + "/" + key
    )
    try:
        if delete:
            client.delete_object(**target, IfMatch=match)
            return Response(status_code=202)
        if body is None:
            result = client.get_object(**target)
            return Response(
                result["Body"].read(),
                headers={
                    "ETag": result["ETag"],
                    **(
                        {"X-File-Identity": result["Metadata"]["hs-file-id"]}
                        if "hs-file-id" in result["Metadata"]
                        else {}
                    ),
                },
                media_type={
                    AUTHORED: "application/json",
                    CANONICAL: "application/ld+json",
                }.get(
                    key,
                    "application/json"
                    if key.startswith(".hsmetadata/")
                    else "application/octet-stream",
                ),
            )
        condition = {"IfMatch": match} if match else {"IfNoneMatch": "*"}
        result = client.put_object(**target, Body=body, **condition)
        headers = {"ETag": result["ETag"]}
        if identity := result["ResponseMetadata"]["HTTPHeaders"].get(
            "x-amz-meta-hs-file-id"
        ):
            headers["X-File-Identity"] = identity
        return Response(status_code=202, headers=headers)
    except ClientError as exc:
        raise HTTPException(
            exc.response["ResponseMetadata"]["HTTPStatusCode"],
            exc.response["Error"]["Code"],
        ) from None


@app.get("/api/config")
def config():
    """Enabled content types, publication mode and configured resource and file form schemas."""
    return {
        "doiMode": doi.MODE,
        "profile": PROFILE,
        "types": list(ENABLED),
        "schema": schema,
        "fileSchemas": {"GeoTIFF": RasterEdits.model_json_schema()}
        if "GeoTIFF" in ENABLED
        else {},
    }


@app.get("/api/session")
def session(require: bool = False, user=Depends(current)):
    """Return the local session. Set require=true for a Basic authentication challenge."""
    if user.username == "visitor":
        if require:
            raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})
        return {"signedIn": False}
    return {"signedIn": True, "username": user.username, "id": user.pk}


validate = fastjsonschema.compile(schema, use_default=False)


def encode_metadata(metadata):
    if isinstance(metadata.get("creator"), str):
        metadata["creator"] = [{"@type": "Person", "name": metadata["creator"]}]
    try:
        validate(metadata)
        return json.dumps(metadata, allow_nan=False).encode()
    except (ValueError, fastjsonschema.JsonSchemaException):
        raise HTTPException(422, "Invalid authored metadata") from None


@app.post("/api/resources", status_code=202)
def create(metadata: dict, user=Depends(member)):
    """Allocate a private UUID and submit the first authored object. Indexing is asynchronous."""
    encode_metadata(metadata)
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
            encode_metadata(metadata),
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


@app.get("/api/resources/{pk}/authored", responses={200: ETAG})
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
    metadata: dict,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously."""
    return storage(
        user,
        pk,
        AUTHORED,
        encode_metadata(metadata),
        if_match,
    )


def file_key(name):
    if not valid_path(name):
        raise HTTPException(400, "Use safe file and folder names")
    return "data/contents/" + name


FILE_EDIT = "/api/resources/{pk}/file-metadata-overrides/{name:path}"


def raster_key(pk, name, user, expected=None):
    file_key(name)
    if "GeoTIFF" not in ENABLED:
        raise HTTPException(404, "GeoTIFF disabled")
    doc = json.loads(storage(user, pk, CANONICAL).body)
    part = next(
        (p for p in doc["hasPart"] if p["name"] == name and "subjectOf" in p), None
    )
    if not part:
        raise HTTPException(404, "No extracted GeoTIFF")
    if expected and part.get("hs:fileIdentity", "legacy") != expected:
        raise HTTPException(409, "File identity changed. Reload before editing.")
    return current_sidecar(user, pk, part)


def current_sidecar(user, pk, part):
    current = storage(user, pk, file_key(part["name"]))
    identity = current.headers.get("X-File-Identity")
    if identity != part.get("hs:fileIdentity") or (
        part.get("etag") and current.headers["etag"] != part["etag"]
    ):
        raise HTTPException(409, "File changed. Wait for extraction before editing.")
    return sidecar(scope(part["name"]), identity)


@app.get(
    FILE_EDIT,
    response_model=RasterEdits,
    responses={
        200: ETAG,
        204: {
            "description": "No authored overrides yet. No ETag. Create with If-None-Match: *."
        },
    },
)
def read_edits(pk: str, name: str, user=Depends(current)):
    """Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === "logan1.tif")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.
    """
    key = raster_key(pk, name, user)
    try:
        return storage(user, pk, key)
    except HTTPException as exc:
        if exc.status_code == 404 and exc.detail == "NoSuchKey":
            return Response(status_code=204, headers={"Cache-Control": "no-store"})
        raise


@app.put(
    FILE_EDIT,
    status_code=202,
    responses={202: ETAG, 412: {"description": "Reload stale overrides"}},
)
def write_edits(
    pk: str,
    name: str,
    metadata: RasterEdits,
    x_file_identity: str | None = Header(None, pattern=r"^(legacy|[a-f0-9]{32})$"),
    if_match: str | None = Header(None, pattern='^"[0-9a-f]{32}"$'),
    if_none_match: str | None = Header(None, pattern=r"^\*$"),
    user=Depends(current),
):
    """Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.
    """
    if bool(if_match) == bool(if_none_match):
        raise HTTPException(428, "Use exactly one conditional header")
    return storage(
        user,
        pk,
        raster_key(pk, name, user, x_file_identity),
        metadata.model_dump_json(exclude_unset=True).encode(),
        if_match,
    )


@app.get("/api/resources/{pk}/generations/{generation}")
def manifest(pk: str, generation: str, user=Depends(current)):
    """Protected immutable generation detail. The S3 proxy checks current editor or owner access."""
    if not re.fullmatch(RID, generation):
        raise HTTPException(404)
    return storage(user, pk, detail_key(generation))


@app.put("/api/resources/{pk}/files/{name:path}", status_code=202)
def upload(
    pk: str,
    name: str,
    data: bytes = Body(media_type="application/octet-stream"),
    user=Depends(member),
):
    """Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event."""
    return storage(user, pk, file_key(name), data)


@app.get("/api/resources/{pk}/files/{name:path}")
def download(pk: str, name: str, user=Depends(current)):
    result = storage(user, pk, file_key(name))
    result.headers["Content-Disposition"] = "attachment"
    return result


class Transfer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["copy", "move"]
    destination: str = Field(
        description="New relative file path. Rename is a move within a folder."
    )


class Transferred(BaseModel):
    destination: str
    etag: str
    metadata: Literal["copied", "preserved", "absent"]


def matched_file(user, pk, name, etag):
    file = storage(user, pk, file_key(name))
    if file.headers["etag"] != etag:
        raise HTTPException(412, "File changed. Refresh the browser.")
    return file


@app.delete("/api/resources/{pk}/files/{name:path}", status_code=202)
def remove_file(
    pk: str,
    name: str,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Delete the matching file. Generated metadata is removed asynchronously. Authored history is retained."""
    matched_file(user, pk, name, if_match)
    return storage(user, pk, file_key(name), match=if_match, delete=True)


@app.post(
    "/api/resources/{pk}/files/{name:path}", status_code=202, response_model=Transferred
)
def transfer(
    pk: str,
    name: str,
    operation: Transfer,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.
    """
    dest = operation.destination
    key = file_key(dest)
    source = matched_file(user, pk, name, if_match)
    meta = None
    if "GeoTIFF" in ENABLED and name.lower().endswith((".tif", ".tiff")):
        try:
            meta = storage(
                user, pk, sidecar(scope(name), source.headers.get("X-File-Identity"))
            )
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
    created = storage(user, pk, key, source.body)
    status = "absent"
    if meta is not None:
        try:
            identity = created.headers.get("X-File-Identity")
            if not identity:
                raise HTTPException(
                    409, "Destination identity unavailable. Both files retained."
                )
            storage(user, pk, sidecar(scope(dest), identity), meta.body)
            status = "copied"
        except HTTPException as exc:
            if exc.status_code != 412:
                raise
            status = "preserved"
    if operation.action == "move":
        if (
            meta is not None
            and storage(
                user, pk, sidecar(scope(name), source.headers.get("X-File-Identity"))
            ).headers["etag"]
            != meta.headers["etag"]
        ):
            raise HTTPException(409, "Source metadata changed. Both files retained.")
        storage(user, pk, file_key(name), match=if_match, delete=True)
    return {"destination": dest, "etag": created.headers["etag"], "metadata": status}


class Entry(BaseModel):
    id: int
    user: int
    grantor: int
    resource: str
    privilege: Literal["Owner", "Change", "View"]


class GroupEntry(BaseModel):
    id: int
    group: int
    grantor: int
    resource: str
    privilege: Literal["Change", "View"]


class ACL(BaseModel):
    targets: dict | None = None
    users: list[Entry]
    groups: list[GroupEntry]


class Change(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "oneOf": [{"required": ["user_id"]}, {"required": ["group_id"]}]
        },
    )
    user_id: int | str | None = None
    group_id: int | str | None = None
    privilege: int = Field(
        ge=1, le=4, description="1 owner, 2 change, 3 view, 4 revoke"
    )


ACL_ERRORS = {
    400: {
        "description": "Invalid target combination, group ownership or protected grant"
    },
    404: {"description": "Unknown user or group"},
    401: {"description": "Sign in with a local account"},
    403: {"description": "Insufficient resource privilege"},
}


class Success(BaseModel):
    success: str


class EffectivePermission(BaseModel):
    permission: Literal["none", "view", "edit", "owner"]


@app.get(
    ACCESS, response_model=ACL, response_model_exclude_none=True, responses=ACL_ERRORS
)
def access(pk: str, include_targets: bool = False, user=Depends(member)):
    """Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.
    """
    resource = resource_for(pk, user)
    grants = Grant.objects.filter(resource=resource)
    groups = GroupGrant.objects.filter(resource=resource)
    if privilege(user, resource) != PC.OWNER:
        groups = groups.filter(group__g2ugp__user=user, group__gaccess__active=True)
        grants = grants.filter(user=user)
    return {
        "targets": workspace.sharing(resource, user) if include_targets else None,
        "groups": [
            dict(
                id=g.pk,
                group=g.group_id,
                resource=pk,
                grantor=g.grantor_id,
                privilege=PC.NAMES[g.privilege],
            )
            for g in groups
        ],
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


def principal(user_id, group_id, user, resource):
    if (user_id is None) == (group_id is None):
        raise HTTPException(400, "Specify exactly one of user_id and group_id")
    name = str(group_id if group_id is not None else user_id)
    if not name.strip() or (name.isdecimal() and len(name) > 10):
        raise HTTPException(400, "Invalid subject")
    if group_id is not None:
        groups = Group.objects.filter(gaccess__active=True)
        if not user.is_superuser:
            from django.db.models import Q
            from groups import visible

            # A resource owner must be able to revoke a prior grant after leaving.
            prior = GroupGrant.objects.filter(resource=resource).values("group_id")
            groups = groups.filter(Q(pk__in=visible(user)) | Q(pk__in=prior))
        target = groups.filter(name=name).first()
        if not target and name.isdecimal():
            target = groups.filter(pk=int(name)).first()
    else:
        users = User.objects.filter(is_active=True).exclude(username="visitor")
        if name.isdecimal():
            target = users.filter(pk=int(name)).first()
        else:
            target = users.filter(username__iexact=name).first()
            if not target:
                matches = list(users.filter(email__iexact=name)[:2])
                target = matches[0] if len(matches) == 1 else None
    if not target:
        raise HTTPException(404, "Local user or active group not found")
    return target


@transaction.atomic
def change(pk, user, level, user_id=None, group_id=None, via_access=False):
    resource = resource_for(pk, user, PC.CHANGE if via_access else PC.VIEW)
    actor = privilege(user, resource)
    target = principal(user_id, group_id, user, resource)
    if group_id is not None:
        if level == PC.OWNER:
            raise HTTPException(400, "Groups cannot own resources")
        if level != PC.NONE and not (
            user.is_superuser or target.g2ugp.filter(user=user).exists()
        ):
            raise HTTPException(403, "Join the group before sharing")
        model = GroupGrant
        lookup = {"group": target, "resource": resource}
    else:
        model = Grant
        lookup = {"user": target, "resource": resource}
    previous = model.get_privilege(**lookup)
    if actor != PC.OWNER:
        if (
            resource.published
            or (target == user and level < previous)
            or actor > level
            or (level >= previous and target != user)
        ):
            raise HTTPException(403, "Insufficient sharing privilege")
        if level == PC.NONE and target != user:
            raise HTTPException(403, "Only owners can revoke other grants")
    if previous == PC.OWNER and level != PC.OWNER:
        owners = Grant.objects.filter(resource=resource, privilege=PC.OWNER)
        if owners.count() == 1 or owners.order_by("pk").first().user_id == target.pk:
            raise HTTPException(400, "Cannot remove original or sole owner")
    if level == PC.NONE:
        if previous == PC.NONE:
            raise HTTPException(400, "No explicit grant")
        model.objects.filter(**lookup).delete()
    elif previous != level:
        model.objects.update_or_create(
            **lookup, defaults={"grantor": user, "privilege": level}
        )


@app.put(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def grant(pk: str, body: Change, user=Depends(member)):
    """Set either user_id or group_id. Editors may grant up to edit. Groups cannot own."""
    change(pk, user, body.privilege, body.user_id, body.group_id, via_access=True)
    return {"success": "Resource access privileges added."}


@app.delete(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def revoke(
    pk: str,
    user_id: str | None = None,
    group_id: str | None = None,
    user=Depends(member),
):
    """Remove one explicit grant. Other grants and public reads remain effective."""
    change(pk, user, PC.NONE, user_id, group_id, via_access=True)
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
    """Share by username, email or ID. Readers may grant view. Use none to revoke."""
    change(pk, user, PC.from_string(privilege), user_id=user_id)


@app.post(
    ROOT + "share/{privilege}/group/{group_id}/", status_code=204, responses=ACL_ERRORS
)
def share_group(
    pk: str,
    privilege: Literal["owner", "edit", "view", "none"],
    group_id: str,
    user=Depends(member),
):
    """Share by group name or ID. Members grant view or edit. Resource owners revoke."""
    change(pk, user, PC.from_string(privilege), group_id=group_id)


@app.get("/api/resources/{pk}/permission", response_model=EffectivePermission)
def permission(pk: str, user=Depends(current)):
    """Effective privilege for this request including public read access."""
    resource = Resource.objects.filter(pk=pk).first()
    level = privilege(user, resource) if resource else PC.NONE
    return {"permission": ["", "owner", "edit", "view", "none"][level]}


@app.post(
    "/api/resources/{pk}/publish",
    status_code=202,
    responses={
        409: {
            "description": "Publication pending or canonical record behind authored content"
        },
        502: {"description": "Deposit unconfirmed. Resource stays private and locked."},
    },
)
def publish(pk: str, user=Depends(member)):
    """Owner publishes once. Mock by default. Test mode requires a creator and test-only configuration."""
    resource = resource_for(pk, user, PC.OWNER)
    if not resource.published:
        # Reserve the deposit before reading S3. The proxy denies new writes while pending.
        if not Resource.objects.filter(pk=pk, published=False, doi="").update(
            doi="pending"
        ):
            raise HTTPException(409, "Deposit pending reconciliation")
        try:
            doc = json.loads(storage(user, pk, CANONICAL).body)
            authored = json.loads(storage(user, pk, AUTHORED).body)
            rasters = [p for p in doc.get("hasPart", []) if p.get("subjectOf")]
            if rasters:
                inputs = {}
                if doc.get("hs:generation"):
                    key = detail_key(doc["hs:generation"])
                    inputs = json.loads(storage(user, pk, key).body)["inputs"]
                for part in rasters:
                    token = scope(part["name"])
                    expected = inputs.get(token + ":user", {}).get("etag")
                    user_key = current_sidecar(user, pk, part)
                    try:
                        actual = storage(user, pk, user_key).headers["etag"]
                    except HTTPException as exc:
                        if exc.status_code != 404:
                            raise
                        actual = None
                    if actual != expected:
                        raise HTTPException(409, "Wait for file metadata merge")
            if {k: doc[k] for k in schema["properties"] if k in doc} != authored:
                raise HTTPException(409, "Wait for canonical metadata")
        except Exception:
            Resource.objects.filter(pk=pk, doi="pending").update(doi="")
            raise
        try:
            identifier = doi.register(pk, doc)
        except ValueError:
            Resource.objects.filter(pk=pk, doi="pending").update(doi="")
            raise HTTPException(422, "Check test settings and creator") from None
        except doi.DepositError:
            raise HTTPException(
                502, "Deposit unconfirmed. Reconcile before retrying."
            ) from None
        Resource.objects.filter(pk=pk, doi="pending").update(
            published=True, doi=identifier
        )
        resource.doi = identifier
    celery_app.send_task(
        "hs_event_s3.tasks.sync_discovery_collection", args=[pk], queue="s3_events"
    )
    return {"doi": resource.doi}


from discovery import routes  # noqa: E402

routes(app, catalog, current)
import workspace  # noqa: E402

workspace.routes(app, member)
import groups  # noqa: E402

groups.routes(app, member)
from fastapi.openapi.utils import get_openapi  # noqa: E402


def contract():
    if app.openapi_schema:
        return app.openapi_schema
    spec = get_openapi(title=app.title, version=app.version, routes=app.routes)
    edit = json.loads(
        json.dumps(schema).replace("#/definitions/", "#/components/schemas/")
    )
    components = spec["components"]["schemas"]
    components.update(edit.pop("definitions"))
    components["AuthoredMetadata"] = edit
    content = {
        "application/json": {
            "schema": {"$ref": "#/components/schemas/AuthoredMetadata"}
        }
    }
    path = spec["paths"]["/api/resources/{pk}/authored"]
    path["get"]["responses"]["200"]["content"] = content
    for op in [path["put"], spec["paths"]["/api/resources"]["post"]]:
        op["requestBody"]["content"] = content
    contracts.enrich(spec)
    app.openapi_schema = spec
    return spec


app.openapi = contract
app.mount("/", StaticFiles(directory="/vue", html=True))
