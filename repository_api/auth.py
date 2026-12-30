import os
from repository_api.models.files import is_sidecar, is_detail
from repository_api.models.files import trace_key, split_key
from datetime import datetime, timezone
from fastapi import FastAPI
from api.routers.events import router
from api.sigv4 import verify_signature_v4
from repository_api.db import (
    local_user,
    lookup,
    frozen,
    NATIVE,
    PC,
    privilege,
    signing_key,
)
from repository_api.settings import META, DATA, AUTHORED, CANONICAL

app = FastAPI()
app.include_router(router, prefix="/s3")


@app.post("/minio/verify-signature/")
def verify(payload: dict):
    key = payload["auth_info"]["access_key"]
    pieces = key.split(":")
    # Split packs can contain superseded records. Only the snapshot resolver
    # gets a signed internal key. It walks the authorized dataset root.
    internal = len(pieces) == 4 and pieces[-1] == "snapshot"
    if internal:
        pieces.pop()
    if split_key(payload["path"].split("/", 3)[-1]) and not internal:
        return {"allow": False}
    if len(pieces) != 3 or not pieces[2].isdigit() or len(pieces[2]) > 12:
        return {"allow": False}
    username, rid, expires = pieces
    path = payload["path"]
    target = (
        payload["query_params"].get("prefix", "").partition("/")[0]
        if path.rstrip("/") == "/" + DATA
        else (path.split("/") + [""])[2]
    )
    if int(expires) < datetime.now(timezone.utc).timestamp() or target != rid:
        return {"allow": False}
    user = local_user(username)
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
    user = local_user(check["conditions"]["username"][0])
    rid, _, key = check["object"].partition("/")
    resource = lookup(rid)
    allowed = False
    if user and resource:
        if (
            NATIVE
            and resource.raccess.require_download_agreement
            and check["bucket"] == DATA
        ):
            return {"result": {"allow": False}}
        level = privilege(user, resource)
        read = check["action"] in ("s3:GetObject", "s3:HeadObject", "s3:ListBucket")
        writable = (check["bucket"] == DATA and key.startswith("data/contents/")) or (
            check["bucket"] == META and key == AUTHORED
        )
        canonical = check["bucket"] == META and (key == CANONICAL or split_key(key))
        if check["bucket"] == META and (
            is_detail(key) or trace_key(key) or is_sidecar(key)
        ):
            editable = level <= PC.CHANGE
            return {
                "result": {
                    "allow": editable
                    and (
                        read
                        or (
                            is_sidecar(key)
                            and check["action"] == "s3:PutObject"
                            and not frozen(resource)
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
            and not frozen(resource)
            and level <= PC.CHANGE
        )
    return {"result": {"allow": allowed}}


@app.get("/state/{rid}")
def lifecycle(rid: str):
    resource = lookup(rid)
    if not resource:
        from fastapi import HTTPException

        raise HTTPException(404)
    return {
        "published": resource.published,
        "doi": resource.doi if resource.published else "",
    }


if os.environ.get("KC_LINK"):
    from repository_api.routers.legacy_identity import router as identities

    app.include_router(identities)
