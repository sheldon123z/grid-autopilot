"""
Retry pattern with exponential backoff and jitter.

Provides automatic retry for transient failures.
"""

import asyncio
import logging
import random
from collections.abc import Callable
from functools import wraps
from typing import Type, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class RetryConfig:
    """
    Configuration for retry behavior.

    Attributes:
        max_attempts: Maximum number of attempts (including initial)
        base_delay_seconds: Initial delay between retries
        max_delay_seconds: Maximum delay cap
        exponential_base: Base for exponential backoff
        jitter: Whether to add random jitter
        retryable_exceptions: Tuple of exceptions to retry on
    """

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay_seconds: float = 1.0,
        max_delay_seconds: float = 30.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay_seconds
        self.max_delay = max_delay_seconds
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions


def calculate_delay(attempt: int, config: RetryConfig) -> float:
    """
    Calculate delay with exponential backoff and optional jitter.

    Args:
        attempt: Current attempt number (0-indexed)
        config: Retry configuration

    Returns:
        Delay in seconds before next retry
    """
    # Exponential backoff: base * (exponential_base ^ attempt)
    delay = min(
        config.base_delay * (config.exponential_base**attempt),
        config.max_delay,
    )

    if config.jitter:
        # Add random jitter: multiply by random factor between 0.5 and 1.5
        jitter_factor = 0.5 + random.random()
        delay = delay * jitter_factor

    return delay


async def retry_async(
    func: Callable[..., T],
    config: RetryConfig | None = None,
    *args,
    **kwargs,
) -> T:
    """
    Execute async function with retry logic.

    Args:
        func: Async function to execute
        config: Retry configuration
        *args: Positional arguments for func
        **kwargs: Keyword arguments for func

    Returns:
        Function result

    Raises:
        Last exception if all retries exhausted
    """
    config = config or RetryConfig()
    last_exception: Exception | None = None
    func_name = getattr(func, "__name__", str(func))

    for attempt in range(config.max_attempts):
        try:
            return await func(*args, **kwargs)

        except config.retryable_exceptions as e:
            last_exception = e

            if attempt < config.max_attempts - 1:
                delay = calculate_delay(attempt, config)
                logger.warning(
                    f"Attempt {attempt + 1}/{config.max_attempts} for '{func_name}' "
                    f"failed: {type(e).__name__}: {e}. Retrying in {delay:.2f}s"
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    f"All {config.max_attempts} attempts for '{func_name}' failed. "
                    f"Last error: {type(e).__name__}: {e}"
                )

    # Should not reach here, but just in case
    if last_exception:
        raise last_exception
    raise RuntimeError(f"Retry logic error for {func_name}")


def with_retry(config: RetryConfig | None = None):
    """
    Decorator for async functions with retry logic.

    Usage:
        @with_retry(RetryConfig(max_attempts=5))
        async def fetch_data():
            return await client.get("/data")

    Args:
        config: Retry configuration

    Returns:
        Decorator function
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await retry_async(func, config, *args, **kwargs)

        return wrapper

    return decorator


# Convenience retry configs for common use cases

# Quick retry for fast operations
QUICK_RETRY = RetryConfig(
    max_attempts=3,
    base_delay_seconds=0.5,
    max_delay_seconds=5.0,
)

# Standard retry for API calls
STANDARD_RETRY = RetryConfig(
    max_attempts=3,
    base_delay_seconds=1.0,
    max_delay_seconds=30.0,
)

# Patient retry for slow services
PATIENT_RETRY = RetryConfig(
    max_attempts=5,
    base_delay_seconds=2.0,
    max_delay_seconds=60.0,
)

# Network-specific retry (only network errors)
NETWORK_RETRY = RetryConfig(
    max_attempts=3,
    base_delay_seconds=1.0,
    max_delay_seconds=10.0,
    retryable_exceptions=(
        ConnectionError,
        TimeoutError,
        OSError,
    ),
)
