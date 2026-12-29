import logging
from typing import Optional

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from api.celery_app import celery_app

router = APIRouter()
logger = logging.getLogger("hs-s3-auth")


class S3Event(BaseModel):
    action: str
    bucket: str
    object_path: str
    username: str
    user_id: Optional[int] = None
    file_size: int = 0
    content_sha256: Optional[str] = None
    zone: str


@router.post("/event/", status_code=204)
async def receive_s3_event(event: S3Event):
    """Only accepted PUTs and DELETEs feed the standalone extraction queue."""
    if event.action in ("s3:PutObject", "s3:DeleteObject"):
        await run_in_threadpool(
            celery_app.send_task, "hs_extract.tasks.extract_metadata",
            kwargs=event.model_dump(), queue="extract", ignore_result=True,
        )
