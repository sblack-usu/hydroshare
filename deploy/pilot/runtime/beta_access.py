"""Opt-in, single-process, owner-scoped beta mode."""

import time
from pathlib import Path
from urllib.parse import unquote, urlsplit
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse
from beta_login import Provider, settings, CALLBACK, random_id, require
from settings import beta, zones, zone_for
from my_resources import listing
from concurrent.futures import ThreadPoolExecutor
from secrets import compare_digest

router = APIRouter()
pending = {}
sessions = {}


def provider():
    if not beta:
        raise HTTPException(404)
    return Provider(*settings(Path("/run/pilot/credentials.env")))


@router.get("/auth/login")
def login():
    api = provider()
    now = time.time()
    for cache in (pending, sessions):
        for key, (_, expiry) in list(cache.items()):
            if expiry <= now:
                cache.pop(key, None)
    if len(pending) >= 64:
        raise HTTPException(429)
    state, verifier, binding = random_id(), random_id(), random_id()
    pending[state] = ((verifier, binding), now + 300)
    reply = RedirectResponse(api.login(CALLBACK, state, verifier), 303)
    reply.set_cookie(
        "compose_state",
        binding,
        max_age=300,
        httponly=True,
        samesite="lax",
        path="/auth/callback",
    )
    return reply


@router.get("/auth/callback")
def callback(request: Request, state: str = "", code: str = ""):
    try:
        require(state and code)
        (verifier, binding), expiry = pending.pop(state)
        require(compare_digest(binding, request.cookies.get("compose_state", "")))
        require(expiry > time.time())
        issued = provider().exchange(CALLBACK, code, verifier)
    except Exception:
        raise HTTPException(
            403, "Sign-in failed. Start again at /auth/login."
        ) from None
    key = random_id()
    sessions[key] = issued
    reply = RedirectResponse("/my-resources", 303)
    reply.delete_cookie("compose_state", path="/auth/callback")
    reply.set_cookie("compose_login", key, max_age=900, httponly=True, samesite="lax")
    return reply


@router.post("/auth/logout")
def logout(request: Request):
    sessions.pop(request.cookies.get("compose_login"), None)
    reply = RedirectResponse("/", 303)
    reply.delete_cookie("compose_login")
    return reply


def session(request):
    try:
        token, deadline = sessions[request.cookies.get("compose_login")]
        require(deadline > time.time())
        return provider(), token, deadline
    except Exception:
        raise HTTPException(401, "Sign in to HydroShare again") from None


def owns(api, token, deadline, rid):
    return (
        zone_for(rid) == "overlay"
        and time.time() < deadline
        and api.call("/hsapi2/resource/" + rid + "/permission/json/", token=token)[
            "permission"
        ]
        == "owner"
        and time.time() < deadline
    )


def visible(request, ids):
    api, token, deadline = session(request)
    try:
        with ThreadPoolExecutor(max_workers=6) as pool:
            allowed = list(
                pool.map(lambda rid: visible_overlay(api, token, deadline, rid), ids)
            )
        require(time.time() < deadline)
        return [rid for rid, ok in zip(ids, allowed) if ok]
    except Exception:
        raise HTTPException(503, "Cannot verify beta access") from None


def mine(request: Request, page: int = 1, term: str = ""):
    api, token, deadline = session(request)
    try:
        result = listing(api, token, deadline, page, term.strip(), eligibility=eligible)
        result["rows"] = [r for r in result["rows"] if zone_for(r["id"]) == "overlay"]
        return result
    except Exception:
        raise HTTPException(503, "HydroShare resource listing unavailable") from None


def editable(record, status):
    return status == "private" and all(
        record.get(k) is False
        for k in ("public", "published", "immutable", "discoverable")
    )


def visible_overlay(api, token, deadline, rid):
    if not owns(api, token, deadline, rid):
        return False
    return eligible(api, token, deadline, rid)


def eligible(api, token, deadline, rid):
    status = api.call("/hsapi2/resource/" + rid + "/sharing_status/json/", token=token)[
        "sharing_status"
    ]
    if status != "private":
        return False
    record = api.call("/hsapi/resource/" + rid + "/sysmeta/", token=token)
    return (
        record["resource_id"] == rid
        and editable(record, status)
        and time.time() < deadline
    )


def check(request, rid):
    api, token, deadline = session(request)
    try:
        require(owns(api, token, deadline, rid))
        status = api.call(
            "/hsapi2/resource/" + rid + "/sharing_status/json/", token=token
        )["sharing_status"]
        record = api.call("/hsapi/resource/" + rid + "/sysmeta/", token=token)
        require(record["resource_id"] == rid and time.time() < deadline)
        request.state.beta = (api, token, record, status, deadline)
        request.state.editable = editable(record, status)
        if request.method == "PUT":
            require(request.state.editable)
    except Exception:
        raise HTTPException(
            403, "Owner access or edit permission unavailable"
        ) from None


def preview(request, rid):
    api, token, record, status, deadline = request.state.beta
    base = "/hsapi/resource/" + rid + "/scimeta/"
    try:
        from legacy_convert import convert

        result = convert(
            record,
            api.call(base + "elements/", token=token),
            api.call(base + "custom/", token=token),
            status,
        )
    except Exception:
        result = {
            "name": record.get("resource_title") or "Beta resource",
            "description": record.get("abstract") or "",
            "creator": [{"name": name} for name in record.get("authors", [])],
            "partial": True,
        }
    if time.time() >= deadline:
        raise HTTPException(401)
    result.update(hasPart=[], creativeWorkStatus={"name": status.title()})
    return result


def location(request, rid):
    api, token, record, status, deadline = request.state.beta
    loc = api.call("/hsapi/resource/s3/" + rid + "/", token=token)
    require(
        loc["prefix"].rstrip("/") == rid + "/data/contents"
        and loc["zone"] == "hydroshare"
        and loc["bucket"] == zones["beta"]["bucket_name"]
        and deadline > time.time()
    )
    return loc


def catalog(request, rid):
    api, token, _, _, deadline = request.state.beta
    prefix = "/" + rid + "/data/contents/"
    names = {}
    count = None
    for page in range(1, 101):
        data = api.call(
            "/hsapi/resource/" + rid + "/files/", token=token, params={"page": page}
        )
        if count is None:
            count = int(data["count"])
        require(count == data["count"])
        for item in data["results"]:
            _, sep, name = unquote(
                urlsplit(item["url"]).path, errors="strict"
            ).partition(prefix)
            require(sep and name not in names)
            names[name] = int(item["size"])
        if not data["next"]:
            require(len(names) == count and time.time() < deadline)
            return names
    raise ValueError
