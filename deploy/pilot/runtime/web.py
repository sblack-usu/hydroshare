"""Read-only Vue host and small adapter for the existing Discover wire format."""

from secrets import compare_digest
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from settings import resources, secret

db = MongoClient("mongodb://atlas:27017/?directConnection=true", serverSelectionTimeoutMS=3000).pilot
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def owner(credentials=Depends(HTTPBasic())):
    name = credentials.username
    if name not in resources.values() or not compare_digest(
        credentials.password.encode(), secret(name).encode()
    ):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})
    return name


@app.middleware("http")
async def privacy(request, call_next):
    response = await call_next(request)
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
def resource(rid: str, user=Depends(owner)):
    if resources.get(rid) != user:
        raise HTTPException(404)
    row = db.discovery.find_one({"_id": rid, "zone": user})
    if not row:
        raise HTTPException(404)
    return row["document"][0]


@app.get("/hsapi/discovery-atlas/content-types")
def types(user=Depends(owner)):
    return db.discovery.distinct("content_types", {"zone": user})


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
    scope = {"zone": user, "_id": {"$in": [rid for rid, owner in resources.items() if owner == user]}}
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


app.mount("/", StaticFiles(directory="/vue"))
