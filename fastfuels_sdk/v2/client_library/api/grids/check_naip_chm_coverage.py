from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.naip_chm_coverage_response import NaipChmCoverageResponse
from ...types import Response


def _get_kwargs(
    domain_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v2/domains/{domain_id}/grids/canopy/naip/coverage".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> HTTPValidationError | NaipChmCoverageResponse | None:
    if response.status_code == 200:
        response_200 = NaipChmCoverageResponse.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[HTTPValidationError | NaipChmCoverageResponse]:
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
) -> Response[HTTPValidationError | NaipChmCoverageResponse]:
    """Check NAIP CHM year coverage for a domain

     # Check NAIP CHM Coverage

    Immediate pre-flight check reporting every NAIP year in the NAIP-CHM v1
    dataset and how much of this domain each one covers. NAIP imagery is flown
    state by state, so the years that cover a domain depend on where it is.

    ## Response

    `default` is the year a create request without `year` uses: the latest
    year that fully covers the domain, or null when no single year does. `years`
    lists every year, newest first, with the share of the domain it covers.
    Each year that covers the domain carries a `links.create` request: send its
    `body` to its `href`, a path relative to this API's base URL, to create
    the grid.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | NaipChmCoverageResponse]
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
) -> HTTPValidationError | NaipChmCoverageResponse | None:
    """Check NAIP CHM year coverage for a domain

     # Check NAIP CHM Coverage

    Immediate pre-flight check reporting every NAIP year in the NAIP-CHM v1
    dataset and how much of this domain each one covers. NAIP imagery is flown
    state by state, so the years that cover a domain depend on where it is.

    ## Response

    `default` is the year a create request without `year` uses: the latest
    year that fully covers the domain, or null when no single year does. `years`
    lists every year, newest first, with the share of the domain it covers.
    Each year that covers the domain carries a `links.create` request: send its
    `body` to its `href`, a path relative to this API's base URL, to create
    the grid.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | NaipChmCoverageResponse
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient,
) -> Response[HTTPValidationError | NaipChmCoverageResponse]:
    """Check NAIP CHM year coverage for a domain

     # Check NAIP CHM Coverage

    Immediate pre-flight check reporting every NAIP year in the NAIP-CHM v1
    dataset and how much of this domain each one covers. NAIP imagery is flown
    state by state, so the years that cover a domain depend on where it is.

    ## Response

    `default` is the year a create request without `year` uses: the latest
    year that fully covers the domain, or null when no single year does. `years`
    lists every year, newest first, with the share of the domain it covers.
    Each year that covers the domain carries a `links.create` request: send its
    `body` to its `href`, a path relative to this API's base URL, to create
    the grid.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | NaipChmCoverageResponse]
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
) -> HTTPValidationError | NaipChmCoverageResponse | None:
    """Check NAIP CHM year coverage for a domain

     # Check NAIP CHM Coverage

    Immediate pre-flight check reporting every NAIP year in the NAIP-CHM v1
    dataset and how much of this domain each one covers. NAIP imagery is flown
    state by state, so the years that cover a domain depend on where it is.

    ## Response

    `default` is the year a create request without `year` uses: the latest
    year that fully covers the domain, or null when no single year does. `years`
    lists every year, newest first, with the share of the domain it covers.
    Each year that covers the domain carries a `links.create` request: send its
    `body` to its `href`, a path relative to this API's base URL, to create
    the grid.

    Args:
        domain_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | NaipChmCoverageResponse
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
