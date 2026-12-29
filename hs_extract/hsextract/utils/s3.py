"""Standalone subset of the HydroShare S3 manifest builder."""

import mimetypes
import os
from hs_cloudnative_schemas.schema.base import MediaObject


def _build_media_object(
    bucket: str, key: str, size_bytes: int, checksum: str, public_endpoint_url: str
) -> dict:
    """Build a serializable MediaObject payload for a single S3 object."""
    mime_type = mimetypes.guess_type(key)[0]
    _, extension = os.path.splitext(key)
    _, name = os.path.split(key)
    media_object = MediaObject(
        contentUrl=f"{public_endpoint_url}/{bucket}/{key}",
        name=name,
        sha256=str(checksum),
        contentSize=f"{size_bytes / 1000.00} KB",
        encodingFormat=mime_type if mime_type else extension,
    )
    return media_object.model_dump(exclude_none=True, by_alias=True)
