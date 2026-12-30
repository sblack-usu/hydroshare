from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.raster_edits import RasterEdits
from ...types import Response


def _get_kwargs(
    pk: str,
    name: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/file-metadata-overrides/{name}",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Problem | RasterEdits | None:
    if response.status_code == 200:
        response_200 = RasterEdits.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Problem.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Problem.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Problem | RasterEdits]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem | RasterEdits]:
    r"""Read authored GeoTIFF overrides

     Scientific only. Requires current editor or owner rights.

    Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem | RasterEdits]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | RasterEdits | None:
    r"""Read authored GeoTIFF overrides

     Scientific only. Requires current editor or owner rights.

    Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem | RasterEdits
    """

    return sync_detailed(
        pk=pk,
        name=name,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem | RasterEdits]:
    r"""Read authored GeoTIFF overrides

     Scientific only. Requires current editor or owner rights.

    Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem | RasterEdits]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | RasterEdits | None:
    r"""Read authored GeoTIFF overrides

     Scientific only. Requires current editor or owner rights.

    Read only the authored override document. A stored reset returns 200 with {} and an ETag.

    For effective file metadata, GET /api/resources/{pk}/metadata and select the relative path,
    for example `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.
    A missing override object (S3 NoSuchKey) returns 204. A missing dataset or extracted
    GeoTIFF, or a disabled GeoTIFF profile, returns 404.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem | RasterEdits
    """

    return (
        await asyncio_detailed(
            pk=pk,
            name=name,
            client=client,
        )
    ).parsed
