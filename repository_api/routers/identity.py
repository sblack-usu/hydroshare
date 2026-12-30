import os
from fastapi import APIRouter, Depends, HTTPException

from repository_api import doi
from repository_api.dependencies import credentials, current, member, resource_for
from repository_api.models.files import RasterEdits
from repository_api.settings import (
    ENABLED,
    PROFILE,
    schema,
)

router = APIRouter()


@router.post("/api/resources/{pk}/credentials")
def scoped_credentials(pk: str, user=Depends(member)):
    """15-minute SigV4 key for this resource. Proxy checks current privileges on every request."""
    resource_for(pk, user)
    return credentials(user, pk)


@router.get("/api/config")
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


@router.get("/api/session")
def session(require: bool = False, user=Depends(current)):
    """Return the local session. Set require=true for a Basic authentication challenge."""
    if os.getenv("KC_SECRET"):
        if user.username == "visitor":
            if require:
                raise HTTPException(401, "Sign in through Keycloak")
            return {"signedIn": False, "oidc": True}
        return {
            "signedIn": True,
            "username": user.username,
            "id": user.pk,
            "oidc": True,
        }
    if user.username == "visitor":
        if require:
            raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})
        return {"signedIn": False}
    return {"signedIn": True, "username": user.username, "id": user.pk}
