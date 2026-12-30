from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.detail import Detail
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    gid: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/groups/{gid}",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Detail | Problem | None:
    if response.status_code == 200:
        response_200 = Detail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Detail | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    gid: int,
    *,
    client: AuthenticatedClient,
) -> Response[Detail | Problem]:
    """View group details

     Requires a signed-in local user. Public rosters are visible to local users.

    Only members see nonpublic rosters. Only owners see all pending requests.

    Args:
        gid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Detail | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    gid: int,
    *,
    client: AuthenticatedClient,
) -> Detail | Problem | None:
    """View group details

     Requires a signed-in local user. Public rosters are visible to local users.

    Only members see nonpublic rosters. Only owners see all pending requests.

    Args:
        gid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Detail | Problem
    """

    return sync_detailed(
        gid=gid,
        client=client,
    ).parsed


async def asyncio_detailed(
    gid: int,
    *,
    client: AuthenticatedClient,
) -> Response[Detail | Problem]:
    """View group details

     Requires a signed-in local user. Public rosters are visible to local users.

    Only members see nonpublic rosters. Only owners see all pending requests.

    Args:
        gid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Detail | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    gid: int,
    *,
    client: AuthenticatedClient,
) -> Detail | Problem | None:
    """View group details

     Requires a signed-in local user. Public rosters are visible to local users.

    Only members see nonpublic rosters. Only owners see all pending requests.

    Args:
        gid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Detail | Problem
    """

    return (
        await asyncio_detailed(
            gid=gid,
            client=client,
        )
    ).parsed
