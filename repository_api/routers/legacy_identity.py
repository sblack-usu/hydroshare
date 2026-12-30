"""Internal CUAHSI User Migration SPI contract, isolated from public API."""

import os
import secrets
from uuid import NAMESPACE_URL, uuid5
from django.contrib.auth.hashers import check_password
from django.db.models import Q
from fastapi import APIRouter, HTTPException, Request, Response
from repository_api.db import User

router = APIRouter(include_in_schema=False)


def find(key, request):
    if not secrets.compare_digest(
        request.headers.get("authorization", "").encode(),
        ("Bearer " + os.environ["KC_LINK"]).encode(),
    ):
        raise HTTPException(401)
    rows = list(User.objects.filter(Q(username__iexact=key) | Q(email__iexact=key))[:2])
    if len(rows) != 1 or rows[0].password.startswith("!oidc:"):
        raise HTTPException(404)
    return rows[0]


def eligible(u):
    return (
        u.is_active
        and not u.is_staff
        and not u.is_superuser
        and u.has_usable_password()
    )


def legacy_subject(user):
    # The provider accepts an explicit external id. Bind it to the retained account.
    return str(uuid5(NAMESPACE_URL, f"urn:river:legacy:{user.pk}:{user.username}"))


@router.get("/userKeycloak/{key}")
def details(key: str, request: Request):
    u = find(key, request)
    return dict(
        id=legacy_subject(u),
        username=u.username,
        email=u.email or f"legacy-{u.pk}@river.invalid",
        firstName=u.first_name or u.username,
        lastName=u.last_name or "Pilot",
        enabled=eligible(u),
        emailVerified=False,
        attributes={},
        roles=["hydroshare-imported"],
    )


@router.post("/userKeycloak/{key}")
def validate(key: str, request: Request, body: dict):
    u = find(key, request)
    valid = (
        eligible(u)
        and isinstance(body.get("password"), str)
        and check_password(body["password"], u.password)
    )
    return Response(status_code=200 if valid else 400)
