import os
import hashlib
import re
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from fastapi import Depends, HTTPException, Response, Request
from fastapi.security import HTTPBasic

from repository_api.db import PC, lookup, local_user, privilege, signing_key
from repository_api.models.files import scope, sidecar, valid_path
from repository_api.settings import (
    AUTHORED,
    CANONICAL,
    DATA,
    META,
    RID,
)


def current(request: Request, credentials=Depends(HTTPBasic(auto_error=False))):
    if os.getenv("KC_SECRET"):
        from repository_api.routers.oidc import session_user

        return session_user(request)
    if not credentials:
        return local_user("visitor")
    from django.contrib.auth.hashers import check_password

    user = local_user(credentials.username)
    if (
        not user
        or user.username == "visitor"
        or not check_password(credentials.password, user.password)
    ):
        raise HTTPException(
            401, "Invalid local credentials", headers={"WWW-Authenticate": "Basic"}
        )
    return user


def member(user=Depends(current)):
    if user.username == "visitor":
        raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})
    return user


def resource_for(pk, user, needed=PC.VIEW, lock=False):
    resource = lookup(pk, lock)
    if not resource or privilege(user, resource) > needed:
        raise HTTPException(403, "Insufficient access")
    return resource


def credentials(user, pk, internal=False):
    key = f"{user.username}:{pk}:{int(time.time()) + 900}"
    if internal:
        key += ":snapshot"
    return {"aws_access_key_id": key, "aws_secret_access_key": signing_key(key)}


def proxy_client(user, pk):
    """All storage policy is enforced downstream by the signed proxy."""
    if not re.fullmatch(RID, pk):
        raise HTTPException(404)
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("HS_PROXY_URL", "http://proxy:9000"),
        **credentials(user, pk, internal=True),
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            retries={"total_max_attempts": 1},
        ),
    )


def storage(user, pk, key, body=None, match=None, delete=False, client=None):
    client = client or proxy_client(user, pk)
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


def file_key(name):
    if not valid_path(name):
        raise HTTPException(400, "Use safe file and folder names")
    return "data/contents/" + name


def current_sidecar(user, pk, part):
    current = storage(user, pk, file_key(part["name"]))
    identity = current.headers.get("X-File-Identity")
    if (
        (
            not part.get("etag")
            and hashlib.sha256(current.body).hexdigest() != part["sha256"]
        )
        or identity != part.get("hs:fileIdentity")
        or (part.get("etag") and current.headers["etag"] != part["etag"])
    ):
        raise HTTPException(409, "File changed. Wait for extraction before editing.")
    return sidecar(scope(part["name"]), identity)


ETAG = {
    "headers": {
        "ETag": {"description": "Quoted object version", "schema": {"type": "string"}}
    }
}
