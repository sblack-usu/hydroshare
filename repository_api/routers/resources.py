import json
from uuid import uuid4

import fastjsonschema
from django.db import transaction
from fastapi import APIRouter, Depends, Header, HTTPException

from repository_api.db import PC, Grant, Resource, NATIVE
from repository_api.dependencies import ETAG, current, member, storage
from repository_api.snapshots import Snapshot
from repository_api.settings import (
    AUTHORED,
    schema,
)

router = APIRouter()
validate = fastjsonschema.compile(schema, use_default=False)


def encode_metadata(metadata):
    if isinstance(metadata.get("creator"), str):
        metadata["creator"] = [{"@type": "Person", "name": metadata["creator"]}]
    try:
        validate(metadata)
        return json.dumps(metadata, allow_nan=False).encode()
    except (ValueError, fastjsonschema.JsonSchemaException):
        raise HTTPException(422, "Invalid authored metadata") from None


@router.post("/api/resources", status_code=202)
def create(metadata: dict, user=Depends(member)):
    """Allocate a private UUID and submit the first authored object. Indexing is asynchronous."""
    encode_metadata(metadata)
    with transaction.atomic():
        if NATIVE:
            from repository_api.native import allocate

            resource = allocate(uuid4().hex, user)
        else:
            resource = Resource.objects.create(short_id=uuid4().hex)
        Grant.objects.create(
            resource=resource, user=user, grantor=user, privilege=PC.OWNER
        )
    try:
        storage(
            user,
            resource.short_id,
            AUTHORED,
            encode_metadata(metadata),
        )
    except HTTPException as e:
        if e.status_code in (400, 403, 413, 422):
            (resource.page_ptr if NATIVE else resource).delete()
        raise
    return {"id": resource.short_id}


@router.get(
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
def canonical(pk: str, generation: str | None = None, user=Depends(current)):
    """Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes."""
    return Snapshot(user, pk, generation).response(full=True)


@router.get("/api/resources/{pk}/authored", responses={200: ETAG})
def authored(pk: str, user=Depends(current)):
    """Read editable fields and the quoted ETag required by PUT."""
    return storage(user, pk, AUTHORED)


@router.put(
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
