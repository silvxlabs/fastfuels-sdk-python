"""Offline tests for building JobFailedError from a generated JobError."""

import pytest

from fastfuels_sdk.v2._jobs import _job_failed_error
from fastfuels_sdk.v2.client_library.models import JobError


class _Resource:
    id = "grid-id"


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"code": "SOURCE_UNAVAILABLE", "message": "m", "retryable": True}, True),
        ({"code": "SOURCE_GRID_NOT_FOUND", "message": "m", "retryable": False}, False),
        # Job documents written before the API added ``retryable``
        ({"code": "SOURCE_GRID_NOT_FOUND", "message": "m"}, False),
    ],
)
def test_job_failed_error_exposes_retryable(payload, expected):
    error = _job_failed_error(_Resource(), JobError.from_dict(payload))

    assert error.retryable is expected
    assert error.code == payload["code"]


def test_job_failed_error_without_detail_is_not_retryable():
    assert _job_failed_error(_Resource(), None).retryable is False
