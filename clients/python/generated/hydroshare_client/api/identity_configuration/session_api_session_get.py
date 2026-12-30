from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.local_session import LocalSession
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    require: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["require"] = require

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/session",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> LocalSession | Problem | None:
    if response.status_code == 200:
        response_200 = LocalSession.from_dict(response.json())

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
) -> Response[LocalSession | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    require: bool | Unset = False,
) -> Response[LocalSession | Problem]:
    """Check identity or request sign-in

     Public by default. Use require=true for an HTTP Basic challenge on this origin.

    Return the local session. Set require=true for a Basic authentication challenge.

    Args:
        require (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LocalSession | Problem]
    """

    kwargs = _get_kwargs(
        require=require,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    require: bool | Unset = False,
) -> LocalSession | Problem | None:
    """Check identity or request sign-in

     Public by default. Use require=true for an HTTP Basic challenge on this origin.

    Return the local session. Set require=true for a Basic authentication challenge.

    Args:
        require (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LocalSession | Problem
    """

    return sync_detailed(
        client=client,
        require=require,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    require: bool | Unset = False,
) -> Response[LocalSession | Problem]:
    """Check identity or request sign-in

     Public by default. Use require=true for an HTTP Basic challenge on this origin.

    Return the local session. Set require=true for a Basic authentication challenge.

    Args:
        require (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[LocalSession | Problem]
    """

    kwargs = _get_kwargs(
        require=require,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    require: bool | Unset = False,
) -> LocalSession | Problem | None:
    """Check identity or request sign-in

     Public by default. Use require=true for an HTTP Basic challenge on this origin.

    Return the local session. Set require=true for a Basic authentication challenge.

    Args:
        require (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        LocalSession | Problem
    """

    return (
        await asyncio_detailed(
            client=client,
            require=require,
        )
    ).parsed
