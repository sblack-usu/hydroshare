from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.change import Change
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    gid: int,
    uid: int,
    *,
    body: Change,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": f"/api/groups/{gid}/members/{uid}",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: Change,
) -> Response[Any | Problem]:
    """Change membership role

     Owners control roles. Managers may promote Members to Manager or step down if sharing is enabled.

    Modify an existing role. The last active owner cannot leave or be demoted.

    Args:
        gid (int):
        uid (int):
        body (Change):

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
        body=body,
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
    body: Change,
) -> Any | Problem | None:
    """Change membership role

     Owners control roles. Managers may promote Members to Manager or step down if sharing is enabled.

    Modify an existing role. The last active owner cannot leave or be demoted.

    Args:
        gid (int):
        uid (int):
        body (Change):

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
        body=body,
    ).parsed


async def asyncio_detailed(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
    body: Change,
) -> Response[Any | Problem]:
    """Change membership role

     Owners control roles. Managers may promote Members to Manager or step down if sharing is enabled.

    Modify an existing role. The last active owner cannot leave or be demoted.

    Args:
        gid (int):
        uid (int):
        body (Change):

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
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    gid: int,
    uid: int,
    *,
    client: AuthenticatedClient,
    body: Change,
) -> Any | Problem | None:
    """Change membership role

     Owners control roles. Managers may promote Members to Manager or step down if sharing is enabled.

    Modify an existing role. The last active owner cannot leave or be demoted.

    Args:
        gid (int):
        uid (int):
        body (Change):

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
            body=body,
        )
    ).parsed
