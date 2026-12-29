"""Local fixture policy only. Reuse hs_s3_auth verification and event fanout."""

from datetime import datetime, timezone
import json
from fastapi import FastAPI
from api.routers.events import router
from api.sigv4 import verify_signature_v4
from pathlib import Path
from settings import META, secret, zones, resources

app = FastAPI()
app.include_router(router, prefix="/s3")


def delegation():
    if (Path("/run/pilot/remote/beta.json")).is_file():
        return json.loads(secret("beta.json"))
    return {}


@app.post("/minio/verify-signature/")
def verify(payload: dict):
    info = payload["auth_info"]
    key = info["access_key"]
    remote = delegation()
    if key in resources.values():
        password = secret(key)
    elif key == remote.get("access") and key.split(":")[0] not in zones:
        password = remote["secret"]
    else:
        return {"allow": False}
    date = datetime.strptime(payload["headers"]["x-amz-date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    valid = abs((datetime.now(timezone.utc) - date).total_seconds()) < 300
    return {"allow": valid and verify_signature_v4(secret_key=password, **payload), "user_id": 1}


@app.post("/minio/authorization/")
def authorize(payload: dict):
    check = payload["input"]
    user = check["conditions"]["username"][0]
    key = check["object"]
    rid, _, name = key.partition("/")
    action = check["action"]
    read = action in ("s3:GetObject", "s3:HeadObject")
    contents = name.startswith("data/contents/")
    if resources.get(rid) == user:
        data = check["bucket"] == zones[user]["bucket_name"] and contents
        author = check["bucket"] == META and name == ".hsmetadata/user_metadata.json"
        return {"result": {"allow": (data or author) and (read or action == "s3:PutObject")}}
    remote = delegation()
    return {
        "result": {
            "allow": bool(remote)
            and user not in zones
            and read
            and contents
            and rid == remote["resource"]
            and user == remote["access"].split(":")[0]
            and check["bucket"] == zones["beta"]["bucket_name"]
        }
    }
