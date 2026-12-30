from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    gid: int,
    uid: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": f"/api/groups/{gid}/members/{uid}",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Problem | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem]:
    """Leave a group or remove a member

     Owners can remove others. Any member can leave except the sole owner.

    Leave or remove a member. Group-derived resource privileges are recomputed on the next request.

    Args:
        gid (int):
        uid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
        uid=uid,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | None:
    """Leave a group or remove a member

     Owners can remove others. Any member can leave except the sole owner.

    Leave or remove a member. Group-derived resource privileges are recomputed on the next request.

    Args:
        gid (int):
        uid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return sync_detailed(
        gid=gid,
        uid=uid,
        client=client,
    ).parsed


async def asyncio_detailed(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem]:
    """Leave a group or remove a member

     Owners can remove others. Any member can leave except the sole owner.

    Leave or remove a member. Group-derived resource privileges are recomputed on the next request.

    Args:
        gid (int):
        uid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        gid=gid,
        uid=uid,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | None:
    """Leave a group or remove a member

     Owners can remove others. Any member can leave except the sole owner.

    Leave or remove a member. Group-derived resource privileges are recomputed on the next request.

    Args:
        gid (int):
        uid (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return (
        await asyncio_detailed(
            gid=gid,
            uid=uid,
            client=client,
        )
    ).parsed
