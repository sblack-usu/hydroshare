from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.success import Success
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    *,
    user_id: None | str | Unset = UNSET,
    group_id: None | str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_user_id: None | str | Unset
    if isinstance(user_id, Unset):
        json_user_id = UNSET
    else:
        json_user_id = user_id
    params["user_id"] = json_user_id

    json_group_id: None | str | Unset
    if isinstance(group_id, Unset):
        json_group_id = UNSET
    else:
        json_group_id = group_id
    params["group_id"] = json_group_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": f"/api/resources/{pk}/access/",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Problem | Success | None:
    if response.status_code == 202:
        response_202 = Success.from_dict(response.json())

        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Problem | Success]:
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
    user_id: None | str | Unset = UNSET,
    group_id: None | str | Unset = UNSET,
) -> Response[Problem | Success]:
    """Revoke an explicit grant

     Requires an editor or owner. Only owners may revoke others. Specify exactly one target.

    Remove one explicit grant. Other grants and public reads remain effective.

    Args:
        pk (str):
        user_id (None | str | Unset):
        group_id (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Success]
    """

    kwargs = _get_kwargs(
        pk=pk,
        user_id=user_id,
        group_id=group_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
    user_id: None | str | Unset = UNSET,
    group_id: None | str | Unset = UNSET,
) -> Problem | Success | None:
    """Revoke an explicit grant

     Requires an editor or owner. Only owners may revoke others. Specify exactly one target.

    Remove one explicit grant. Other grants and public reads remain effective.

    Args:
        pk (str):
        user_id (None | str | Unset):
        group_id (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Success
    """

    return sync_detailed(
        pk=pk,
        client=client,
        user_id=user_id,
        group_id=group_id,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
    user_id: None | str | Unset = UNSET,
    group_id: None | str | Unset = UNSET,
) -> Response[Problem | Success]:
    """Revoke an explicit grant

     Requires an editor or owner. Only owners may revoke others. Specify exactly one target.

    Remove one explicit grant. Other grants and public reads remain effective.

    Args:
        pk (str):
        user_id (None | str | Unset):
        group_id (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Success]
    """

    kwargs = _get_kwargs(
        pk=pk,
        user_id=user_id,
        group_id=group_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
    user_id: None | str | Unset = UNSET,
    group_id: None | str | Unset = UNSET,
) -> Problem | Success | None:
    """Revoke an explicit grant

     Requires an editor or owner. Only owners may revoke others. Specify exactly one target.

    Remove one explicit grant. Other grants and public reads remain effective.

    Args:
        pk (str):
        user_id (None | str | Unset):
        group_id (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Success
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
            user_id=user_id,
            group_id=group_id,
        )
    ).parsed
