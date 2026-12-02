from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.export import Export
from ...models.export_feature_request import ExportFeatureRequest
from ...models.feature_export_format import FeatureExportFormat
from ...models.http_validation_error import HTTPValidationError
from ...models.quota_exceeded_detail import QuotaExceededDetail
from ...types import Response


def _get_kwargs(
    domain_id: str,
    feature_id: str,
    format_: FeatureExportFormat,
    *,
    body: ExportFeatureRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v2/domains/{domain_id}/features/{feature_id}/exports/{format_}".format(
            domain_id=quote(str(domain_id), safe=""),
            feature_id=quote(str(feature_id), safe=""),
            format_=quote(str(format_), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Export | HTTPValidationError | QuotaExceededDetail | None:
    if response.status_code == 201:
        response_201 = Export.from_dict(response.json())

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
) -> Response[Export | HTTPValidationError | QuotaExceededDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: str,
    feature_id: str,
    format_: FeatureExportFormat,
    *,
    client: AuthenticatedClient,
    body: ExportFeatureRequest,
) -> Response[Export | HTTPValidationError | QuotaExceededDetail]:
    """Export a feature

     Export a feature to the specified format.

    Supported formats:

    - `parquet`: the feature as GeoParquet, zipped.
    - `geopackage`: a GeoPackage (`.gpkg`) file.
    - `geodatabase`: an Esri file geodatabase (`.gdb`), zipped. Integer
      columns are 64-bit, which ArcGIS Pro 3.2 or later can read.
    - `shapefile`: a Shapefile, zipped. The format limits column names to 10
      characters, so longer names are shortened.

    The feature must belong to this domain and have status `completed`.

    Returns an Export resource with status `pending`. Poll
    `GET /exports/{export_id}` until status is `completed` to get the
    signed download URL.

    Args:
        domain_id (str):
        feature_id (str):
        format_ (FeatureExportFormat): Supported feature export formats.
        body (ExportFeatureRequest): Request body for creating a feature export.

            Used at: POST /domains/{domain_id}/features/{feature_id}/exports/{format}

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Export | HTTPValidationError | QuotaExceededDetail]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        feature_id=feature_id,
        format_=format_,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: str,
    feature_id: str,
    format_: FeatureExportFormat,
    *,
    client: AuthenticatedClient,
    body: ExportFeatureRequest,
) -> Export | HTTPValidationError | QuotaExceededDetail | None:
    """Export a feature

     Export a feature to the specified format.

    Supported formats:

    - `parquet`: the feature as GeoParquet, zipped.
    - `geopackage`: a GeoPackage (`.gpkg`) file.
    - `geodatabase`: an Esri file geodatabase (`.gdb`), zipped. Integer
      columns are 64-bit, which ArcGIS Pro 3.2 or later can read.
    - `shapefile`: a Shapefile, zipped. The format limits column names to 10
      characters, so longer names are shortened.

    The feature must belong to this domain and have status `completed`.

    Returns an Export resource with status `pending`. Poll
    `GET /exports/{export_id}` until status is `completed` to get the
    signed download URL.

    Args:
        domain_id (str):
        feature_id (str):
        format_ (FeatureExportFormat): Supported feature export formats.
        body (ExportFeatureRequest): Request body for creating a feature export.

            Used at: POST /domains/{domain_id}/features/{feature_id}/exports/{format}

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Export | HTTPValidationError | QuotaExceededDetail
    """

    return sync_detailed(
        domain_id=domain_id,
        feature_id=feature_id,
        format_=format_,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: str,
    feature_id: str,
    format_: FeatureExportFormat,
    *,
    client: AuthenticatedClient,
    body: ExportFeatureRequest,
) -> Response[Export | HTTPValidationError | QuotaExceededDetail]:
    """Export a feature

     Export a feature to the specified format.

    Supported formats:

    - `parquet`: the feature as GeoParquet, zipped.
    - `geopackage`: a GeoPackage (`.gpkg`) file.
    - `geodatabase`: an Esri file geodatabase (`.gdb`), zipped. Integer
      columns are 64-bit, which ArcGIS Pro 3.2 or later can read.
    - `shapefile`: a Shapefile, zipped. The format limits column names to 10
      characters, so longer names are shortened.

    The feature must belong to this domain and have status `completed`.

    Returns an Export resource with status `pending`. Poll
    `GET /exports/{export_id}` until status is `completed` to get the
    signed download URL.

    Args:
        domain_id (str):
        feature_id (str):
        format_ (FeatureExportFormat): Supported feature export formats.
        body (ExportFeatureRequest): Request body for creating a feature export.

            Used at: POST /domains/{domain_id}/features/{feature_id}/exports/{format}

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Export | HTTPValidationError | QuotaExceededDetail]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        feature_id=feature_id,
        format_=format_,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: str,
    feature_id: str,
    format_: FeatureExportFormat,
    *,
    client: AuthenticatedClient,
    body: ExportFeatureRequest,
) -> Export | HTTPValidationError | QuotaExceededDetail | None:
    """Export a feature

     Export a feature to the specified format.

    Supported formats:

    - `parquet`: the feature as GeoParquet, zipped.
    - `geopackage`: a GeoPackage (`.gpkg`) file.
    - `geodatabase`: an Esri file geodatabase (`.gdb`), zipped. Integer
      columns are 64-bit, which ArcGIS Pro 3.2 or later can read.
    - `shapefile`: a Shapefile, zipped. The format limits column names to 10
      characters, so longer names are shortened.

    The feature must belong to this domain and have status `completed`.

    Returns an Export resource with status `pending`. Poll
    `GET /exports/{export_id}` until status is `completed` to get the
    signed download URL.

    Args:
        domain_id (str):
        feature_id (str):
        format_ (FeatureExportFormat): Supported feature export formats.
        body (ExportFeatureRequest): Request body for creating a feature export.

            Used at: POST /domains/{domain_id}/features/{feature_id}/exports/{format}

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Export | HTTPValidationError | QuotaExceededDetail
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            feature_id=feature_id,
            format_=format_,
            client=client,
            body=body,
        )
    ).parsed
