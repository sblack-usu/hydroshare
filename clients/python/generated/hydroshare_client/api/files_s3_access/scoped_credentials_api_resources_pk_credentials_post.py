from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.scoped_key import ScopedKey
from ...types import Response


def _get_kwargs(
    pk: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": f"/api/resources/{pk}/credentials",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Problem | ScopedKey | None:
    if response.status_code == 200:
        response_200 = ScopedKey.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Problem | ScopedKey]:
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
) -> Response[Problem | ScopedKey]:
    """Issue temporary scoped S3 credentials

     Requires a signed-in local user. A reader can request a key. Use path-style SigV4, us-east-1. Never
    log or share the returned secret.

    15-minute SigV4 key for this resource. Proxy checks current privileges on every request.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | ScopedKey]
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
) -> Problem | ScopedKey | None:
    """Issue temporary scoped S3 credentials

     Requires a signed-in local user. A reader can request a key. Use path-style SigV4, us-east-1. Never
    log or share the returned secret.

    15-minute SigV4 key for this resource. Proxy checks current privileges on every request.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | ScopedKey
    """

    return sync_detailed(
        pk=pk,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Response[Problem | ScopedKey]:
    """Issue temporary scoped S3 credentials

     Requires a signed-in local user. A reader can request a key. Use path-style SigV4, us-east-1. Never
    log or share the returned secret.

    15-minute SigV4 key for this resource. Proxy checks current privileges on every request.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | ScopedKey]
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
) -> Problem | ScopedKey | None:
    """Issue temporary scoped S3 credentials

     Requires a signed-in local user. A reader can request a key. Use path-style SigV4, us-east-1. Never
    log or share the returned secret.

    15-minute SigV4 key for this resource. Proxy checks current privileges on every request.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | ScopedKey
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
        )
    ).parsed
