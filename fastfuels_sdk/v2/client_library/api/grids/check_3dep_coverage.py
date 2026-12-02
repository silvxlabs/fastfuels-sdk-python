from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.source_unavailable_detail import SourceUnavailableDetail
from ...models.three_dep_resolution import ThreeDepResolution
from ...models.three_dep_topography_coverage_response import (
    ThreeDepTopographyCoverageResponse,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: str,
    *,
    resolution: ThreeDepResolution | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_resolution: int | Unset = UNSET
    if not isinstance(resolution, Unset):
        json_resolution = resolution.value

    params["resolution"] = json_resolution

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v2/domains/{domain_id}/grids/topography/3dep/coverage".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepTopographyCoverageResponse
    | None
):
    if response.status_code == 200:
        response_200 = ThreeDepTopographyCoverageResponse.from_dict(response.json())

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
    HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse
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
    resolution: ThreeDepResolution | Unset = UNSET,
) -> Response[
    HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse
]:
    """Check 3DEP tile coverage for a domain

     # Check 3DEP Tile Coverage

    Immediate pre-flight check that reports which 3DEP tiles are available
    for the domain at the requested resolution. Use this before creating a
    3DEP grid to avoid waiting for async processing only to discover a
    coverage gap — especially useful for 1m and 2m data, where coverage is
    regional.

    ## Query Parameters

    - **resolution**: Resolution in meters: 1, 2, 10, or 30. Default: 1.

    ## Response

    Returns tile availability, count, URLs, and (for 1m and 2m) acquisition
    dates. For lidar project tiles these are publication dates.

    1m and 2m coverage from the lidar project tiles is available where USGS
    collected lidar over the domain and has published DEM tiles there. For
    1m and 2m, `coverage_fraction` is the share of the domain where lidar was
    collected; grid cells outside it are nodata.

    ## Error Responses

    - **503**: A USGS service did not respond, so coverage could not be
      checked. `detail.source` names the service. Try again shortly.

    Args:
        domain_id (str):
        resolution (ThreeDepResolution | Unset): 3DEP source products, by resolution in meters.

            - 1: Seamless 1-Meter DEM (S1M); where S1M has no tiles, the 1 m lidar
              project DEM tiles
            - 2: the 1 m lidar project DEM tiles, read at their 2 m overview
            - 10: 1/3 arc-second seamless DEM
            - 30: 1 arc-second seamless DEM

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        resolution=resolution,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    resolution: ThreeDepResolution | Unset = UNSET,
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepTopographyCoverageResponse
    | None
):
    """Check 3DEP tile coverage for a domain

     # Check 3DEP Tile Coverage

    Immediate pre-flight check that reports which 3DEP tiles are available
    for the domain at the requested resolution. Use this before creating a
    3DEP grid to avoid waiting for async processing only to discover a
    coverage gap — especially useful for 1m and 2m data, where coverage is
    regional.

    ## Query Parameters

    - **resolution**: Resolution in meters: 1, 2, 10, or 30. Default: 1.

    ## Response

    Returns tile availability, count, URLs, and (for 1m and 2m) acquisition
    dates. For lidar project tiles these are publication dates.

    1m and 2m coverage from the lidar project tiles is available where USGS
    collected lidar over the domain and has published DEM tiles there. For
    1m and 2m, `coverage_fraction` is the share of the domain where lidar was
    collected; grid cells outside it are nodata.

    ## Error Responses

    - **503**: A USGS service did not respond, so coverage could not be
      checked. `detail.source` names the service. Try again shortly.

    Args:
        domain_id (str):
        resolution (ThreeDepResolution | Unset): 3DEP source products, by resolution in meters.

            - 1: Seamless 1-Meter DEM (S1M); where S1M has no tiles, the 1 m lidar
              project DEM tiles
            - 2: the 1 m lidar project DEM tiles, read at their 2 m overview
            - 10: 1/3 arc-second seamless DEM
            - 30: 1 arc-second seamless DEM

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        resolution=resolution,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    resolution: ThreeDepResolution | Unset = UNSET,
) -> Response[
    HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse
]:
    """Check 3DEP tile coverage for a domain

     # Check 3DEP Tile Coverage

    Immediate pre-flight check that reports which 3DEP tiles are available
    for the domain at the requested resolution. Use this before creating a
    3DEP grid to avoid waiting for async processing only to discover a
    coverage gap — especially useful for 1m and 2m data, where coverage is
    regional.

    ## Query Parameters

    - **resolution**: Resolution in meters: 1, 2, 10, or 30. Default: 1.

    ## Response

    Returns tile availability, count, URLs, and (for 1m and 2m) acquisition
    dates. For lidar project tiles these are publication dates.

    1m and 2m coverage from the lidar project tiles is available where USGS
    collected lidar over the domain and has published DEM tiles there. For
    1m and 2m, `coverage_fraction` is the share of the domain where lidar was
    collected; grid cells outside it are nodata.

    ## Error Responses

    - **503**: A USGS service did not respond, so coverage could not be
      checked. `detail.source` names the service. Try again shortly.

    Args:
        domain_id (str):
        resolution (ThreeDepResolution | Unset): 3DEP source products, by resolution in meters.

            - 1: Seamless 1-Meter DEM (S1M); where S1M has no tiles, the 1 m lidar
              project DEM tiles
            - 2: the 1 m lidar project DEM tiles, read at their 2 m overview
            - 10: 1/3 arc-second seamless DEM
            - 30: 1 arc-second seamless DEM

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        resolution=resolution,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    resolution: ThreeDepResolution | Unset = UNSET,
) -> (
    HTTPValidationError
    | SourceUnavailableDetail
    | ThreeDepTopographyCoverageResponse
    | None
):
    """Check 3DEP tile coverage for a domain

     # Check 3DEP Tile Coverage

    Immediate pre-flight check that reports which 3DEP tiles are available
    for the domain at the requested resolution. Use this before creating a
    3DEP grid to avoid waiting for async processing only to discover a
    coverage gap — especially useful for 1m and 2m data, where coverage is
    regional.

    ## Query Parameters

    - **resolution**: Resolution in meters: 1, 2, 10, or 30. Default: 1.

    ## Response

    Returns tile availability, count, URLs, and (for 1m and 2m) acquisition
    dates. For lidar project tiles these are publication dates.

    1m and 2m coverage from the lidar project tiles is available where USGS
    collected lidar over the domain and has published DEM tiles there. For
    1m and 2m, `coverage_fraction` is the share of the domain where lidar was
    collected; grid cells outside it are nodata.

    ## Error Responses

    - **503**: A USGS service did not respond, so coverage could not be
      checked. `detail.source` names the service. Try again shortly.

    Args:
        domain_id (str):
        resolution (ThreeDepResolution | Unset): 3DEP source products, by resolution in meters.

            - 1: Seamless 1-Meter DEM (S1M); where S1M has no tiles, the 1 m lidar
              project DEM tiles
            - 2: the 1 m lidar project DEM tiles, read at their 2 m overview
            - 10: 1/3 arc-second seamless DEM
            - 30: 1 arc-second seamless DEM

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | SourceUnavailableDetail | ThreeDepTopographyCoverageResponse
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            resolution=resolution,
        )
    ).parsed
