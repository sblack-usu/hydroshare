"""Vue host and small adapter for the existing Discover wire format."""

from secrets import compare_digest
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from settings import resources, secret, beta_rid
import beta_access
from storage import routes

db = MongoClient("mongodb://atlas:27017/?directConnection=true", serverSelectionTimeoutMS=3000).pilot
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


def owner(request: Request, credentials=Depends(HTTPBasic(auto_error=False))):
    if beta_rid:
        beta_access.check(request)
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


@app.get("/")
@app.get("/resource-v2/{resource_id}")
def vue(user=Depends(owner)):
    return FileResponse("/vue/index.html")


@app.get("/api/resources/{rid}")
def resource(rid: str, request: Request, user=Depends(owner)):
    if resources.get(rid) != user:
        raise HTTPException(404)
    row = db.discovery.find_one({"_id": rid, "zone": user})
    if not row and user == "overlay":
        record = request.state.beta[2]
        return {
            "name": record.get("resource_title") or record.get("title") or "Beta resource",
            "creativeWorkStatus": {"name": "Private"},
            "creator": [],
            "hasPart": [],
            "keywords": [],
        }
    if not row:
        raise HTTPException(404)
    return row["document"][0]


@app.get("/hsapi/discovery-atlas/content-types")
def types(user=Depends(owner)):
    return db.discovery.distinct("content_types", scope_for(user))


def scope_for(user):
    return {"zone": user, "_id": {"$in": [rid for rid, owner in resources.items() if owner == user]}}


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
    offset = int(paginationToken) if paginationToken.isdecimal() else (pageNumber - 1) * pageSize
    scope = scope_for(user)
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
                    "text": {"query": term, "path": ["name", "description", "keywords", "content_types"]},
                }
            }
        )
    pipeline.extend([{"$match": scope}, {"$sort": {"_id": 1}}, {"$skip": offset}, {"$limit": pageSize}])
    try:
        rows = list(db.discovery.aggregate(pipeline, maxTimeMS=5000))
    except PyMongoError:
        raise HTTPException(503, "Index unavailable") from None
    if operation != "search":
        return [dict(row["document"][0], highlights=[]) for row in rows]
    return [
        {"_id": row["_id"], "document": row["document"], "paginationToken": str(i), "highlights": []}
        for i, row in enumerate(rows, offset + 1)
    ]


app.include_router(beta_access.router)
app.include_router(routes(owner, db))
app.mount("/", StaticFiles(directory="/vue"))
