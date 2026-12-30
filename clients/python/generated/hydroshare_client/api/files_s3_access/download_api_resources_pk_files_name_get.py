from http import HTTPStatus
from io import BytesIO
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...types import UNSET, File, Response, Unset


def _get_kwargs(
    pk: str,
    name: str,
    *,
    identity: None | str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_identity: None | str | Unset
    if isinstance(identity, Unset):
        json_identity = UNSET
    else:
        json_identity = identity
    params["identity"] = json_identity

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/files/{name}",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> File | Problem | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.content))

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[File | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    identity: None | str | Unset = UNSET,
) -> Response[File | Problem]:
    """Download file bytes

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the returned ETag before copying, moving or deleting.



    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        identity (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        identity=identity,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    identity: None | str | Unset = UNSET,
) -> File | Problem | None:
    """Download file bytes

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the returned ETag before copying, moving or deleting.



    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        identity (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | Problem
    """

    return sync_detailed(
        pk=pk,
        name=name,
        client=client,
        identity=identity,
    ).parsed


async def asyncio_detailed(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    identity: None | str | Unset = UNSET,
) -> Response[File | Problem]:
    """Download file bytes

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the returned ETag before copying, moving or deleting.



    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        identity (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[File | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        name=name,
        identity=identity,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    name: str,
    *,
    client: AuthenticatedClient,
    identity: None | str | Unset = UNSET,
) -> File | Problem | None:
    """Download file bytes

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Retain the returned ETag before copying, moving or deleting.



    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        name (str):
        identity (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        File | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            name=name,
            client=client,
            identity=identity,
        )
    ).parsed
