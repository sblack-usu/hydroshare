from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.facets import Facets
from ...models.hint import Hint
from ...models.hit import Hit
from ...models.problem import Problem
from ...models.search_api_discover_operation_get_operation import SearchApiDiscoverOperationGetOperation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    operation: SearchApiDiscoverOperationGetOperation,
    *,
    term: str | Unset = "",
    page_size: int | Unset = 20,
    page_number: int | Unset = 1,
    pagination_token: str | Unset = "",
    field: str | Unset = "term",
    sort_by: str | Unset = "relevance",
    order: str | Unset = "desc",
    keyword: str | Unset = UNSET,
    creator_name: str | Unset = UNSET,
    funding_funder_name: str | Unset = UNSET,
    funding_grant_name: str | Unset = UNSET,
    associated_media_name: str | Unset = UNSET,
    creative_work_status: list[str] | Unset = UNSET,
    content_type: list[str] | Unset = UNSET,
    date_created_start: str | Unset = UNSET,
    date_created_end: str | Unset = UNSET,
    published_start: str | Unset = UNSET,
    published_end: str | Unset = UNSET,
    date_modified_start: str | Unset = UNSET,
    date_modified_end: str | Unset = UNSET,
    data_coverage_start: str | Unset = UNSET,
    data_coverage_end: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["term"] = term

    params["pageSize"] = page_size

    params["pageNumber"] = page_number

    params["paginationToken"] = pagination_token

    params["field"] = field

    params["sortBy"] = sort_by

    params["order"] = order

    params["keyword"] = keyword

    params["creatorName"] = creator_name

    params["fundingFunderName"] = funding_funder_name

    params["fundingGrantName"] = funding_grant_name

    params["associatedMediaName"] = associated_media_name

    json_creative_work_status: list[str] | Unset = UNSET
    if not isinstance(creative_work_status, Unset):
        json_creative_work_status = creative_work_status

    params["creativeWorkStatus"] = json_creative_work_status

    json_content_type: list[str] | Unset = UNSET
    if not isinstance(content_type, Unset):
        json_content_type = content_type

    params["contentType"] = json_content_type

    params["dateCreatedStart"] = date_created_start

    params["dateCreatedEnd"] = date_created_end

    params["publishedStart"] = published_start

    params["publishedEnd"] = published_end

    params["dateModifiedStart"] = date_modified_start

    params["dateModifiedEnd"] = date_modified_end

    params["dataCoverageStart"] = data_coverage_start

    params["dataCoverageEnd"] = data_coverage_end

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": f"/api/discover/{operation}",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Facets | list[Hint] | list[Hit] | Problem | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> Facets | list[Hint] | list[Hit]:
            try:
                if not isinstance(data, list):
                    raise TypeError()
                response_200_type_0 = []
                _response_200_type_0 = data
                for response_200_type_0_item_data in _response_200_type_0:
                    response_200_type_0_item = Hit.from_dict(response_200_type_0_item_data)

                    response_200_type_0.append(response_200_type_0_item)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_1 = Facets.from_dict(data)

                return response_200_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, list):
                raise TypeError()
            response_200_type_2 = []
            _response_200_type_2 = data
            for response_200_type_2_item_data in _response_200_type_2:
                response_200_type_2_item = Hint.from_dict(response_200_type_2_item_data)

                response_200_type_2.append(response_200_type_2_item)

            return response_200_type_2

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Problem.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Problem.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Problem.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Facets | list[Hint] | list[Hit] | Problem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    operation: SearchApiDiscoverOperationGetOperation,
    *,
    client: AuthenticatedClient,
    term: str | Unset = "",
    page_size: int | Unset = 20,
    page_number: int | Unset = 1,
    pagination_token: str | Unset = "",
    field: str | Unset = "term",
    sort_by: str | Unset = "relevance",
    order: str | Unset = "desc",
    keyword: str | Unset = UNSET,
    creator_name: str | Unset = UNSET,
    funding_funder_name: str | Unset = UNSET,
    funding_grant_name: str | Unset = UNSET,
    associated_media_name: str | Unset = UNSET,
    creative_work_status: list[str] | Unset = UNSET,
    content_type: list[str] | Unset = UNSET,
    date_created_start: str | Unset = UNSET,
    date_created_end: str | Unset = UNSET,
    published_start: str | Unset = UNSET,
    published_end: str | Unset = UNSET,
    date_modified_start: str | Unset = UNSET,
    date_modified_end: str | Unset = UNSET,
    data_coverage_start: str | Unset = UNSET,
    data_coverage_end: str | Unset = UNSET,
) -> Response[Facets | list[Hint] | list[Hit] | Problem]:
    """Search, count facets or suggest terms

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Live access is applied before counts and paging. Atlas text updates asynchronously. GeoTIFF is
    available in scientific only.

    Search current grants, aggregate matching facets or request typeahead suggestions.

    Filter by keyword, creatorName, fundingFunderName, fundingGrantName, associatedMediaName,
    creativeWorkStatus or contentType. Year pairs use Start/End on dateCreated, published,
    dateModified and dataCoverage. Repeated type/status parameters are alternatives.

    Args:
        operation (SearchApiDiscoverOperationGetOperation):
        term (str | Unset):  Default: ''.
        page_size (int | Unset):  Default: 20.
        page_number (int | Unset):  Default: 1.
        pagination_token (str | Unset):  Default: ''.
        field (str | Unset):  Default: 'term'.
        sort_by (str | Unset):  Default: 'relevance'.
        order (str | Unset):  Default: 'desc'.
        keyword (str | Unset):
        creator_name (str | Unset):
        funding_funder_name (str | Unset):
        funding_grant_name (str | Unset):
        associated_media_name (str | Unset):
        creative_work_status (list[str] | Unset):
        content_type (list[str] | Unset):
        date_created_start (str | Unset):
        date_created_end (str | Unset):
        published_start (str | Unset):
        published_end (str | Unset):
        date_modified_start (str | Unset):
        date_modified_end (str | Unset):
        data_coverage_start (str | Unset):
        data_coverage_end (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Facets | list[Hint] | list[Hit] | Problem]
    """

    kwargs = _get_kwargs(
        operation=operation,
        term=term,
        page_size=page_size,
        page_number=page_number,
        pagination_token=pagination_token,
        field=field,
        sort_by=sort_by,
        order=order,
        keyword=keyword,
        creator_name=creator_name,
        funding_funder_name=funding_funder_name,
        funding_grant_name=funding_grant_name,
        associated_media_name=associated_media_name,
        creative_work_status=creative_work_status,
        content_type=content_type,
        date_created_start=date_created_start,
        date_created_end=date_created_end,
        published_start=published_start,
        published_end=published_end,
        date_modified_start=date_modified_start,
        date_modified_end=date_modified_end,
        data_coverage_start=data_coverage_start,
        data_coverage_end=data_coverage_end,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    operation: SearchApiDiscoverOperationGetOperation,
    *,
    client: AuthenticatedClient,
    term: str | Unset = "",
    page_size: int | Unset = 20,
    page_number: int | Unset = 1,
    pagination_token: str | Unset = "",
    field: str | Unset = "term",
    sort_by: str | Unset = "relevance",
    order: str | Unset = "desc",
    keyword: str | Unset = UNSET,
    creator_name: str | Unset = UNSET,
    funding_funder_name: str | Unset = UNSET,
    funding_grant_name: str | Unset = UNSET,
    associated_media_name: str | Unset = UNSET,
    creative_work_status: list[str] | Unset = UNSET,
    content_type: list[str] | Unset = UNSET,
    date_created_start: str | Unset = UNSET,
    date_created_end: str | Unset = UNSET,
    published_start: str | Unset = UNSET,
    published_end: str | Unset = UNSET,
    date_modified_start: str | Unset = UNSET,
    date_modified_end: str | Unset = UNSET,
    data_coverage_start: str | Unset = UNSET,
    data_coverage_end: str | Unset = UNSET,
) -> Facets | list[Hint] | list[Hit] | Problem | None:
    """Search, count facets or suggest terms

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Live access is applied before counts and paging. Atlas text updates asynchronously. GeoTIFF is
    available in scientific only.

    Search current grants, aggregate matching facets or request typeahead suggestions.

    Filter by keyword, creatorName, fundingFunderName, fundingGrantName, associatedMediaName,
    creativeWorkStatus or contentType. Year pairs use Start/End on dateCreated, published,
    dateModified and dataCoverage. Repeated type/status parameters are alternatives.

    Args:
        operation (SearchApiDiscoverOperationGetOperation):
        term (str | Unset):  Default: ''.
        page_size (int | Unset):  Default: 20.
        page_number (int | Unset):  Default: 1.
        pagination_token (str | Unset):  Default: ''.
        field (str | Unset):  Default: 'term'.
        sort_by (str | Unset):  Default: 'relevance'.
        order (str | Unset):  Default: 'desc'.
        keyword (str | Unset):
        creator_name (str | Unset):
        funding_funder_name (str | Unset):
        funding_grant_name (str | Unset):
        associated_media_name (str | Unset):
        creative_work_status (list[str] | Unset):
        content_type (list[str] | Unset):
        date_created_start (str | Unset):
        date_created_end (str | Unset):
        published_start (str | Unset):
        published_end (str | Unset):
        date_modified_start (str | Unset):
        date_modified_end (str | Unset):
        data_coverage_start (str | Unset):
        data_coverage_end (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Facets | list[Hint] | list[Hit] | Problem
    """

    return sync_detailed(
        operation=operation,
        client=client,
        term=term,
        page_size=page_size,
        page_number=page_number,
        pagination_token=pagination_token,
        field=field,
        sort_by=sort_by,
        order=order,
        keyword=keyword,
        creator_name=creator_name,
        funding_funder_name=funding_funder_name,
        funding_grant_name=funding_grant_name,
        associated_media_name=associated_media_name,
        creative_work_status=creative_work_status,
        content_type=content_type,
        date_created_start=date_created_start,
        date_created_end=date_created_end,
        published_start=published_start,
        published_end=published_end,
        date_modified_start=date_modified_start,
        date_modified_end=date_modified_end,
        data_coverage_start=data_coverage_start,
        data_coverage_end=data_coverage_end,
    ).parsed


