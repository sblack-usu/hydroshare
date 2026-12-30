from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.core_metadata_edit import CoreMetadataEdit
from ...models.created import Created
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    *,
    body: CoreMetadataEdit,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/resources",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Created | Problem | None:
    if response.status_code == 202:
        response_202 = Created.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 413:
        response_413 = Problem.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Created | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
) -> Response[Created | Problem]:
    """Create a private resource

     Requires a signed-in local user. The caller becomes the original owner.

    Allocate a private UUID and submit the first authored object. Indexing is asynchronous.

    Args:
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Created | Problem]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
) -> Created | Problem | None:
    """Create a private resource

     Requires a signed-in local user. The caller becomes the original owner.

    Allocate a private UUID and submit the first authored object. Indexing is asynchronous.

    Args:
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Created | Problem
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
) -> Response[Created | Problem]:
    """Create a private resource

     Requires a signed-in local user. The caller becomes the original owner.

    Allocate a private UUID and submit the first authored object. Indexing is asynchronous.

    Args:
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Created | Problem]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
) -> Created | Problem | None:
    """Create a private resource

     Requires a signed-in local user. The caller becomes the original owner.

    Allocate a private UUID and submit the first authored object. Indexing is asynchronous.

    Args:
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Created | Problem
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
