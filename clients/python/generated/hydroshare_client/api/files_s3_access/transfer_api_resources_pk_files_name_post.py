from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.transfer import Transfer
from ...models.transferred import Transferred
from ...types import Response


def _get_kwargs(
    pk: str,
    name: str,
    *,
    body: Transfer,
    if_match: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["if-match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": f"/api/resources/{pk}/files/{name}",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Problem | Transferred | None:
    if response.status_code == 202:
        response_202 = Transferred.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = Problem.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Problem.from_dict(response.json())

        return response_409

    if response.status_code == 412:
        response_412 = Problem.from_dict(response.json())

        return response_412

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Problem | Transferred]:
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
    body: Transfer,
    if_match: str,
) -> Response[Problem | Transferred]:
    """Copy, move or rename a file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. A trusted move copies matching authored metadata and preserves independent destination
    edits.

    Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        if_match (str):
        body (Transfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Transferred]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        body=body,
        if_match=if_match,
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
    body: Transfer,
    if_match: str,
) -> Problem | Transferred | None:
    """Copy, move or rename a file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. A trusted move copies matching authored metadata and preserves independent destination
    edits.

    Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        if_match (str):
        body (Transfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Transferred
    """

    return sync_detailed(
        pk=pk,
        name=name,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: Transfer,
    if_match: str,
) -> Response[Problem | Transferred]:
    """Copy, move or rename a file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. A trusted move copies matching authored metadata and preserves independent destination
    edits.

    Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        if_match (str):
        body (Transfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Transferred]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    body: Transfer,
    if_match: str,
) -> Problem | Transferred | None:
    """Copy, move or rename a file

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. A trusted move copies matching authored metadata and preserves independent destination
    edits.

    Copy or move within the same resource using conditional reads and writes through the signed proxy.

    The destination must be new. Existing destination metadata wins. A move deletes its source
    only after copying successfully. Operations are not atomic. Refresh after a partial failure.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        if_match (str):
        body (Transfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Transferred
    """

    return (
        await asyncio_detailed(
            pk=pk,
            name=name,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
