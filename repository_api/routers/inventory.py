from typing import Literal
from fastapi import APIRouter, HTTPException, Depends, Query, Response
from botocore.exceptions import ClientError
from repository_api.dependencies import current
from repository_api.models.files import valid_path
from repository_api.models.inventory import Directory, DirectoryEntry
from repository_api.settings import DATA
from repository_api.snapshots import Snapshot
import json

router = APIRouter()
root = "/api/resources/{pk}"


@router.get(root + "/directory", response_model=Directory)
def directory(
    pk: str,
    folder: str = "",
    cursor: str = "",
    recursive: bool = False,
    limit: int = Query(100, ge=1, le=250),
    user=Depends(current),
):
    """Live authorized S3 directory, including unprocessed files. Cursors are scoped to a prefix, not a snapshot."""
    from repository_api.dependencies import proxy_client

    if folder and not valid_path(folder):
        raise HTTPException(400, "Invalid folder")
    prefix = pk + "/data/contents/"
    try:
        page = proxy_client(user, pk).list_objects_v2(
            Bucket=DATA,
            Prefix=prefix + (folder + "/" if folder else ""),
            **({} if recursive else {"Delimiter": "/"}),
            MaxKeys=limit,
            **({"ContinuationToken": cursor} if cursor else {}),
        )
    except ClientError as exc:
        raise HTTPException(
            exc.response["ResponseMetadata"]["HTTPStatusCode"],
            "Unable to list directory",
        ) from None
    folders = [
        DirectoryEntry(name=r["Prefix"][len(prefix) : -1], folder=True)
        for r in page.get("CommonPrefixes", [])
    ]
    files = [
        DirectoryEntry(
            name=r["Key"][len(prefix) :],
            folder=False,
            size=r["Size"],
            etag=r["ETag"],
        )
        for r in page.get("Contents", [])
    ]
    return Directory(
        items=sorted(folders + files, key=lambda x: x.name + ("/" if x.folder else "")),
        cursor=page.get("NextContinuationToken"),
    )


@router.get(root + "/parts/{name:path}")
def file_record(
    pk: str, name: str, generation: str | None = None, user=Depends(current)
):
    """One effective file and optional typed metadata from one snapshot. Pending files can return 404."""
    snap = Snapshot(user, pk, generation)
    return {**snap.part(name), "hs:generation": snap.doc["hs:generation"]}


@router.get(root + "/inventory/{kind}")
def inventory(
    pk: str,
    kind: Literal["files", "types", "export"],
    generation: str | None = None,
    user=Depends(current),
):
    """Resolve linked manifests or materialize an export. Historical generations require editor access."""
    snap = Snapshot(user, pk, generation)
    return Response(
        json.dumps(snap.graph(kind), ensure_ascii=False, separators=(",", ":")),
        media_type="application/ld+json",
        headers={"Cache-Control": "private, no-store"},
    )


@router.get(root + "/summary")
def summary(pk: str, generation: str | None = None, user=Depends(current)):
    """Read a compact Dataset. Resolve its two inventory links explicitly, retaining the generation."""
    return Snapshot(user, pk, generation).response()
