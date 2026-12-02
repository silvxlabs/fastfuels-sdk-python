"""
fastfuels_sdk/v2/api.py

Client configuration for the FastFuels v2 API: API key management and the
shared HTTP client used by the wrapper modules.
"""

import os
import random
import time
from http import HTTPStatus
from typing import Optional

import httpx

from fastfuels_sdk.v2.client_library.base_url import DEFAULT_BASE_URL
from fastfuels_sdk.v2.client_library.api.users import get_me, get_me_usage
from fastfuels_sdk.v2.client_library.client import AuthenticatedClient
from fastfuels_sdk.v2.client_library.models import Quotas, Usage
from fastfuels_sdk.v2.exceptions import _extract_source_unavailable_detail, expect

_client: Optional[AuthenticatedClient] = None

# Retry policy for a 503 SOURCE_UNAVAILABLE (API Design Patterns ch. 29,
# AIP-194): exponential back-off from 1 s, doubling up to a 32 s cap, plus up
# to 1 s of jitter that is not doubled. The API creates nothing on this 503,
# so resending is safe. It sends no Retry-After, so the client picks the
# delay. The retry count stays small: an outage that outlasts a few seconds
# is reported to the caller instead of blocking the call for minutes.
_source_unavailable_retries = 3
_RETRY_INITIAL_DELAY_SECONDS = 1.0
_RETRY_MAX_DELAY_SECONDS = 32.0
_RETRY_MAX_JITTER_SECONDS = 1.0


def _retry_delay(retry: int) -> float:
    """Seconds to wait before retry number ``retry`` (0-based)."""
    delay = min(_RETRY_INITIAL_DELAY_SECONDS * 2**retry, _RETRY_MAX_DELAY_SECONDS)
    return delay + random.uniform(0, _RETRY_MAX_JITTER_SECONDS)


class _RetryingHttpxClient(httpx.Client):
    """httpx client that resends a request the API rejected with a 503
    ``SOURCE_UNAVAILABLE``. Every SDK request goes through ``send()``."""

    def send(self, request: httpx.Request, **kwargs) -> httpx.Response:
        response = super().send(request, **kwargs)
        for retry in range(_source_unavailable_retries):
            if response.status_code != HTTPStatus.SERVICE_UNAVAILABLE:
                break
            response.read()
            if _extract_source_unavailable_detail(response) is None:
                break
            response.close()
            time.sleep(_retry_delay(retry))
            response = super().send(request, **kwargs)
        return response


class _RetryingAuthenticatedClient(AuthenticatedClient):
    """Generated client whose httpx client is :class:`_RetryingHttpxClient`."""

    def get_httpx_client(self) -> httpx.Client:
        # Same as AuthenticatedClient.get_httpx_client() apart from the httpx
        # class. Overriding it, rather than calling set_httpx_client(), keeps
        # the retry on copies made by with_headers() and with_timeout():
        # attrs.evolve() starts each copy without an httpx client.
        if self._client is None:
            self._headers[self.auth_header_name] = (
                f"{self.prefix} {self.token}" if self.prefix else self.token
            )
            self._client = _RetryingHttpxClient(
                base_url=self._base_url,
                cookies=self._cookies,
                headers=self._headers,
                timeout=self._timeout,
                verify=self._verify_ssl,
                follow_redirects=self._follow_redirects,
                **self._httpx_args,
            )
        return self._client


def set_api_key(api_key: str) -> None:
    """Set the API key for the FastFuels v2 SDK.

    This invalidates the cached client, ensuring that subsequent API calls
    use the new credentials.

    Parameters
    ----------
    api_key : str
        The API key to use for authentication.
    """
    global _client
    _client = None
    os.environ["FASTFUELS_API_KEY"] = api_key


def set_source_unavailable_retries(max_retries: int) -> None:
    """Set how many times the SDK resends a request when an outside data
    source is unavailable.

    When an outside data source (USGS 3DEP, the USGS lidar catalog, or the
    LANDFIRE Product Service) does not respond, the API returns 503 with
    code ``SOURCE_UNAVAILABLE`` and creates nothing. The SDK then waits and
    sends the same request again. The wait doubles after each try (about 1,
    2, then 4 seconds, up to 32 seconds) plus up to 1 second of random
    jitter. If the last retry also fails, the call raises
    :class:`~fastfuels_sdk.v2.exceptions.SourceUnavailableException`.

    Parameters
    ----------
    max_retries : int
        Number of retries after the first attempt. The default is 3. ``0``
        turns retries off.

    Raises
    ------
    ValueError
        If ``max_retries`` is not a non-negative integer.

    Examples
    --------
    >>> import fastfuels_sdk.v2 as ff
    >>> ff.set_source_unavailable_retries(5)
    """
    global _source_unavailable_retries
    if (
        isinstance(max_retries, bool)
        or not isinstance(max_retries, int)
        or max_retries < 0
    ):
        raise ValueError("max_retries must be a non-negative integer")
    _source_unavailable_retries = max_retries


def get_client() -> Optional[AuthenticatedClient]:
    """Get the current API client, creating one if necessary.

    The API key is read from:

    1. The cached client, if :func:`set_api_key` was called
    2. The ``FASTFUELS_API_KEY`` environment variable

    Returns
    -------
    Optional[AuthenticatedClient]
        The client instance, or None if no API key is configured.
    """
    global _client

    if _client is not None:
        return _client

    # v1 and v2 are separate deployments with separate keys, but both read
    # FASTFUELS_API_KEY: running both versions in one process with different
    # keys is not a supported use case, so a single variable suffices.
    api_key = os.getenv("FASTFUELS_API_KEY")
    if not api_key:
        return None

    _client = _RetryingAuthenticatedClient(
        base_url=os.getenv("FASTFUELS_API_V2_URL", DEFAULT_BASE_URL),
        token=api_key,
        prefix="",  # raw key, not "Bearer <key>"
        auth_header_name="api-key",
        # Error translation happens in one place — exceptions.expect() on
        # sync_detailed() responses — so the generated client must hand back
        # undocumented statuses (e.g. 404) instead of raising its own
        # UnexpectedStatus.
        raise_on_unexpected_status=False,
    )

    return _client


def ensure_client() -> AuthenticatedClient:
    """Ensure an API client is configured and return it.

    Returns
    -------
    AuthenticatedClient
        The client instance.

    Raises
    ------
    RuntimeError
        If no API key is configured.
    """
    client = get_client()
    if client is None:
        raise RuntimeError(
            "FastFuels API key not configured. Please either:\n"
            "  1. Set the FASTFUELS_API_KEY environment variable, or\n"
            "  2. Call fastfuels_sdk.v2.api.set_api_key('your-api-key') "
            "before making API calls"
        )
    return client


def get_quotas() -> Quotas:
    """Return the authenticated owner's resolved quotas.

    Returns
    -------
    Quotas
        Count, concurrency, storage, dispatch, and retention limits for the
        owner authenticated by the current API key.

    Raises
    ------
    RuntimeError
        If no API key is configured.
    ApiException
        If the API request fails.
    """
    owner = expect(get_me.sync_detailed(client=ensure_client()))
    return owner.quotas


def get_usage() -> Usage:
    """Return the authenticated owner's current usage and limits.

    Returns
    -------
    Usage
        Usage for job resources, count-only resources, storage, and the
        owner's resource-retention policy.

    Raises
    ------
    RuntimeError
        If no API key is configured.
    ApiException
        If the API request fails.
    """
    return expect(get_me_usage.sync_detailed(client=ensure_client()))
