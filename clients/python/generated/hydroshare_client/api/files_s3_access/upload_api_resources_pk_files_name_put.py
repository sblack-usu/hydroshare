from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...types import File, Response


def _get_kwargs(
    pk: str,
    name: str,
    *,
    body: File,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": f"/api/resources/{pk}/files/{name}",
    }

    _kwargs["content"] = body.payload

    headers["Content-Type"] = "application/octet-stream"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Problem | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

    if response.status_code == 400:
        response_400 = Problem.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 412:
        response_412 = Problem.from_dict(response.json())

        return response_412

    if response.status_code == 413:
        response_413 = Problem.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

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
    body: File,
) -> Response[Any | Problem]:
    """Upload a new file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Supply 1 byte to 10 MiB. The wrapper applies If-None-Match * to prevent replacement.

    Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        body (File):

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
    body: File,
) -> Any | Problem | None:
    """Upload a new file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Supply 1 byte to 10 MiB. The wrapper applies If-None-Match * to prevent replacement.

    Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        body (File):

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
    ).parsed


async def asyncio_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: File,
) -> Response[Any | Problem]:
    """Upload a new file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Supply 1 byte to 10 MiB. The wrapper applies If-None-Match * to prevent replacement.

    Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        body (File):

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
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: File,
) -> Any | Problem | None:
    """Upload a new file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Supply 1 byte to 10 MiB. The wrapper applies If-None-Match * to prevent replacement.

    Create a file once. Maximum 10 MiB. Extraction follows the accepted S3 event.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        body (File):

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
        )
    ).parsed
