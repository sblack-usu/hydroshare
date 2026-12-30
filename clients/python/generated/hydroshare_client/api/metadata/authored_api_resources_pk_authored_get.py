from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.core_metadata_edit import CoreMetadataEdit
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    pk: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/authored",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CoreMetadataEdit | Problem | None:
    if response.status_code == 200:
        response_200 = CoreMetadataEdit.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Problem.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CoreMetadataEdit | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Response[CoreMetadataEdit | Problem]:
    """Read authored resource fields

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the quoted ETag for replacement.

    Read editable fields and the quoted ETag required by PUT.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CoreMetadataEdit | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> CoreMetadataEdit | Problem | None:
    """Read authored resource fields

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the quoted ETag for replacement.

    Read editable fields and the quoted ETag required by PUT.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CoreMetadataEdit | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Response[CoreMetadataEdit | Problem]:
    """Read authored resource fields

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the quoted ETag for replacement.

    Read editable fields and the quoted ETag required by PUT.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CoreMetadataEdit | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> CoreMetadataEdit | Problem | None:
    """Read authored resource fields

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the quoted ETag for replacement.

    Read editable fields and the quoted ETag required by PUT.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CoreMetadataEdit | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
        )
    ).parsed
