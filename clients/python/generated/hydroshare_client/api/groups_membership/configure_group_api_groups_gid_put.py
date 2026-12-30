from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.detail import Detail
from ...models.problem import Problem
from ...models.settings import Settings
from ...types import Response


def _get_kwargs(
    gid: int,
    *,
    body: Settings,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": f"/api/groups/{gid}",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Detail | Problem | None:
    if response.status_code == 200:
        response_200 = Detail.from_dict(response.json())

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
    body: Settings,
) -> Response[Detail | Problem]:
    """Edit group privacy and enrollment

     Owner only. Resource grants are independent.

    Replace group settings. Making a group private closes pending applications and disables automatic
    joins.

    Args:
        gid (int):
        body (Settings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Detail | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    gid: int,
    *,
    client: AuthenticatedClient,
    body: Settings,
) -> Detail | Problem | None:
    """Edit group privacy and enrollment

     Owner only. Resource grants are independent.

    Replace group settings. Making a group private closes pending applications and disables automatic
    joins.

    Args:
        gid (int):
        body (Settings):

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
        body=body,
    ).parsed


async def asyncio_detailed(
    gid: int,
    *,
    client: AuthenticatedClient,
    body: Settings,
) -> Response[Detail | Problem]:
    """Edit group privacy and enrollment

     Owner only. Resource grants are independent.

    Replace group settings. Making a group private closes pending applications and disables automatic
    joins.

    Args:
        gid (int):
        body (Settings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Detail | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    gid: int,
    *,
    client: AuthenticatedClient,
    body: Settings,
) -> Detail | Problem | None:
    """Edit group privacy and enrollment

     Owner only. Resource grants are independent.

    Replace group settings. Making a group private closes pending applications and disables automatic
    joins.

    Args:
        gid (int):
        body (Settings):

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
            body=body,
        )
    ).parsed