async def asyncio_detailed(
    operation: SearchApiDiscoverOperationGetOperation,
    *,
    client: AuthenticatedClient,
    term: str | Unset = "",
    page_size: int | Unset = 20,
    page_number: int | Unset = 1,
    pagination_token: str | Unset = "",
    field: str | Unset = "term",
    sort_by: str | Unset = "relevance",
    order: str | Unset = "desc",
    keyword: str | Unset = UNSET,
    creator_name: str | Unset = UNSET,
    funding_funder_name: str | Unset = UNSET,
    funding_grant_name: str | Unset = UNSET,
    associated_media_name: str | Unset = UNSET,
    creative_work_status: list[str] | Unset = UNSET,
    content_type: list[str] | Unset = UNSET,
    date_created_start: str | Unset = UNSET,
    date_created_end: str | Unset = UNSET,
    published_start: str | Unset = UNSET,
    published_end: str | Unset = UNSET,
    date_modified_start: str | Unset = UNSET,
    date_modified_end: str | Unset = UNSET,
    data_coverage_start: str | Unset = UNSET,
    data_coverage_end: str | Unset = UNSET,
) -> Response[Facets | list[Hint] | list[Hit] | Problem]:
    """Search, count facets or suggest terms

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Live access is applied before counts and paging. Atlas text updates asynchronously. GeoTIFF is
    available in scientific only.

    Search current grants, aggregate matching facets or request typeahead suggestions.

    Filter by keyword, creatorName, fundingFunderName, fundingGrantName, associatedMediaName,
    creativeWorkStatus or contentType. Year pairs use Start/End on dateCreated, published,
    dateModified and dataCoverage. Repeated type/status parameters are alternatives.

    Args:
        operation (SearchApiDiscoverOperationGetOperation):
        term (str | Unset):  Default: ''.
        page_size (int | Unset):  Default: 20.
        page_number (int | Unset):  Default: 1.
        pagination_token (str | Unset):  Default: ''.
        field (str | Unset):  Default: 'term'.
        sort_by (str | Unset):  Default: 'relevance'.
        order (str | Unset):  Default: 'desc'.
        keyword (str | Unset):
        creator_name (str | Unset):
        funding_funder_name (str | Unset):
        funding_grant_name (str | Unset):
        associated_media_name (str | Unset):
        creative_work_status (list[str] | Unset):
        content_type (list[str] | Unset):
        date_created_start (str | Unset):
        date_created_end (str | Unset):
        published_start (str | Unset):
        published_end (str | Unset):
        date_modified_start (str | Unset):
        date_modified_end (str | Unset):
        data_coverage_start (str | Unset):
        data_coverage_end (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Facets | list[Hint] | list[Hit] | Problem]
    """

    kwargs = _get_kwargs(
        operation=operation,
        term=term,
        page_size=page_size,
        page_number=page_number,
        pagination_token=pagination_token,
        field=field,
        sort_by=sort_by,
        order=order,
        keyword=keyword,
        creator_name=creator_name,
        funding_funder_name=funding_funder_name,
        funding_grant_name=funding_grant_name,
        associated_media_name=associated_media_name,
        creative_work_status=creative_work_status,
        content_type=content_type,
        date_created_start=date_created_start,
        date_created_end=date_created_end,
        published_start=published_start,
        published_end=published_end,
        date_modified_start=date_modified_start,
        date_modified_end=date_modified_end,
        data_coverage_start=data_coverage_start,
        data_coverage_end=data_coverage_end,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    operation: SearchApiDiscoverOperationGetOperation,
    *,
    client: AuthenticatedClient,
    term: str | Unset = "",
    page_size: int | Unset = 20,
    page_number: int | Unset = 1,
    pagination_token: str | Unset = "",
    field: str | Unset = "term",
    sort_by: str | Unset = "relevance",
    order: str | Unset = "desc",
    keyword: str | Unset = UNSET,
    creator_name: str | Unset = UNSET,
    funding_funder_name: str | Unset = UNSET,
    funding_grant_name: str | Unset = UNSET,
    associated_media_name: str | Unset = UNSET,
    creative_work_status: list[str] | Unset = UNSET,
    content_type: list[str] | Unset = UNSET,
    date_created_start: str | Unset = UNSET,
    date_created_end: str | Unset = UNSET,
    published_start: str | Unset = UNSET,
    published_end: str | Unset = UNSET,
    date_modified_start: str | Unset = UNSET,
    date_modified_end: str | Unset = UNSET,
    data_coverage_start: str | Unset = UNSET,
    data_coverage_end: str | Unset = UNSET,
) -> Facets | list[Hint] | list[Hit] | Problem | None:
    """Search, count facets or suggest terms

     Published records allow anonymous reads. Private records require a direct or active group grant.
    Live access is applied before counts and paging. Atlas text updates asynchronously. GeoTIFF is
    available in scientific only.

    Search current grants, aggregate matching facets or request typeahead suggestions.

    Filter by keyword, creatorName, fundingFunderName, fundingGrantName, associatedMediaName,
    creativeWorkStatus or contentType. Year pairs use Start/End on dateCreated, published,
    dateModified and dataCoverage. Repeated type/status parameters are alternatives.

    Args:
        operation (SearchApiDiscoverOperationGetOperation):
        term (str | Unset):  Default: ''.
        page_size (int | Unset):  Default: 20.
        page_number (int | Unset):  Default: 1.
        pagination_token (str | Unset):  Default: ''.
        field (str | Unset):  Default: 'term'.
        sort_by (str | Unset):  Default: 'relevance'.
        order (str | Unset):  Default: 'desc'.
        keyword (str | Unset):
        creator_name (str | Unset):
        funding_funder_name (str | Unset):
        funding_grant_name (str | Unset):
        associated_media_name (str | Unset):
        creative_work_status (list[str] | Unset):
        content_type (list[str] | Unset):
        date_created_start (str | Unset):
        date_created_end (str | Unset):
        published_start (str | Unset):
        published_end (str | Unset):
        date_modified_start (str | Unset):
        date_modified_end (str | Unset):
        data_coverage_start (str | Unset):
        data_coverage_end (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status
            is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Facets | list[Hint] | list[Hit] | Problem
    """

    return (
        await asyncio_detailed(
            operation=operation,
            client=client,
            term=term,
            page_size=page_size,
            page_number=page_number,
            pagination_token=pagination_token,
            field=field,
            sort_by=sort_by,
            order=order,
            keyword=keyword,
            creator_name=creator_name,
            funding_funder_name=funding_funder_name,
            funding_grant_name=funding_grant_name,
            associated_media_name=associated_media_name,
            creative_work_status=creative_work_status,
            content_type=content_type,
            date_created_start=date_created_start,
            date_created_end=date_created_end,
            published_start=published_start,
            published_end=published_end,
            date_modified_start=date_modified_start,
            date_modified_end=date_modified_end,
            data_coverage_start=data_coverage_start,
            data_coverage_end=data_coverage_end,
        )
    ).parsed
