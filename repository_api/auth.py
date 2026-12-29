from repository_api.models.files import is_sidecar, is_detail
from datetime import datetime, timezone
from fastapi import FastAPI
from api.routers.events import router
from api.sigv4 import verify_signature_v4
from repository_api.db import User, Resource, PC, privilege, signing_key
from repository_api.settings import META, DATA, AUTHORED, CANONICAL

app = FastAPI()
app.include_router(router, prefix="/s3")


@app.post("/minio/verify-signature/")
def verify(payload: dict):
    key = payload["auth_info"]["access_key"]
    pieces = key.split(":")
    if len(pieces) != 3 or not pieces[2].isdigit() or len(pieces[2]) > 12:
        return {"allow": False}
    username, rid, expires = pieces
    if (
        int(expires) < datetime.now(timezone.utc).timestamp()
        or payload["path"].split("/")[2] != rid
    ):
        return {"allow": False}
    user = User.objects.filter(username=username, is_active=True).first()
    if not user:
        return {"allow": False}
    date = datetime.strptime(
        payload["headers"]["x-amz-date"], "%Y%m%dT%H%M%SZ"
    ).replace(tzinfo=timezone.utc)
    fresh = abs((datetime.now(timezone.utc) - date).total_seconds()) < 300
    return {
        "allow": fresh and verify_signature_v4(secret_key=signing_key(key), **payload),
        "user_id": user.pk,
    }


@app.post("/minio/authorization/")
def authorize(payload: dict):
    check = payload["input"]
    user = User.objects.filter(
        username=check["conditions"]["username"][0], is_active=True
    ).first()
    rid, _, key = check["object"].partition("/")
    resource = Resource.objects.filter(pk=rid).first()
    allowed = False
    if user and resource:
        level = privilege(user, resource)
        read = check["action"] in ("s3:GetObject", "s3:HeadObject")
        writable = (check["bucket"] == DATA and key.startswith("data/contents/")) or (
            check["bucket"] == META and key == AUTHORED
        )
        canonical = check["bucket"] == META and key == CANONICAL
        if check["bucket"] == META and (is_detail(key) or is_sidecar(key)):
            editable = level <= PC.CHANGE
            return {
                "result": {
                    "allow": editable
                    and (
                        read
                        or (
                            is_sidecar(key)
                            and check["action"] == "s3:PutObject"
                            and not resource.published
                            and not resource.doi
                        )
                    )
                }
            }
        allowed = (read and level <= PC.VIEW and (writable or canonical)) or (
            (
                check["action"] == "s3:PutObject"
                or (check["action"] == "s3:DeleteObject" and check["bucket"] == DATA)
            )
            and writable
            and not resource.published
            and not resource.doi
            and level <= PC.CHANGE
        )
    return {"result": {"allow": allowed}}


@app.get("/state/{rid}")
def lifecycle(rid: str):
    resource = Resource.objects.get(pk=rid)
    return {
        "published": resource.published,
        "doi": resource.doi if resource.published else "",
    }
