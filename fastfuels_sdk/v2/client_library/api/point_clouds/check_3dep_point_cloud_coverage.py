from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.source_unavailable_detail import SourceUnavailableDetail
from ...models.three_dep_point_cloud_coverage_response import (
    ThreeDepPointCloudCoverageResponse,
)
from ...types import Response


def _get_kwargs(
    domain_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v2/domains/{domain_id}/pointclouds/3dep/coverage".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepPointCloudCoverageResponse
    | None
):
    if response.status_code == 200:
        response_200 = ThreeDepPointCloudCoverageResponse.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = SourceUnavailableDetail.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[
    HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient,
) -> Response[
    HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse
]:
    """Check 3DEP lidar coverage for a domain

     # Check 3DEP Lidar Coverage

    Immediate pre-flight check reporting which USGS 3DEP lidar surveys are
    available for this domain, how much of it they cover, and roughly how many
    points a fetch would return. Use it before creating a 3DEP point cloud to
    avoid waiting on a background job only to find a coverage gap — 3DEP is
    regional, and survey boundaries are irregular.

    This checks lidar point clouds. Elevation raster coverage is a separate
    product with its own check at
    `GET /domains/{domain_id}/grids/topography/3dep/coverage`.

    ## Response

    Reports whether any lidar is available, the fraction of the domain covered,
    the surveys that would be read with what each contributes, and roughly how
    many points a fetch would return. `datasets[].name` values can be passed as
    `datasets` when creating the point cloud to pin the fetch.

    ## Error Responses

    - **503**: The USGS 3DEP catalog did not respond (`detail.code` is
      `SOURCE_UNAVAILABLE`). Try again shortly.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: str,
    *,
    client: AuthenticatedClient,
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepPointCloudCoverageResponse
    | None
):
    """Check 3DEP lidar coverage for a domain

     # Check 3DEP Lidar Coverage

    Immediate pre-flight check reporting which USGS 3DEP lidar surveys are
    available for this domain, how much of it they cover, and roughly how many
    points a fetch would return. Use it before creating a 3DEP point cloud to
    avoid waiting on a background job only to find a coverage gap — 3DEP is
    regional, and survey boundaries are irregular.

    This checks lidar point clouds. Elevation raster coverage is a separate
    product with its own check at
    `GET /domains/{domain_id}/grids/topography/3dep/coverage`.

    ## Response

    Reports whether any lidar is available, the fraction of the domain covered,
    the surveys that would be read with what each contributes, and roughly how
    many points a fetch would return. `datasets[].name` values can be passed as
    `datasets` when creating the point cloud to pin the fetch.

    ## Error Responses

    - **503**: The USGS 3DEP catalog did not respond (`detail.code` is
      `SOURCE_UNAVAILABLE`). Try again shortly.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient,
) -> Response[
    HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse
]:
    """Check 3DEP lidar coverage for a domain

     # Check 3DEP Lidar Coverage

    Immediate pre-flight check reporting which USGS 3DEP lidar surveys are
    available for this domain, how much of it they cover, and roughly how many
    points a fetch would return. Use it before creating a 3DEP point cloud to
    avoid waiting on a background job only to find a coverage gap — 3DEP is
    regional, and survey boundaries are irregular.

    This checks lidar point clouds. Elevation raster coverage is a separate
    product with its own check at
    `GET /domains/{domain_id}/grids/topography/3dep/coverage`.

    ## Response

    Reports whether any lidar is available, the fraction of the domain covered,
    the surveys that would be read with what each contributes, and roughly how
    many points a fetch would return. `datasets[].name` values can be passed as
    `datasets` when creating the point cloud to pin the fetch.

    ## Error Responses

    - **503**: The USGS 3DEP catalog did not respond (`detail.code` is
      `SOURCE_UNAVAILABLE`). Try again shortly.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: str,
    *,
    client: AuthenticatedClient,
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepPointCloudCoverageResponse
    | None
):
    """Check 3DEP lidar coverage for a domain

     # Check 3DEP Lidar Coverage

    Immediate pre-flight check reporting which USGS 3DEP lidar surveys are
    available for this domain, how much of it they cover, and roughly how many
    points a fetch would return. Use it before creating a 3DEP point cloud to
    avoid waiting on a background job only to find a coverage gap — 3DEP is
    regional, and survey boundaries are irregular.

    This checks lidar point clouds. Elevation raster coverage is a separate
    product with its own check at
    `GET /domains/{domain_id}/grids/topography/3dep/coverage`.

    ## Response

    Reports whether any lidar is available, the fraction of the domain covered,
    the surveys that would be read with what each contributes, and roughly how
    many points a fetch would return. `datasets[].name` values can be passed as
    `datasets` when creating the point cloud to pin the fetch.

    ## Error Responses

    - **503**: The USGS 3DEP catalog did not respond (`detail.code` is
      `SOURCE_UNAVAILABLE`). Try again shortly.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SourceUnavailableDetail | ThreeDepPointCloudCoverageResponse
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
