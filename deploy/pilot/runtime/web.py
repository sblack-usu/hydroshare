"""Vue host and small adapter for the existing Discover wire format."""

from secrets import compare_digest
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from settings import (
    resources,
    secret,
    beta,
    zone_for,
    owner_for,
    creation_zones,
    default_zone,
)
import beta_access
from storage import routes

db = MongoClient(
    "mongodb://atlas:27017/?directConnection=true", serverSelectionTimeoutMS=3000
).pilot
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


def owner(request: Request, credentials=Depends(HTTPBasic(auto_error=False))):
    if beta:
        beta_access.session(request)
        rid = request.path_params.get("rid")
        if rid is not None and zone_for(rid) not in creation_zones:
            beta_access.check(request, rid)
        return "overlay"
    if not credentials:
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})
    name = credentials.username
    if (
        name == "overlay"
        or name not in resources.values()
        or not compare_digest(credentials.password.encode(), secret(name).encode())
    ):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})
    return name


@app.middleware("http")
async def privacy(request, call_next):
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self' data: blob:; script-src 'self' 'unsafe-eval'; "
        "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    )
    return response


@app.get("/api/my-resources")
def mine(
    request: Request,
    page: int = 1,
    term: str = "",
    local: bool = False,
    user=Depends(owner),
):
    if local or not beta:
        import re

        if not 1 <= page <= 100000 or len(term) > 256:
            raise HTTPException(400)
        query = local_scope(user)
        if term.strip():
            query["name"] = {"$regex": re.escape(term.strip()), "$options": "i"}
        rows = list(
            db.discovery.find(query, {"name": 1, "zone": 1})
            .sort("_id", 1)
            .skip((page - 1) * 10)
            .limit(11)
        )
        return {
            "rows": [
                {"id": r["_id"], "title": r["name"], "zone": r["zone"]}
                for r in rows[:10]
            ],
            "more": len(rows) > 10,
        }
    result = beta_access.mine(request, page, term)
    ids = [item["id"] for item in result["rows"]]
    registered = {
        r["_id"]: r
        for r in db.discovery.find(
            {"zone": "overlay", "_id": {"$in": ids}}, {"processing": 1, "name": 1}
        )
    }
    for row in result["rows"]:
        indexed = registered.get(row["id"])
        row["registered"] = bool(indexed)
        if indexed and row["eligible"]:
            row.update(processing=indexed.get("processing"), title=indexed["name"])
    return result


@app.get("/api/session")
def status(user=Depends(owner)):
    return {"hydroshare": beta, "creationZone": default_zone}


@app.get("/")
@app.get("/my-resources")
@app.get("/sign-in")
@app.get("/resource-v2/{resource_id}")
def vue(request: Request, credentials=Depends(HTTPBasic(auto_error=False))):
    if beta and request.url.path != "/sign-in":
        try:
            beta_access.session(request)
        except HTTPException:
            from fastapi.responses import RedirectResponse

            return RedirectResponse("/sign-in", 303)
    if not beta:
        owner(request, credentials)
    return FileResponse("/vue/index.html")


@app.get("/api/resources/{rid}")
def resource(rid: str, request: Request, user=Depends(owner)):
    if owner_for(rid) != user:
        raise HTTPException(404)
    zone = zone_for(rid)
    row = db.discovery.find_one({"_id": rid, "zone": zone})
    if zone == "overlay":
        if not request.state.editable:
            row = None
        document = row["document"][0] if row else beta_access.preview(request, rid)
        return dict(
            document,
            pilotEditable=request.state.editable,
            pilotRegistered=bool(row),
            processing=row.get("processing") if row else None,
        )
    if not row:
        raise HTTPException(404)
    if zone in creation_zones:
        return dict(row["document"][0], pilotZone=zone)
    return row["document"][0]


@app.get("/hsapi/discovery-atlas/content-types")
def types(request: Request, user=Depends(owner)):
    return db.discovery.distinct("content_types", scope_for(user, request))


def local_scope(user):
    return {"zone": {"$in": sorted(creation_zones)}, "owner": user}


def scope_for(user, request):
    if user == "overlay":
        ids = db.discovery.distinct("_id", {"zone": "overlay"})
        visible = beta_access.visible(request, ids) if ids else []
    else:
        visible = [rid for rid, principal in resources.items() if principal == user]
    return {"$or": [local_scope(user), {"zone": user, "_id": {"$in": visible}}]}


@app.get("/hsapi/discovery-atlas/{operation}")
def discover(
    operation: str,
    request: Request,
    user=Depends(owner),
    term: str = "",
    pageSize: int = 20,
    pageNumber: int = 1,
    paginationToken: str = "",
):
    if operation not in ("search", "typeahead", "typeahead_creator"):
        raise HTTPException(404)
    if not 1 <= pageSize <= 100 or pageNumber < 1 or len(term) > 256:
        raise HTTPException(400)
    offset = (
        int(paginationToken)
        if paginationToken.isdecimal()
        else (pageNumber - 1) * pageSize
    )
    scope = scope_for(user, request)
    for name, field in (
        ("keyword", "keywords"),
        ("contentType", "content_types"),
        ("creativeWorkStatus", "document.creativeWorkStatus.name"),
        ("creatorName", "document.creator.name"),
    ):
        values = request.query_params.getlist(name)
        if values:
            scope[field] = {"$in": values}
    pipeline = []
    if term.strip():
        pipeline.append(
            {
                "$search": {
                    "index": "fuzzy_search",
                    "text": {
                        "query": term,
                        "path": ["name", "description", "keywords", "content_types"],
                    },
                }
            }
        )
    pipeline.extend(
        [
            {"$match": scope},
            {"$sort": {"_id": 1}},
            {"$skip": offset},
            {"$limit": pageSize},
        ]
    )
    try:
        rows = list(db.discovery.aggregate(pipeline, maxTimeMS=5000))
    except PyMongoError:
        raise HTTPException(503, "Index unavailable") from None
    if operation != "search":
        return [dict(row["document"][0], highlights=[]) for row in rows]
    return [
        {
            "_id": row["_id"],
            "document": row["document"],
            "paginationToken": str(i),
            "highlights": [],
        }
        for i, row in enumerate(rows, offset + 1)
    ]


app.include_router(beta_access.router)
app.include_router(routes(owner, db))
app.mount("/", StaticFiles(directory="/vue"))
