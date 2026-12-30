"""Pilot authorization code flow with server-side state and sessions."""

import base64
import hashlib
import json
import os
import re
import secrets
from urllib.parse import urlencode

import httpx
import jwt
import redis
from django.db import transaction, connection
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from repository_api.db import User, local_user
from repository_api.routers.legacy_identity import legacy_subject

router = APIRouter(prefix="/api/oidc", include_in_schema=False)
ORIGIN = os.environ.get("REPOSITORY_ORIGIN", "http://127.0.0.1:19680")
SECURE = ORIGIN.startswith("https://")
CALLBACK = ORIGIN + "/api/oidc/callback"
ISSUER = (ORIGIN if SECURE else "http://localhost:19683") + "/auth/realms/river"
PUBLIC = ISSUER + "/protocol/openid-connect/"
INTERNAL = (
    os.getenv("KC_INTERNAL", "http://keycloak:8080")
    + "/auth/realms/river/protocol/openid-connect/"
)
CLIENT = "repository"
cache = redis.Redis.from_url(
    os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0").rsplit("/", 1)[0] + "/4",
    decode_responses=True,
)
keys = jwt.PyJWKClient(INTERNAL + "certs", timeout=5)


def require(test):
    if not test:
        raise HTTPException(403, "Identity could not be verified")


@transaction.atomic
def resolve(c):
    name = c.get("preferred_username", "")
    email = c.get("email", "")
    require(email and len(email) <= 254 and c.get("sub"))
    require(re.fullmatch(r"[a-zA-Z0-9_.-]{1,150}", name) and name.lower() != "visitor")
    verified = c.get("email_verified") is True
    require(verified or os.environ.get("REQUIRE_VERIFIED_EMAIL") == "false")
    tag = "!oidc:" + hashlib.sha256((ISSUER + "\0" + c["sub"]).encode()).hexdigest()
    with connection.cursor() as cur:
        if connection.vendor == "postgresql":
            cur.execute("SELECT pg_advisory_xact_lock(196801)")
        else:
            # Serialize claims with the existing SQLite writer lock.
            cur.execute("UPDATE auth_user SET id=id WHERE 0")
    matches = list(User.objects.filter(username__iexact=name)[:2])
    require(len(matches) <= 1)
    u = matches[0] if matches else None
    require(
        not User.objects.filter(email__iexact=email)
        .exclude(pk=u.pk if u else None)
        .exists()
    )
    imported = "hydroshare-imported" in c.get("roles", [])
    if u:
        require(u.is_active and not u.is_staff and not u.is_superuser)
        require(
            (
                imported
                and u.has_usable_password()
                and (verified or c["sub"] == legacy_subject(u))
            )
            or secrets.compare_digest(u.password, tag)
        )
        return u
    require(not imported and not User.objects.filter(password=tag).exists())
    return User.objects.create(
        username=name,
        password=tag,
        email=email if verified else "",
        first_name=c.get("given_name", "")[:30],
        last_name=c.get("family_name", "")[:30],
    )


def session_user(request):
    key = request.cookies.get("river_session", "")
    data = cache.get("login:" + key) if key else None
    if not data:
        return local_user("visitor")
    user = User.objects.filter(
        pk=json.loads(data)["uid"], is_active=True, is_superuser=False, is_staff=False
    ).first()
    return user or local_user("visitor")


@router.get("/login")
def login(request: Request, next: str = "/"):
    require(str(request.base_url).rstrip("/") == ORIGIN)
    if not re.fullmatch(
        r"/(?:my-resources/|collaborate/|resource-v2/[a-f0-9]{32})?", next
    ):
        next = "/"
    state, nonce, verifier, browser = [secrets.token_urlsafe(40) for _ in range(4)]
    cache.setex("state:" + state, 600, json.dumps([nonce, verifier, browser, next]))
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    response = RedirectResponse(
        PUBLIC
        + "auth?"
        + urlencode(
            dict(
                response_type="code",
                client_id=CLIENT,
                redirect_uri=CALLBACK,
                scope="openid profile email",
                state=state,
                nonce=nonce,
                code_challenge=challenge,
                code_challenge_method="S256",
            )
        )
    )
    response.set_cookie(
        "river_flow",
        browser,
        max_age=600,
        secure=SECURE,
        httponly=True,
        samesite="lax",
        path="/api/oidc",
    )
    return response


@router.get("/callback")
def callback(request: Request, state: str, code: str):
    require(re.fullmatch(r"[a-zA-Z0-9_-]{54}", state))
    saved = cache.getdel("state:" + state)
    require(saved and str(request.base_url).rstrip("/") == ORIGIN)
    nonce, verifier, browser, destination = json.loads(saved)
    require(secrets.compare_digest(browser, request.cookies.get("river_flow", "")))
    token = httpx.post(
        INTERNAL + "token",
        data=dict(
            grant_type="authorization_code",
            code=code,
            client_id=CLIENT,
            client_secret=os.environ["KC_SECRET"],
            redirect_uri=CALLBACK,
            code_verifier=verifier,
        ),
        timeout=12,
    )
    require(token.status_code == 200)
    raw = token.json()["id_token"]
    try:
        claims = jwt.decode(
            raw,
            keys.get_signing_key_from_jwt(raw).key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=CLIENT,
            options={"require": ["sub", "exp", "iat", "nonce"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(403, "Invalid ID token") from None
    require(claims["nonce"] == nonce and claims.get("azp", CLIENT) == CLIENT)
    u = resolve(claims)
    session = secrets.token_urlsafe(40)
    cache.setex("login:" + session, 900, json.dumps({"uid": u.pk, "hint": raw}))
    response = RedirectResponse(destination, 303)
    response.delete_cookie("river_flow", path="/api/oidc")
    response.set_cookie(
        "river_session",
        session,
        max_age=900,
        secure=SECURE,
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/logout")
def logout(request: Request):
    require(request.headers.get("origin") == ORIGIN)
    data = cache.getdel("login:" + request.cookies.get("river_session", ""))
    response = RedirectResponse(
        (
            PUBLIC
            + "logout?"
            + urlencode(
                dict(
                    client_id=CLIENT,
                    id_token_hint=json.loads(data)["hint"],
                    post_logout_redirect_uri=ORIGIN + "/",
                )
            )
            if data
            else "/"
        ),
        303,
    )
    response.delete_cookie("river_session")
    return response
