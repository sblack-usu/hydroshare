from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.export import Export
from ...models.inventory_api_resources_pk_inventory_kind_get_kind import InventoryApiResourcesPkInventoryKindGetKind
from ...models.inventory_graph import InventoryGraph
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    kind: InventoryApiResourcesPkInventoryKindGetKind,
    *,
    generation: None | str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_generation: None | str | Unset
    if isinstance(generation, Unset):
        json_generation = UNSET
    else:
        json_generation = generation
    params["generation"] = json_generation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/inventory/{kind}",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Export | InventoryGraph | Problem | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> Export | InventoryGraph:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = InventoryGraph.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = Export.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Export | InventoryGraph | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pk: str,
    kind: InventoryApiResourcesPkInventoryKindGetKind,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> Response[Export | InventoryGraph | Problem]:
    """Read a linked JSON-LD manifest or full export

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Resolve subjectOf links explicitly. Older snapshots require edit rights.

    Resolve linked manifests or materialize an export. Historical generations require editor access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        kind (InventoryApiResourcesPkInventoryKindGetKind):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Export | InventoryGraph | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        kind=kind,
        generation=generation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    kind: InventoryApiResourcesPkInventoryKindGetKind,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> Export | InventoryGraph | Problem | None:
    """Read a linked JSON-LD manifest or full export

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Resolve subjectOf links explicitly. Older snapshots require edit rights.

    Resolve linked manifests or materialize an export. Historical generations require editor access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        kind (InventoryApiResourcesPkInventoryKindGetKind):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Export | InventoryGraph | Problem
    """

    return sync_detailed(
        pk=pk,
        kind=kind,
        client=client,
        generation=generation,
    ).parsed


async def asyncio_detailed(
    pk: str,
    kind: InventoryApiResourcesPkInventoryKindGetKind,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> Response[Export | InventoryGraph | Problem]:
    """Read a linked JSON-LD manifest or full export

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Resolve subjectOf links explicitly. Older snapshots require edit rights.

    Resolve linked manifests or materialize an export. Historical generations require editor access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        kind (InventoryApiResourcesPkInventoryKindGetKind):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Export | InventoryGraph | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        kind=kind,
        generation=generation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    kind: InventoryApiResourcesPkInventoryKindGetKind,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> Export | InventoryGraph | Problem | None:
    """Read a linked JSON-LD manifest or full export

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Resolve subjectOf links explicitly. Older snapshots require edit rights.

    Resolve linked manifests or materialize an export. Historical generations require editor access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        kind (InventoryApiResourcesPkInventoryKindGetKind):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Export | InventoryGraph | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            kind=kind,
            client=client,
            generation=generation,
        )
    ).parsed
