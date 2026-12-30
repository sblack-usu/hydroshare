from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.core_metadata_edit import CoreMetadataEdit
from ...models.problem import Problem
from ...types import Response


def _get_kwargs(
    pk: str,
    *,
    body: CoreMetadataEdit,
    if_match: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["if-match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": f"/api/resources/{pk}/authored",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Problem | None:
    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 412:
        response_412 = Problem.from_dict(response.json())

        return response_412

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Problem]:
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
    body: CoreMetadataEdit,
    if_match: str,
) -> Response[Any | Problem]:
    """Replace authored resource fields

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Obtain If-Match from the authored document, not the canonical projection.

    Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        if_match (str):
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
    if_match: str,
) -> Any | Problem | None:
    """Replace authored resource fields

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Obtain If-Match from the authored document, not the canonical projection.

    Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        if_match (str):
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
    if_match: str,
) -> Response[Any | Problem]:
    """Replace authored resource fields

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Obtain If-Match from the authored document, not the canonical projection.

    Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        if_match (str):
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
    body: CoreMetadataEdit,
    if_match: str,
) -> Any | Problem | None:
    """Replace authored resource fields

     Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks
    writes. Obtain If-Match from the authored document, not the canonical projection.

    Replace authored JSON using If-Match. Extraction, JSON-LD and Discover update asynchronously.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        if_match (str):
        body (CoreMetadataEdit): A variant of the CoreMetadata class that marks all fields as
            read-only except for the ones that are editable.
            This is used for the resource edit page.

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
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
