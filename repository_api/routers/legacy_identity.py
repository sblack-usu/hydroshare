"""Internal CUAHSI User Migration SPI contract, isolated from public API."""

import os
import secrets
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
        and bool(u.email)
    )


@router.get("/userKeycloak/{key}")
def details(key: str, request: Request):
    u = find(key, request)
    return dict(
        username=u.username,
        email=u.email or None,
        firstName=u.first_name,
        lastName=u.last_name,
        enabled=eligible(u),
        emailVerified=eligible(u),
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
