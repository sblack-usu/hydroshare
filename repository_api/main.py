"""Standalone FastAPI application and UI entry point."""

import os
from fastapi import FastAPI, Request, Response
from fastapi.staticfiles import StaticFiles

from repository_api import contracts
from repository_api.routers import (
    access,
    discovery,
    files,
    groups,
    identity,
    inventory,
    publication,
    resources,
    workspace,
)

app = FastAPI(title="HydroShare standalone repository", docs_url=None, redoc_url=None)
contracts.install(app)
if os.getenv("KC_SECRET"):
    from repository_api.routers.oidc import router

    app.include_router(router)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method in ("POST", "PUT", "DELETE"):
        if request.headers.get("origin", str(request.base_url).rstrip("/")) != str(
            request.base_url
        ).rstrip("/"):
            return Response(status_code=403)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


for module in (
    identity,
    inventory,
    resources,
    files,
    access,
    publication,
    discovery,
    workspace,
    groups,
):
    app.include_router(module.router)


app.openapi = lambda: contracts.contract(app)
app.mount("/", StaticFiles(directory="/vue", html=True))
