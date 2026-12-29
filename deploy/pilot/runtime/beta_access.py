"""Opt-in, single-process, single-resource beta mode."""

import time
from pathlib import Path
from urllib.parse import unquote, urlsplit
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse
from beta_login import Provider, settings, CALLBACK, INFO, random_id, require
from settings import beta_rid, zones

router = APIRouter()
pending = {}
sessions = {}


def provider():
    if not beta_rid:
        raise HTTPException(404)
    return Provider(*settings(Path("/run/pilot/oauth/beta.env")))


@router.get("/auth/login")
def login():
    api = provider()
    now = time.time()
    for cache in (pending, sessions):
        for key, (_, expiry) in list(cache.items()):
            if expiry <= now:
                cache.pop(key, None)
    state, verifier = random_id(), random_id()
    pending[state] = (verifier, now + 300)
    reply = RedirectResponse(api.login(CALLBACK, state, verifier), 303)
    reply.set_cookie(
        "compose_state", state, max_age=300, httponly=True, samesite="lax", path="/auth/callback"
    )
    return reply


@router.get("/auth/callback")
def callback(request: Request, state: str = "", code: str = ""):
    try:
        require(state and state == request.cookies.get("compose_state") and code)
        verifier, expiry = pending.pop(state)
        require(expiry > time.time())
        issued = provider().exchange(CALLBACK, code, verifier)
    except Exception:
        raise HTTPException(403, "Sign-in failed. Start again at /auth/login.") from None
    key = random_id()
    sessions[key] = issued
    reply = RedirectResponse("/resource-v2/" + beta_rid, 303)
    reply.delete_cookie("compose_state", path="/auth/callback")
    reply.set_cookie("compose_login", key, max_age=900, httponly=True, samesite="lax")
    return reply


@router.post("/auth/logout")
def logout(request: Request):
    sessions.pop(request.cookies.get("compose_login"), None)
    reply = RedirectResponse("/auth/login", 303)
    reply.delete_cookie("compose_login")
    return reply


def check(request):
    try:
        token, expiry = sessions[request.cookies.get("compose_login")]
        require(expiry > time.time())
        api = provider()
        root = "/hsapi2/resource/" + beta_rid
        require(api.call(INFO, token=token)["username"] == "sblack")
        require(api.call(root + "/permission/json/", token=token)["permission"] == "owner")
        require(api.call(root + "/sharing_status/json/", token=token)["sharing_status"] == "private")
        record = api.call("/hsapi/resource/" + beta_rid + "/sysmeta/", token=token)
        require(
            record["resource_id"] == beta_rid
            and all(record.get(k) is False for k in ("public", "published", "immutable", "discoverable"))
        )
        loc = api.call("/hsapi/resource/s3/" + beta_rid + "/", token=token)
        require(
            loc["prefix"].rstrip("/") == beta_rid + "/data/contents"
            and loc["zone"] == "hydroshare"
            and loc["bucket"] == zones["beta"]["bucket_name"]
            and expiry > time.time()
        )
        request.state.beta = (api, token, record)
    except Exception:
        raise HTTPException(403, "Private beta access unavailable. Sign in at /auth/login.") from None


def catalog(request):
    api, token, _ = request.state.beta
    prefix = "/" + beta_rid + "/data/contents/"
    names = {}
    count = None
    for page in range(1, 101):
        data = api.call("/hsapi/resource/" + beta_rid + "/files/", token=token, params={"page": page})
        if count is None:
            count = int(data["count"])
        require(count == data["count"])
        for item in data["results"]:
            _, sep, name = unquote(urlsplit(item["url"]).path, errors="strict").partition(prefix)
            require(sep and name not in names)
            names[name] = int(item["size"])
        if not data["next"]:
            require(len(names) == count)
            return names
    raise ValueError
