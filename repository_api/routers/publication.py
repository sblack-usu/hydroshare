import json
import os

from api.celery_app import celery_app
from fastapi import APIRouter, Depends, HTTPException

from repository_api import doi
from repository_api.db import PC, Resource, NATIVE, frozen
from django.db import transaction
from repository_api.dependencies import member, resource_for, storage
from repository_api.snapshots import Snapshot
from repository_api.settings import (
    AUTHORED,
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
        with transaction.atomic():
            resource = resource_for(pk, user, PC.OWNER, lock=True)
            reserved = not frozen(resource) and Resource.objects.filter(
                pk=resource.pk, doi=""
            ).update(doi="pending")
        if not reserved:
            raise HTTPException(409, "Deposit pending reconciliation")
        try:
            snap = Snapshot(user, pk, protected=True)
            doc = snap.doc
            snap.check_publication()
            authored = json.loads(storage(user, pk, AUTHORED).body)
            projection = {k: doc[k] for k in schema["properties"] if k in doc}
            related = projection.pop("subjectOf", [])[2:]
            if related or "subjectOf" in authored:
                projection["subjectOf"] = related
            if projection != authored:
                raise HTTPException(409, "Wait for canonical metadata")
        except Exception:
            Resource.objects.filter(pk=resource.pk, doi="pending").update(doi="")
            raise
        try:
            identifier = doi.register(pk, doc)
        except ValueError:
            Resource.objects.filter(pk=resource.pk, doi="pending").update(doi="")
            raise HTTPException(422, "Check test settings and creator") from None
        except doi.DepositError:
            raise HTTPException(
                502, "Deposit unconfirmed. Reconcile before retrying."
            ) from None
        with transaction.atomic():
            pending = Resource.objects.filter(pk=resource.pk, doi="pending")
            if NATIVE:
                from hs_access_control.models import ResourceAccess

                if not pending.update(
                    doi=identifier
                ) or not ResourceAccess.objects.filter(resource=resource).update(
                    published=True, public=True, discoverable=True, immutable=True
                ):
                    raise HTTPException(409, "Publication state changed")
            else:
                if not pending.update(published=True, doi=identifier):
                    raise HTTPException(409, "Publication state changed")
            if os.getenv("HS_GCS_DATA"):
                from repository_api.gcs import record
                from repository_api.settings import META

                record(pk, META, pk + "/" + AUTHORED)
        resource.doi = identifier
    if os.getenv("HS_GCS_DATA"):
        return {"doi": resource.doi}
    celery_app.send_task(
        "hs_event_s3.tasks.sync_discovery_collection", args=[pk], queue="s3_events"
    )
    return {"doi": resource.doi}
