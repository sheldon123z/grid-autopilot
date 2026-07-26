"""Shared circuit breaker and retry primitives.

Provides:
- :class:`CircuitBreaker` — Three-state (CLOSED/OPEN/HALF_OPEN) async-safe circuit breaker.
- :func:`retry_with_backoff` — Generic async retry with exponential back-off + jitter.

These primitives have **zero external dependencies** (only stdlib) so any
micro-service can import them without pulling in ``httpx`` or similar.

Extracted from the chat service's ``LLMCircuitBreaker`` for reuse across
all Grid AutoPilot services.

Usage::

    from shared.utils.circuit_breaker import CircuitBreaker, retry_with_backoff

    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=30.0)

    result = await retry_with_backoff(
        "fetch_weather",
        coro_factory=lambda: fetch_weather_api(),
        circuit=cb,
        max_retries=3,
    )
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from typing import Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class CircuitBreakerError(Exception):
    """Raised when the circuit breaker is open and rejects a request."""

    def __init__(self, message: str, *, operation: str = "") -> None:
        super().__init__(message)
        self.operation = operation


class RetryExhaustedError(Exception):
    """Raised when all retry attempts are exhausted.

    Attributes:
        last_exception: The exception from the final attempt.
        attempts: Number of attempts made.
    """

    def __init__(
        self,
        message: str,
        *,
        last_exception: BaseException | None = None,
        attempts: int = 0,
    ) -> None:
        super().__init__(message)
        self.last_exception = last_exception
        self.attempts = attempts


# ---------------------------------------------------------------------------
# Circuit Breaker
# ---------------------------------------------------------------------------


class CircuitState(StrEnum):
    """Three states of a circuit breaker."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    """Async-safe circuit breaker with configurable thresholds.

    The breaker transitions through three states:

    - **CLOSED** (normal): Requests pass through. Failures are counted.
    - **OPEN** (tripped): Requests are rejected immediately.
      After *recovery_timeout* seconds the breaker moves to HALF_OPEN.
    - **HALF_OPEN** (probing): One probe request is allowed.
      On success → CLOSED; on failure → OPEN.

    Args:
        failure_threshold: Consecutive failures before the circuit opens.
        recovery_timeout: Seconds before transitioning from OPEN → HALF_OPEN.
        name: Optional human-readable label for log messages.
    """

    failure_threshold: int = 5
    recovery_timeout: float = 60.0
    name: str = ""

    # --- internal state (not part of the public API) ---
    _failure_count: int = field(default=0, init=False, repr=False)
    _last_failure_time: float = field(default=0.0, init=False, repr=False)
    _state: CircuitState = field(default=CircuitState.CLOSED, init=False, repr=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)
    _half_open_allowed: bool = field(default=True, init=False, repr=False)

    @property
    def state(self) -> CircuitState:
        return self._state

    @property
    def failure_count(self) -> int:
        return self._failure_count

    def _label(self) -> str:
        return f"[{self.name}] " if self.name else ""

    async def record_success(self) -> None:
        """Record a successful operation, resetting the breaker to CLOSED."""
        async with self._lock:
            self._failure_count = 0
            self._state = CircuitState.CLOSED
            self._half_open_allowed = True

    async def record_failure(self) -> None:
        """Record a failed operation, potentially tripping the breaker."""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            if self._failure_count >= self.failure_threshold:
                self._state = CircuitState.OPEN
                logger.warning(
                    "%sCircuit breaker OPEN after %d failures",
                    self._label(),
                    self._failure_count,
                )

    async def can_proceed(self) -> bool:
        """Check whether a request is allowed to proceed."""
        async with self._lock:
            if self._state == CircuitState.CLOSED:
                return True

            if self._state == CircuitState.OPEN:
                elapsed = time.time() - self._last_failure_time
                if elapsed >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_allowed = True
                    logger.info(
                        "%sCircuit breaker entering HALF_OPEN",
                        self._label(),
                    )
                    return True
                return False

            # HALF_OPEN — allow one probe request
            if self._half_open_allowed:
                self._half_open_allowed = False
                return True
            return False

    async def reset(self) -> None:
        """Force-reset the breaker to CLOSED (useful in tests)."""
        async with self._lock:
            self._failure_count = 0
            self._last_failure_time = 0.0
            self._state = CircuitState.CLOSED
            self._half_open_allowed = True


# ---------------------------------------------------------------------------
# Retry Helper
# ---------------------------------------------------------------------------


async def retry_with_backoff(
    operation: str,
    coro_factory: Callable[[], Awaitable[T]],
    *,
    circuit: CircuitBreaker | None = None,
    max_retries: int = 3,
    initial_delay: float = 0.5,
    max_delay: float = 30.0,
    jitter: bool = True,
    retryable: Callable[[BaseException], bool] | None = None,
) -> T:
    """Execute *coro_factory()* with retry, back-off, and optional circuit breaker.

    This is a **generic** retry helper — it knows nothing about HTTP or any
    particular protocol.  The caller decides what counts as retryable via the
    *retryable* predicate (defaults to retrying all exceptions).

    Args:
        operation: Human-readable name for logging.
        coro_factory: Zero-arg async callable that produces the result.
        circuit: Optional :class:`CircuitBreaker` instance.
        max_retries: Maximum number of attempts (must be >= 1).
        initial_delay: Base delay (seconds) before first retry.
        max_delay: Upper cap on delay (seconds).
        jitter: Add random jitter (0-25%) to the delay.
        retryable: Predicate ``(exc) -> bool`` that decides whether an
            exception is worth retrying.  Defaults to ``lambda _: True``.

    Returns:
        The value returned by *coro_factory*.

    Raises:
        CircuitBreakerError: If the circuit breaker is open.
        RetryExhaustedError: If all retries are exhausted.
    """
    if circuit is not None and not await circuit.can_proceed():
        raise CircuitBreakerError(
            f"Circuit open, rejecting: {operation}",
            operation=operation,
        )

    should_retry = retryable or (lambda _: True)
    last_exc: BaseException | None = None

    for attempt in range(max_retries):
        try:
            result = await coro_factory()
            if circuit is not None:
                await circuit.record_success()
            return result

        except Exception as exc:
            last_exc = exc

            if circuit is not None:
                await circuit.record_failure()

            if not should_retry(exc):
                raise

            if attempt < max_retries - 1:
                delay = min(initial_delay * (2**attempt), max_delay)
                if jitter:
                    delay += delay * random.uniform(0, 0.25)
                logger.warning(
                    "%s retry %d/%d after %.1fs: %s",
                    operation,
                    attempt + 1,
                    max_retries,
                    delay,
                    exc,
                )
                await asyncio.sleep(delay)

    raise RetryExhaustedError(
        f"All {max_retries} retries exhausted for {operation}",
        last_exception=last_exc,
        attempts=max_retries,
    )
