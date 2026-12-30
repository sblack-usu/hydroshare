from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem import Problem
from ...models.publication import Publication
from ...types import Response


def _get_kwargs(
    pk: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": f"/api/resources/{pk}/publish",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Problem | Publication | None:
    if response.status_code == 202:
        response_202 = Publication.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Problem.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Problem.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if response.status_code == 502:
        response_502 = Problem.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Problem | Publication]:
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
) -> Response[Problem | Publication]:
    """Publish and register a test identifier

     Only an owner can publish. Mock by default. Optional DataCite test sandbox only, never production.
    Wait for resource and file edits to merge. Publication makes content public and freezes edits.
    Reconcile ambiguous deposits before retrying.

    Owner publishes once. Mock by default. Test mode requires a creator and test-only configuration.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Publication]
    """

    kwargs = _get_kwargs(
        pk=pk,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Problem | Publication | None:
    """Publish and register a test identifier

     Only an owner can publish. Mock by default. Optional DataCite test sandbox only, never production.
    Wait for resource and file edits to merge. Publication makes content public and freezes edits.
    Reconcile ambiguous deposits before retrying.

    Owner publishes once. Mock by default. Test mode requires a creator and test-only configuration.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Publication
    """

    return sync_detailed(
        pk=pk,
        client=client,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Response[Problem | Publication]:
    """Publish and register a test identifier

     Only an owner can publish. Mock by default. Optional DataCite test sandbox only, never production.
    Wait for resource and file edits to merge. Publication makes content public and freezes edits.
    Reconcile ambiguous deposits before retrying.

    Owner publishes once. Mock by default. Test mode requires a creator and test-only configuration.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Problem | Publication]
    """

    kwargs = _get_kwargs(
        pk=pk,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
) -> Problem | Publication | None:
    """Publish and register a test identifier

     Only an owner can publish. Mock by default. Optional DataCite test sandbox only, never production.
    Wait for resource and file edits to merge. Publication makes content public and freezes edits.
    Reconcile ambiguous deposits before retrying.

    Owner publishes once. Mock by default. Test mode requires a creator and test-only configuration.

    Args:
        pk (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Problem | Publication
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
        )
    ).parsed
