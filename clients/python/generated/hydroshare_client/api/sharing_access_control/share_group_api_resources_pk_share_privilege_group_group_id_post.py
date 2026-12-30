from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.share_group_api_resources_pk_share_privilege_group_group_id_post_privilege import (
    ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
)
from ...types import Response


def _get_kwargs(
    pk: str,
    privilege: ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
    group_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": f"/api/resources/{pk}/share/{privilege}/group/{group_id}/",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Problem | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
    pk: str,
    privilege: ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
    group_id: str,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem]:
    """Share with an active group

     Requires a signed-in reader. Owners may manage other grants. Non-owners may extend access only up to
    their own level on private records. Group ownership is forbidden.

    Share by group name or ID. Members grant view or edit. Resource owners revoke.

    Args:
        pk (str):
        privilege (ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege):
        group_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        privilege=privilege,
        group_id=group_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    privilege: ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
    group_id: str,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | None:
    """Share with an active group

     Requires a signed-in reader. Owners may manage other grants. Non-owners may extend access only up to
    their own level on private records. Group ownership is forbidden.

    Share by group name or ID. Members grant view or edit. Resource owners revoke.

    Args:
        pk (str):
        privilege (ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege):
        group_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return sync_detailed(
        pk=pk,
        privilege=privilege,
        group_id=group_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    privilege: ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
    group_id: str,
    *,
    client: AuthenticatedClient,
) -> Response[Any | Problem]:
    """Share with an active group

     Requires a signed-in reader. Owners may manage other grants. Non-owners may extend access only up to
    their own level on private records. Group ownership is forbidden.

    Share by group name or ID. Members grant view or edit. Resource owners revoke.

    Args:
        pk (str):
        privilege (ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege):
        group_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        privilege=privilege,
        group_id=group_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    privilege: ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege,
    group_id: str,
    *,
    client: AuthenticatedClient,
) -> Any | Problem | None:
    """Share with an active group

     Requires a signed-in reader. Owners may manage other grants. Non-owners may extend access only up to
    their own level on private records. Group ownership is forbidden.

    Share by group name or ID. Members grant view or edit. Resource owners revoke.

    Args:
        pk (str):
        privilege (ShareGroupApiResourcesPkSharePrivilegeGroupGroupIdPostPrivilege):
        group_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            privilege=privilege,
            group_id=group_id,
            client=client,
        )
    ).parsed
