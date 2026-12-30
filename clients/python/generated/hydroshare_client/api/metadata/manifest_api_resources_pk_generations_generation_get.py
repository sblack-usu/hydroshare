from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.file_trace import FileTrace
from ...models.generation_manifest import GenerationManifest
from ...models.problem import Problem
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pk: str,
    generation: str,
    *,
    name: None | str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_name: None | str | Unset
    if isinstance(name, Unset):
        json_name = UNSET
    else:
        json_name = name
    params["name"] = json_name

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/resources/{pk}/generations/{generation}",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> FileTrace | GenerationManifest | Problem | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> FileTrace | GenerationManifest:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = GenerationManifest.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = FileTrace.from_dict(data)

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

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[FileTrace | GenerationManifest | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pk: str,
    generation: str,
    *,
    client: AuthenticatedClient,
    name: None | str | Unset = UNSET,
) -> Response[FileTrace | GenerationManifest | Problem]:
    """Inspect protected generation provenance

     Only current editors and owners. Contains retained inputs, superseded values and merge activity.
    Never distribute as public metadata.

    Protected immutable generation detail. The S3 proxy checks current editor or owner access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (str):
        name (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FileTrace | GenerationManifest | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        generation=generation,
        name=name,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pk: str,
    generation: str,
    *,
    client: AuthenticatedClient,
    name: None | str | Unset = UNSET,
) -> FileTrace | GenerationManifest | Problem | None:
    """Inspect protected generation provenance

     Only current editors and owners. Contains retained inputs, superseded values and merge activity.
    Never distribute as public metadata.

    Protected immutable generation detail. The S3 proxy checks current editor or owner access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (str):
        name (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FileTrace | GenerationManifest | Problem
    """

    return sync_detailed(
        pk=pk,
        generation=generation,
        client=client,
        name=name,
    ).parsed


async def asyncio_detailed(
    pk: str,
    generation: str,
    *,
    client: AuthenticatedClient,
    name: None | str | Unset = UNSET,
) -> Response[FileTrace | GenerationManifest | Problem]:
    """Inspect protected generation provenance

     Only current editors and owners. Contains retained inputs, superseded values and merge activity.
    Never distribute as public metadata.

    Protected immutable generation detail. The S3 proxy checks current editor or owner access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (str):
        name (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[FileTrace | GenerationManifest | Problem]
    """

    kwargs = _get_kwargs(
        pk=pk,
        generation=generation,
        name=name,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pk: str,
    generation: str,
    *,
    client: AuthenticatedClient,
    name: None | str | Unset = UNSET,
) -> FileTrace | GenerationManifest | Problem | None:
    """Inspect protected generation provenance

     Only current editors and owners. Contains retained inputs, superseded values and merge activity.
    Never distribute as public metadata.

    Protected immutable generation detail. The S3 proxy checks current editor or owner access.

    The wrapper resolves object keys. The signed S3 proxy checks current grants.

    Args:
        pk (str):
        generation (str):
        name (None | str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        FileTrace | GenerationManifest | Problem
    """

    return (
        await asyncio_detailed(
            pk=pk,
            generation=generation,
            client=client,
            name=name,
        )
    ).parsed
