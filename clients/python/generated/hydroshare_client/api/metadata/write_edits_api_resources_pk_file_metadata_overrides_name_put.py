from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.raster_edits import RasterEdits
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    name: str,
    *,
    body: RasterEdits,
    x_file_identity: None | str | Unset = UNSET,
    if_match: None | str | Unset = UNSET,
    if_none_match: None | str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_file_identity, Unset):
        headers["x-file-identity"] = x_file_identity

    if not isinstance(if_match, Unset):
        headers["if-match"] = if_match

    if not isinstance(if_none_match, Unset):
        headers["if-none-match"] = if_none_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": f"/api/resources/{pk}/file-metadata-overrides/{name}",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Problem | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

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

    if response.status_code == 412:
        response_412 = Problem.from_dict(response.json())

        return response_412

    if response.status_code == 413:
        response_413 = Problem.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if response.status_code == 428:
        response_428 = Problem.from_dict(response.json())

        return response_428

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Problem]:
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
    body: RasterEdits,
    x_file_identity: None | str | Unset = UNSET,
    if_match: None | str | Unset = UNSET,
    if_none_match: None | str | Unset = UNSET,
) -> Response[Any | Problem]:
    """Set or reset GeoTIFF overrides

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Scientific only. An empty object resets all overrides. Use clear for optional inherited
    values.

    Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        x_file_identity (None | str | Unset):
        if_match (None | str | Unset):
        if_none_match (None | str | Unset):
        body (RasterEdits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        body=body,
        x_file_identity=x_file_identity,
        if_match=if_match,
        if_none_match=if_none_match,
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
    body: RasterEdits,
    x_file_identity: None | str | Unset = UNSET,
    if_match: None | str | Unset = UNSET,
    if_none_match: None | str | Unset = UNSET,
) -> Any | Problem | None:
    """Set or reset GeoTIFF overrides

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Scientific only. An empty object resets all overrides. Use clear for optional inherited
    values.

    Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        x_file_identity (None | str | Unset):
        if_match (None | str | Unset):
        if_none_match (None | str | Unset):
        body (RasterEdits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return sync_detailed(
        pk=pk,
        name=name,
        client=client,
        body=body,
        x_file_identity=x_file_identity,
        if_match=if_match,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: RasterEdits,
    x_file_identity: None | str | Unset = UNSET,
    if_match: None | str | Unset = UNSET,
    if_none_match: None | str | Unset = UNSET,
) -> Response[Any | Problem]:
    """Set or reset GeoTIFF overrides

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Scientific only. An empty object resets all overrides. Use clear for optional inherited
    values.

    Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        x_file_identity (None | str | Unset):
        if_match (None | str | Unset):
        if_none_match (None | str | Unset):
        body (RasterEdits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        body=body,
        x_file_identity=x_file_identity,
        if_match=if_match,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: RasterEdits,
    x_file_identity: None | str | Unset = UNSET,
    if_match: None | str | Unset = UNSET,
    if_none_match: None | str | Unset = UNSET,
) -> Any | Problem | None:
    """Set or reset GeoTIFF overrides

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Scientific only. An empty object resets all overrides. Use clear for optional inherited
    values.

    Create with If-None-Match * or replace with If-Match. Omit a field to inherit it again.

    Supply X-File-Identity from the selected file to detect path reuse.
    Only descriptive values can be written. The S3 event triggers an asynchronous generation.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        x_file_identity (None | str | Unset):
        if_match (None | str | Unset):
        if_none_match (None | str | Unset):
        body (RasterEdits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            name=name,
            client=client,
            body=body,
            x_file_identity=x_file_identity,
            if_match=if_match,
            if_none_match=if_none_match,
        )
    ).parsed
