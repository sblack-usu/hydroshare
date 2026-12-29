import json

from api.celery_app import celery_app
from fastapi import APIRouter, Depends, HTTPException

from repository_api import doi
from repository_api.db import PC, Resource
from repository_api.dependencies import current_sidecar, member, resource_for, storage
from repository_api.models.files import detail_key, scope
from repository_api.settings import (
    AUTHORED,
    CANONICAL,
    schema,
)

router = APIRouter()


@router.post(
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
