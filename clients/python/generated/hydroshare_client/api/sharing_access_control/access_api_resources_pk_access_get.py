from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.acl import ACL
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    *,
    include_targets: bool | Unset = False,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["include_targets"] = include_targets

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/access/",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ACL | Any | Problem | None:
    if response.status_code == 200:
        response_200 = ACL.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ACL | Any | Problem]:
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
    include_targets: bool | Unset = False,
) -> Response[ACL | Any | Problem]:
    """List explicit resource grants

     Requires a signed-in local user. Requires resource access. Omit include_targets for a compact
    response.

    Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.

    Args:
        pk (str):
        include_targets (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ACL | Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        include_targets=include_targets,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
    include_targets: bool | Unset = False,
) -> ACL | Any | Problem | None:
    """List explicit resource grants

     Requires a signed-in local user. Requires resource access. Omit include_targets for a compact
    response.

    Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.

    Args:
        pk (str):
        include_targets (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ACL | Any | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
        include_targets=include_targets,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
    include_targets: bool | Unset = False,
) -> Response[ACL | Any | Problem]:
    """List explicit resource grants

     Requires a signed-in local user. Requires resource access. Omit include_targets for a compact
    response.

    Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.

    Args:
        pk (str):
        include_targets (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ACL | Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        include_targets=include_targets,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
    include_targets: bool | Unset = False,
) -> ACL | Any | Problem | None:
    """List explicit resource grants

     Requires a signed-in local user. Requires resource access. Omit include_targets for a compact
    response.

    Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.

    Args:
        pk (str):
        include_targets (bool | Unset):  Default: False.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ACL | Any | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
            include_targets=include_targets,
        )
    ).parsed
