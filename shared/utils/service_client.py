"""Shared HTTP service client with built-in resilience.

Provides:
- :class:`ServiceClient` — Async httpx base class with retry and circuit breaker.

The circuit breaker and retry primitives live in :mod:`shared.utils.circuit_breaker`
and can be used independently of httpx.  This module adds HTTP-specific error
classification on top.

Usage::

    from shared.utils.service_client import ServiceClient

    class MyClient(ServiceClient):
        async def get_status(self) -> dict:
            resp = await self.get("/status")
            return resp.json()

    client = MyClient(base_url="http://svc:8000", max_retries=3)
    await client.get_status()
    await client.close()
"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Any, Optional

import httpx

from .circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerError,
    CircuitState,
    RetryExhaustedError,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# HTTP-specific Errors
# ---------------------------------------------------------------------------

class ServiceClientError(Exception):
    """Base exception for HTTP service client errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class ServiceUnavailableError(ServiceClientError):
    """Raised when the circuit breaker is open."""
    pass


class RateLimitError(ServiceClientError):
    """Raised on HTTP 429."""
    pass


# ---------------------------------------------------------------------------
# HTTP-aware Retry Helper
# ---------------------------------------------------------------------------

async def http_retry_with_backoff(
    operation: str,
    coro_factory,
    circuit: Optional[CircuitBreaker] = None,
    max_retries: int = 3,
    initial_delay: float = 0.5,
    max_delay: float = 30.0,
    jitter: bool = True,
) -> httpx.Response:
    """Execute *coro_factory()* with HTTP-aware retry and circuit breaker.

    Unlike :func:`circuit_breaker.retry_with_backoff`, this function
    understands httpx exception types and classifies HTTP status codes
    into retryable / non-retryable categories.
    """
    if circuit is not None and not await circuit.can_proceed():
        raise ServiceUnavailableError(
            f"Service unavailable (circuit open) for: {operation}",
            status_code=503,
        )

    last_exc: Optional[ServiceClientError] = None

    for attempt in range(max_retries):
        try:
            result = await coro_factory()
            if circuit is not None:
                await circuit.record_success()
            return result

        except httpx.TimeoutException as e:
            last_exc = ServiceClientError(
                f"Timeout during {operation}: {e}",
                status_code=408,
                retryable=True,
            )
        except httpx.ConnectError as e:
            last_exc = ServiceClientError(
                f"Connection failed for {operation}: {e}",
                status_code=503,
                retryable=True,
            )
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429:
                last_exc = RateLimitError(
                    f"Rate limited for {operation}",
                    status_code=429,
                    retryable=True,
                )
            elif status >= 500:
                last_exc = ServiceClientError(
                    f"Server error {status} for {operation}: "
                    f"{e.response.text[:200]}",
                    status_code=status,
                    retryable=True,
                )
            else:
                # 4xx (non-429) — not retryable
                if circuit is not None:
                    await circuit.record_failure()
                raise ServiceClientError(
                    f"Client error {status} for {operation}: "
                    f"{e.response.text[:200]}",
                    status_code=status,
                    retryable=False,
                ) from e

        if circuit is not None:
            await circuit.record_failure()

        if attempt < max_retries - 1 and last_exc and last_exc.retryable:
            delay = min(initial_delay * (2 ** attempt), max_delay)
            if jitter:
                delay += delay * random.uniform(0, 0.25)
            logger.warning(
                "%s retry %d/%d after %.1fs: %s",
                operation,
                attempt + 1,
                max_retries,
                delay,
                last_exc,
            )
            await asyncio.sleep(delay)

    raise last_exc or ServiceClientError(
        f"All {max_retries} retries exhausted for {operation}",
        retryable=False,
    )


# Re-export circuit breaker types for backward compatibility
__all__ = [
    "CircuitBreaker",
    "CircuitBreakerError",
    "CircuitState",
    "RetryExhaustedError",
    "ServiceClient",
    "ServiceClientError",
    "ServiceUnavailableError",
    "RateLimitError",
    "http_retry_with_backoff",
]


# ---------------------------------------------------------------------------
# Base Service Client
# ---------------------------------------------------------------------------

class ServiceClient:
    """Async HTTP client with built-in retry and circuit breaker.

    Sub-classes override :pyattr:`base_url` or pass it to ``__init__``
    and then call :meth:`request` or :meth:`get` / :meth:`post` helpers.

    Example::

        class MyServiceClient(ServiceClient):
            async def get_status(self) -> dict:
                resp = await self.get("/status")
                return resp.json()

        client = MyServiceClient(base_url="http://svc:8000", max_retries=3)
        status = await client.get_status()
        await client.close()
    """

    def __init__(
        self,
        base_url: str = "",
        *,
        max_retries: int = 3,
        connect_timeout: float = 5.0,
        read_timeout: float = 30.0,
        write_timeout: float = 10.0,
        pool_timeout: float = 30.0,
        circuit_failure_threshold: int = 5,
        circuit_recovery_timeout: float = 60.0,
        headers: Optional[dict[str, str]] = None,
    ) -> None:
        timeout = httpx.Timeout(
            connect=connect_timeout,
            read=read_timeout,
            write=write_timeout,
            pool=pool_timeout,
        )
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers=headers or {},
        )
        self._circuit = CircuitBreaker(
            failure_threshold=circuit_failure_threshold,
            recovery_timeout=circuit_recovery_timeout,
        )
        self._max_retries = max_retries

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()

    @property
    def circuit_state(self) -> CircuitState:
        return self._circuit.state

    async def request(
        self,
        method: str,
        path: str,
        *,
        operation: Optional[str] = None,
        **kwargs: Any,
    ) -> httpx.Response:
        """Send an HTTP request with retry and circuit breaker.

        Args:
            method: HTTP method (GET, POST, ...).
            path: URL path (appended to base_url).
            operation: Label for logging; defaults to ``"METHOD /path"``.
            **kwargs: Forwarded to ``httpx.AsyncClient.request``.

        Returns:
            ``httpx.Response`` (status already checked via raise_for_status).
        """
        op = operation or f"{method.upper()} {path}"

        async def _do() -> httpx.Response:
            resp = await self._http.request(method, path, **kwargs)
            resp.raise_for_status()
            return resp

        return await http_retry_with_backoff(
            operation=op,
            coro_factory=_do,
            circuit=self._circuit,
            max_retries=self._max_retries,
        )

    # Convenience helpers
    async def get(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("PUT", path, **kwargs)

    async def delete(self, path: str, **kwargs: Any) -> httpx.Response:
        return await self.request("DELETE", path, **kwargs)
