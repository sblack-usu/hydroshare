from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.canonical_dataset import CanonicalDataset
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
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
        "url": f"/api/resources/{pk}/metadata",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CanonicalDataset | Problem | None:
    if response.status_code == 200:
        response_200 = CanonicalDataset.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CanonicalDataset | Problem]:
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
    generation: None | str | Unset = UNSET,
) -> Response[CanonicalDataset | Problem]:
    r"""Read canonical dataset JSON-LD

     Published records allow anonymous reads. Private records require a direct or active group grant. The
    projection can lag accepted edits. Find effective GeoTIFF metadata by relative name with
    `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.

    Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CanonicalDataset | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        generation=generation,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> CanonicalDataset | Problem | None:
    r"""Read canonical dataset JSON-LD

     Published records allow anonymous reads. Private records require a direct or active group grant. The
    projection can lag accepted edits. Find effective GeoTIFF metadata by relative name with
    `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.

    Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CanonicalDataset | Problem
    """

    return sync_detailed(
        pk=pk,
        client=client,
        generation=generation,
    ).parsed


async def asyncio_detailed(
    pk: str,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> Response[CanonicalDataset | Problem]:
    r"""Read canonical dataset JSON-LD

     Published records allow anonymous reads. Private records require a direct or active group grant. The
    projection can lag accepted edits. Find effective GeoTIFF metadata by relative name with
    `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.

    Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CanonicalDataset | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        generation=generation,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    *,
    client: AuthenticatedClient,
    generation: None | str | Unset = UNSET,
) -> CanonicalDataset | Problem | None:
    r"""Read canonical dataset JSON-LD

     Published records allow anonymous reads. Private records require a direct or active group grant. The
    projection can lag accepted edits. Find effective GeoTIFF metadata by relative name with
    `dataset.hasPart.find(part => part.name === \"logan1.tif\")?.subjectOf`.

    Latest derived Dataset JSON-LD and ETag. May return 404 until extraction completes.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CanonicalDataset | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            client=client,
            generation=generation,
        )
    ).parsed
