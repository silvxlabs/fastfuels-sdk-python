"""Tests for v2 client configuration and owner-scoped API helpers."""

import json
from http import HTTPStatus

import httpx
import pytest

import fastfuels_sdk.v2 as ff
import fastfuels_sdk.v2.api as api
import fastfuels_sdk.v2.grids as grids
from fastfuels_sdk.v2.client_library.models import (
    CountUsage,
    JobResourceUsage,
    Quotas,
    Usage,
    UsageCount,
    UsageLifecycle,
    UsageStorage,
    UserMeResponse,
    UserMeResponseKind,
)
from fastfuels_sdk.v2.client_library.types import Response
from fastfuels_sdk.v2.exceptions import ServiceException, SourceUnavailableException


def _response(parsed):
    return Response(
        status_code=HTTPStatus.OK,
        content=b"",
        headers={},
        parsed=parsed,
    )


def test_get_quotas_returns_authenticated_owner_quotas(monkeypatch):
    client = object()
    quotas = Quotas(max_active_grids=3)
    owner = UserMeResponse(
        id="owner-id",
        kind=UserMeResponseKind.USER,
        tier="standard",
        quotas=quotas,
    )
    monkeypatch.setattr(api, "ensure_client", lambda: client)
    monkeypatch.setattr(
        api.get_me,
        "sync_detailed",
        lambda *, client: _response(owner),
    )

    assert ff.get_quotas() is quotas


def test_get_usage_returns_authenticated_owner_usage(monkeypatch):
    client = object()
    count = UsageCount(usage=1, limit=10)
    storage = UsageStorage(usage_bytes=1024, limit_bytes=2048)
    job_usage = JobResourceUsage(active=count, total=count, storage=storage)
    count_usage = CountUsage(total=count)
    usage = Usage(
        grids=job_usage,
        exports=job_usage,
        inventories=job_usage,
        features=job_usage,
        pointclouds=job_usage,
        domains=count_usage,
        applications=count_usage,
        api_keys=count_usage,
        lifecycle=UsageLifecycle(
            resource_ttl_days=180,
            failed_resource_ttl_days=14,
        ),
    )
    monkeypatch.setattr(api, "ensure_client", lambda: client)
    monkeypatch.setattr(
        api.get_me_usage,
        "sync_detailed",
        lambda *, client: _response(usage),
    )

    assert ff.get_usage() is usage


SOURCE_UNAVAILABLE_BODY = {
    "detail": {
        "code": "SOURCE_UNAVAILABLE",
        "source": "usgs_tnm",
        "message": "The USGS National Map did not respond. Try again shortly.",
    }
}

COVERAGE_BODY = {"resolution": 10, "available": True, "tile_count": 1, "tiles": []}


@pytest.fixture
def sleeps(monkeypatch):
    """Record retry delays instead of sleeping, and restore the retry count."""
    recorded = []
    monkeypatch.setattr(api.time, "sleep", recorded.append)
    monkeypatch.setattr(
        api, "_source_unavailable_retries", api._source_unavailable_retries
    )
    return recorded


def _mock_client(monkeypatch, responses):
    """Point the SDK at a retrying client that answers from ``responses``."""
    requests = []

    def handler(request):
        requests.append(request)
        status, body = responses[len(requests) - 1]
        return httpx.Response(status, content=body)

    client = api._RetryingAuthenticatedClient(
        base_url="https://api.test",
        token="key",
        prefix="",
        auth_header_name="api-key",
        raise_on_unexpected_status=False,
        httpx_args={"transport": httpx.MockTransport(handler)},
    )
    monkeypatch.setattr(grids, "ensure_client", lambda: client)
    return requests


def _source_unavailable():
    return 503, json.dumps(SOURCE_UNAVAILABLE_BODY).encode()


def test_source_unavailable_is_retried_until_success(monkeypatch, sleeps):
    requests = _mock_client(
        monkeypatch,
        [
            _source_unavailable(),
            _source_unavailable(),
            (200, json.dumps(COVERAGE_BODY)),
        ],
    )

    coverage = grids.check_3dep_coverage("domain-id", resolution_m=10)

    assert coverage.available is True
    assert len(requests) == 3
    assert len(sleeps) == 2
    assert 1 <= sleeps[0] <= 2
    assert 2 <= sleeps[1] <= 3


def test_source_unavailable_raises_after_max_retries(monkeypatch, sleeps):
    requests = _mock_client(monkeypatch, [_source_unavailable()] * 4)

    with pytest.raises(SourceUnavailableException) as exc_info:
        grids.check_3dep_coverage("domain-id", resolution_m=10)

    assert exc_info.value.source == "usgs_tnm"
    assert len(requests) == 4
    assert len(sleeps) == 3
    assert 4 <= sleeps[2] <= 5


def test_other_503_is_not_retried(monkeypatch, sleeps):
    requests = _mock_client(monkeypatch, [(503, b'{"detail": "Service Unavailable"}')])

    with pytest.raises(ServiceException) as exc_info:
        grids.check_3dep_coverage("domain-id")

    assert type(exc_info.value) is ServiceException
    assert len(requests) == 1
    assert sleeps == []


@pytest.mark.parametrize(
    "status, content",
    [
        (503, b"<html>Service Unavailable</html>"),
        (503, b'{"detail": {"code": "OTHER", "source": "lfps", "message": "x"}}'),
        (500, json.dumps(SOURCE_UNAVAILABLE_BODY).encode()),
    ],
)
def test_retry_applies_only_to_source_unavailable(status, content, sleeps):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, content=content)

    client = api._RetryingHttpxClient(
        base_url="https://api.test", transport=httpx.MockTransport(handler)
    )

    assert client.get("/grids").status_code == status
    assert len(calls) == 1
    assert sleeps == []


def test_set_source_unavailable_retries_zero_turns_retries_off(monkeypatch, sleeps):
    requests = _mock_client(monkeypatch, [_source_unavailable()])

    ff.set_source_unavailable_retries(0)
    with pytest.raises(SourceUnavailableException):
        grids.check_3dep_coverage("domain-id")

    assert len(requests) == 1
    assert sleeps == []


@pytest.mark.parametrize("value", [-1, 1.5, True, "3"])
def test_set_source_unavailable_retries_rejects_invalid_values(value, sleeps):
    with pytest.raises(ValueError):
        ff.set_source_unavailable_retries(value)


def test_retry_resends_the_same_request_body(sleeps):
    bodies = []

    def handler(request):
        bodies.append(request.read())
        if len(bodies) == 1:
            status, content = _source_unavailable()
            return httpx.Response(status, content=content)
        return httpx.Response(201, json={})

    client = api._RetryingHttpxClient(
        base_url="https://api.test", transport=httpx.MockTransport(handler)
    )
    response = client.post("/grids", json={"name": "grid"})

    assert response.status_code == 201
    assert bodies == [b'{"name":"grid"}'] * 2


def test_get_client_builds_a_retrying_client(monkeypatch):
    monkeypatch.setattr(api, "_client", None)
    monkeypatch.setenv("FASTFUELS_API_KEY", "key")

    client = api.get_client()

    assert isinstance(client.get_httpx_client(), api._RetryingHttpxClient)
    copy = client.with_headers({"x-test": "1"})
    assert isinstance(copy.get_httpx_client(), api._RetryingHttpxClient)
    assert copy.get_httpx_client().headers["api-key"] == "key"
