from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.directory import Directory
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    *,
    folder: str | Unset = "",
    cursor: str | Unset = "",
    recursive: bool | Unset = False,
    limit: int | Unset = 100,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["folder"] = folder

    params["cursor"] = cursor

    params["recursive"] = recursive

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/directory",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Directory | Problem | None:
    if response.status_code == 200:
        response_200 = Directory.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Directory | Problem]:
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
    folder: str | Unset = "",
    cursor: str | Unset = "",
    recursive: bool | Unset = False,
    limit: int | Unset = 100,
) -> Response[Directory | Problem]:
    """List a live directory

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Follow cursor for subsequent pages.

    Live authorized S3 directory, including unprocessed files. Cursors are scoped to a prefix, not a
    snapshot.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        folder (str | Unset):  Default: ''.
        cursor (str | Unset):  Default: ''.
        recursive (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Directory | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        folder=folder,
        cursor=cursor,
        recursive=recursive,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
    folder: str | Unset = "",
    cursor: str | Unset = "",
    recursive: bool | Unset = False,
    limit: int | Unset = 100,
) -> Directory | Problem | None:
    """List a live directory

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Follow cursor for subsequent pages.

    Live authorized S3 directory, including unprocessed files. Cursors are scoped to a prefix, not a
    snapshot.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        folder (str | Unset):  Default: ''.
        cursor (str | Unset):  Default: ''.
        recursive (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Directory | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
        folder=folder,
        cursor=cursor,
        recursive=recursive,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
    folder: str | Unset = "",
    cursor: str | Unset = "",
    recursive: bool | Unset = False,
    limit: int | Unset = 100,
) -> Response[Directory | Problem]:
    """List a live directory

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Follow cursor for subsequent pages.

    Live authorized S3 directory, including unprocessed files. Cursors are scoped to a prefix, not a
    snapshot.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        folder (str | Unset):  Default: ''.
        cursor (str | Unset):  Default: ''.
        recursive (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Directory | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        folder=folder,
        cursor=cursor,
        recursive=recursive,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
    folder: str | Unset = "",
    cursor: str | Unset = "",
    recursive: bool | Unset = False,
    limit: int | Unset = 100,
) -> Directory | Problem | None:
    """List a live directory

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Follow cursor for subsequent pages.

    Live authorized S3 directory, including unprocessed files. Cursors are scoped to a prefix, not a
    snapshot.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        folder (str | Unset):  Default: ''.
        cursor (str | Unset):  Default: ''.
        recursive (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Directory | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
            folder=folder,
            cursor=cursor,
            recursive=recursive,
            limit=limit,
        )
    ).parsed
