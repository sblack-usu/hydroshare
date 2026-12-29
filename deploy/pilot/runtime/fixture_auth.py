"""Local fixture policy only. Reuse hs_s3_auth verification and event fanout."""

from datetime import datetime, timezone
from fastapi import FastAPI
from api.routers.events import router
from api.sigv4 import verify_signature_v4
from settings import META, secret, zones, resources, beta, zone_for, owner_for

app = FastAPI()
app.include_router(router, prefix="/s3")


@app.post("/minio/verify-signature/")
def verify(payload: dict):
    info = payload["auth_info"]
    key = info["access_key"]
    if (key == "overlay" and beta) or (not beta and key in resources.values()):
        password = secret(key)
    else:
        return {"allow": False}
    date = datetime.strptime(
        payload["headers"]["x-amz-date"], "%Y%m%dT%H%M%SZ"
    ).replace(tzinfo=timezone.utc)
    valid = abs((datetime.now(timezone.utc) - date).total_seconds()) < 300
    return {
        "allow": valid and verify_signature_v4(secret_key=password, **payload),
        "user_id": 1,
    }


@app.post("/minio/authorization/")
def authorize(payload: dict):
    check = payload["input"]
    user = check["conditions"]["username"][0]
    key = check["object"]
    rid, _, name = key.partition("/")
    action = check["action"]
    read = action in ("s3:GetObject", "s3:HeadObject")
    contents = name.startswith("data/contents/")
    if user and owner_for(rid) == user:
        zone = zone_for(rid)
        data = (
            zone != "overlay"
            and check["bucket"] == zones[zone]["bucket_name"]
            and contents
        )
        author = check["bucket"] == META and name == ".hsmetadata/user_metadata.json"
        imported = (
            user == "overlay"
            and zone == "overlay"
            and check["bucket"] == META
            and name == ".hsmetadata/import.json"
        )
        return {
            "result": {
                "allow": (data or author or imported)
                and (read or action == "s3:PutObject")
            }
        }
    return {"result": {"allow": False}}
