from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.effective_permission import EffectivePermission
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    pk: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/permission",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EffectivePermission | Problem | None:
    if response.status_code == 200:
        response_200 = EffectivePermission.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EffectivePermission | Problem]:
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
) -> Response[EffectivePermission | Problem]:
    """Resolve my effective resource role

     Public. Unknown or inaccessible IDs return none. Pending publication may still prevent writes.

    Effective privilege for this request including public read access.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EffectivePermission | Problem]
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
) -> EffectivePermission | Problem | None:
    """Resolve my effective resource role

     Public. Unknown or inaccessible IDs return none. Pending publication may still prevent writes.

    Effective privilege for this request including public read access.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EffectivePermission | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Response[EffectivePermission | Problem]:
    """Resolve my effective resource role

     Public. Unknown or inaccessible IDs return none. Pending publication may still prevent writes.

    Effective privilege for this request including public read access.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EffectivePermission | Problem]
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
) -> EffectivePermission | Problem | None:
    """Resolve my effective resource role

     Public. Unknown or inaccessible IDs return none. Pending publication may still prevent writes.

    Effective privilege for this request including public read access.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EffectivePermission | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
        )
    ).parsed
