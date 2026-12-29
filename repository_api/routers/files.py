import re

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Response

from repository_api.dependencies import (
    ETAG,
    current,
    current_sidecar,
    file_key,
    member,
    storage,
)
from repository_api.models.files import RasterEdits, scope, sidecar
from repository_api.snapshots import Snapshot
from repository_api.models.transfers import Transfer, Transferred
from repository_api.settings import (
    ENABLED,
    RID,
)

router = APIRouter()

FILE_EDIT = "/api/resources/{pk}/file-metadata-overrides/{name:path}"


def raster_key(pk, name, user, expected=None):
    file_key(name)
    if "GeoTIFF" not in ENABLED:
        raise HTTPException(404, "GeoTIFF disabled")
    part = Snapshot(user, pk).part(name)
    if "subjectOf" not in part:
        raise HTTPException(404, "No extracted GeoTIFF")
    if expected and part.get("hs:fileIdentity", "legacy") != expected:
        raise HTTPException(409, "File identity changed. Reload before editing.")
    return current_sidecar(user, pk, part)


@router.get(
    FILE_EDIT,
    response_model=RasterEdits,
    responses={
        200: ETAG,
        204: {
            "description": "No authored overrides yet. No ETag. Create with If-None-Match: *."
        },
    },
)
def read_edits(pk: str, name: str, user=Depends(current)):
    """Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === "logan1.tif")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.
    """
    key = raster_key(pk, name, user)
    try:
        return storage(user, pk, key)
    except HTTPException as exc:
        if exc.status_code == 404 and exc.detail == "NoSuchKey":
            return Response(status_code=204, headers={"Cache-Control": "no-store"})
        raise


@router.put(
    FILE_EDIT,
    status_code=202,
    responses={202: ETAG, 412: {"description": "Reload stale overrides"}},
)
def write_edits(
    pk: str,
    name: str,
    metadata: RasterEdits,
    x_file_identity: str | None = Header(None, pattern=r"^(legacy|[a-f0-9]{32})$"),
    if_match: str | None = Header(None, pattern='^"[0-9a-f]{32}"$'),
    if_none_match: str | None = Header(None, pattern=r"^\*$"),
    user=Depends(current),
):
    """Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.
    """
    if bool(if_match) == bool(if_none_match):
        raise HTTPException(428, "Use exactly one conditional header")
    return storage(
        user,
        pk,
        raster_key(pk, name, user, x_file_identity),
        metadata.model_dump_json(exclude_unset=True).encode(),
        if_match,
    )


@router.get("/api/resources/{pk}/generations/{generation}")
def manifest(pk: str, generation: str, name: str | None = None, user=Depends(current)):
    """Protected immutable generation detail. The S3 proxy checks current editor or owner access."""
    if not re.fullmatch(RID, generation):
        raise HTTPException(404)
    return Snapshot(user, pk, generation, protected=True).detail_response(name)


@router.put("/api/resources/{pk}/files/{name:path}", status_code=202)
def upload(
    pk: str,
    name: str,
    data: bytes = Body(media_type="application/octet-stream"),
    user=Depends(member),
):
    """Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event."""
    return storage(user, pk, file_key(name), data)


@router.get("/api/resources/{pk}/files/{name:path}")
def download(pk: str, name: str, identity: str | None = None, user=Depends(current)):
    result = storage(user, pk, file_key(name))
    if identity and result.headers.get("X-File-Identity", "legacy") != identity:
        raise HTTPException(409, "Historical bytes unavailable")
    result.headers["Content-Disposition"] = "attachment"
    return result


def matched_file(user, pk, name, etag):
    file = storage(user, pk, file_key(name))
    if file.headers["etag"] != etag:
        raise HTTPException(412, "File changed. Refresh the browser.")
    return file


@router.delete("/api/resources/{pk}/files/{name:path}", status_code=202)
def remove_file(
    pk: str,
    name: str,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Delete the matching file. Generated metadata is removed asynchronously. Authored history is retained."""
    matched_file(user, pk, name, if_match)
    return storage(user, pk, file_key(name), match=if_match, delete=True)


@router.post(
    "/api/resources/{pk}/files/{name:path}", status_code=202, response_model=Transferred
)
def transfer(
    pk: str,
    name: str,
    operation: Transfer,
    if_match: str = Header(pattern='^"[0-9a-f]{32}"$'),
    user=Depends(member),
):
    """Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.
    """
    dest = operation.destination
    key = file_key(dest)
    source = matched_file(user, pk, name, if_match)
    meta = None
    if "GeoTIFF" in ENABLED and name.lower().endswith((".tif", ".tiff")):
        try:
            meta = storage(
                user, pk, sidecar(scope(name), source.headers.get("X-File-Identity"))
            )
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
    created = storage(user, pk, key, source.body)
    status = "absent"
    if meta is not None:
        try:
            identity = created.headers.get("X-File-Identity")
            if not identity:
                raise HTTPException(
                    409, "Destination identity unavailable. Both files retained."
                )
            storage(user, pk, sidecar(scope(dest), identity), meta.body)
            status = "copied"
        except HTTPException as exc:
            if exc.status_code != 412:
                raise
            status = "preserved"
    if operation.action == "move":
        if (
            meta is not None
            and storage(
                user, pk, sidecar(scope(name), source.headers.get("X-File-Identity"))
            ).headers["etag"]
            != meta.headers["etag"]
        ):
            raise HTTPException(409, "Source metadata changed. Both files retained.")
        storage(user, pk, file_key(name), match=if_match, delete=True)
    return {"destination": dest, "etag": created.headers["etag"], "metadata": status}
