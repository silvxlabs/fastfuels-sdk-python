from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_naip_chm_request import CreateNaipChmRequest
from ...models.grid import Grid
from ...models.http_validation_error import HTTPValidationError
from ...models.quota_exceeded_detail import QuotaExceededDetail
from ...types import Response


def _get_kwargs(
    domain_id: str,
    *,
    body: CreateNaipChmRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v2/domains/{domain_id}/grids/canopy/naip".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Grid | HTTPValidationError | QuotaExceededDetail | None:
    if response.status_code == 201:
        response_201 = Grid.from_dict(response.json())

        return response_201

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = QuotaExceededDetail.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Grid | HTTPValidationError | QuotaExceededDetail]:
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
    body: CreateNaipChmRequest,
) -> Response[Grid | HTTPValidationError | QuotaExceededDetail]:
    r"""Create a grid from NAIP CHM

     # Create NAIP CHM Grid

    Creates a grid with canopy height data from the NAIP-CHM v1 canopy height
    model at ~0.6m resolution (CONUS), derived from NAIP aerial imagery.

    NAIP imagery is flown state by state, so the years available differ across
    the country and some places have several. Use
    `GET /domains/{domain_id}/grids/canopy/naip/coverage` to see which years
    cover this domain.

    ## Request Body
    - **year**: (optional) NAIP year to use. Omit it to use the latest year
      that fully covers the domain; if no single year does, each part of the
      domain uses the latest year available there. With a year, parts of the
      domain it doesn't cover are nodata, and a year that covers none of the
      domain is rejected with 422.
    - **name**: (optional) Name for the grid.
    - **description**: (optional) Description.
    - **tags**: (optional) Tags for organizing grids.

    ## Response

    Returns the created Grid resource with status \"pending\". The backend will
    fetch the data and update status to \"completed\" when ready.

    Args:
        domain_id (str):
        body (CreateNaipChmRequest): Request to create a grid from NAIP CHM.

            Returns a grid with a single continuous band:
            - chm: Canopy height in meters

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Grid | HTTPValidationError | QuotaExceededDetail]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    body: CreateNaipChmRequest,
) -> Grid | HTTPValidationError | QuotaExceededDetail | None:
    r"""Create a grid from NAIP CHM

     # Create NAIP CHM Grid

    Creates a grid with canopy height data from the NAIP-CHM v1 canopy height
    model at ~0.6m resolution (CONUS), derived from NAIP aerial imagery.

    NAIP imagery is flown state by state, so the years available differ across
    the country and some places have several. Use
    `GET /domains/{domain_id}/grids/canopy/naip/coverage` to see which years
    cover this domain.

    ## Request Body
    - **year**: (optional) NAIP year to use. Omit it to use the latest year
      that fully covers the domain; if no single year does, each part of the
      domain uses the latest year available there. With a year, parts of the
      domain it doesn't cover are nodata, and a year that covers none of the
      domain is rejected with 422.
    - **name**: (optional) Name for the grid.
    - **description**: (optional) Description.
    - **tags**: (optional) Tags for organizing grids.

    ## Response

    Returns the created Grid resource with status \"pending\". The backend will
    fetch the data and update status to \"completed\" when ready.

    Args:
        domain_id (str):
        body (CreateNaipChmRequest): Request to create a grid from NAIP CHM.

            Returns a grid with a single continuous band:
            - chm: Canopy height in meters

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Grid | HTTPValidationError | QuotaExceededDetail
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    body: CreateNaipChmRequest,
) -> Response[Grid | HTTPValidationError | QuotaExceededDetail]:
    r"""Create a grid from NAIP CHM

     # Create NAIP CHM Grid

    Creates a grid with canopy height data from the NAIP-CHM v1 canopy height
    model at ~0.6m resolution (CONUS), derived from NAIP aerial imagery.

    NAIP imagery is flown state by state, so the years available differ across
    the country and some places have several. Use
    `GET /domains/{domain_id}/grids/canopy/naip/coverage` to see which years
    cover this domain.

    ## Request Body
    - **year**: (optional) NAIP year to use. Omit it to use the latest year
      that fully covers the domain; if no single year does, each part of the
      domain uses the latest year available there. With a year, parts of the
      domain it doesn't cover are nodata, and a year that covers none of the
      domain is rejected with 422.
    - **name**: (optional) Name for the grid.
    - **description**: (optional) Description.
    - **tags**: (optional) Tags for organizing grids.

    ## Response

    Returns the created Grid resource with status \"pending\". The backend will
    fetch the data and update status to \"completed\" when ready.

    Args:
        domain_id (str):
        body (CreateNaipChmRequest): Request to create a grid from NAIP CHM.

            Returns a grid with a single continuous band:
            - chm: Canopy height in meters

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Grid | HTTPValidationError | QuotaExceededDetail]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: str,
    *,
    client: AuthenticatedClient,
    body: CreateNaipChmRequest,
) -> Grid | HTTPValidationError | QuotaExceededDetail | None:
    r"""Create a grid from NAIP CHM

     # Create NAIP CHM Grid

    Creates a grid with canopy height data from the NAIP-CHM v1 canopy height
    model at ~0.6m resolution (CONUS), derived from NAIP aerial imagery.

    NAIP imagery is flown state by state, so the years available differ across
    the country and some places have several. Use
    `GET /domains/{domain_id}/grids/canopy/naip/coverage` to see which years
    cover this domain.

    ## Request Body
    - **year**: (optional) NAIP year to use. Omit it to use the latest year
      that fully covers the domain; if no single year does, each part of the
      domain uses the latest year available there. With a year, parts of the
      domain it doesn't cover are nodata, and a year that covers none of the
      domain is rejected with 422.
    - **name**: (optional) Name for the grid.
    - **description**: (optional) Description.
    - **tags**: (optional) Tags for organizing grids.

    ## Response

    Returns the created Grid resource with status \"pending\". The backend will
    fetch the data and update status to \"completed\" when ready.

    Args:
        domain_id (str):
        body (CreateNaipChmRequest): Request to create a grid from NAIP CHM.

            Returns a grid with a single continuous band:
            - chm: Canopy height in meters

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Grid | HTTPValidationError | QuotaExceededDetail
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
