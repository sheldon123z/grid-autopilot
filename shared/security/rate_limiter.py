"""
Rate Limiter Module

Provides user-level rate limiting for API endpoints using a sliding window
algorithm with in-memory storage (upgradable to Redis for multi-instance).

Default limits:
- Chat messages: 60/min
- Agent runs: 10/min
- General API: 100/min

Usage with FastAPI:
    ```python
    from shared.security.rate_limiter import RateLimiter, rate_limit

    # As a dependency
    @app.post("/chat/messages")
    async def send_message(
        current_user: TokenData = Depends(get_current_user),
        _: None = Depends(rate_limit("chat", 60, 60)),
    ):
        ...

    # As middleware (applied globally)
    app.add_middleware(RateLimitMiddleware, limiter=get_rate_limiter())
    ```
"""

import asyncio
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """Configuration for a rate limit rule."""

    name: str
    max_requests: int
    window_seconds: int
    burst_multiplier: float = 1.5  # Allow short bursts up to this multiplier

    @property
    def burst_limit(self) -> int:
        """Maximum burst capacity."""
        return int(self.max_requests * self.burst_multiplier)


# Default rate limit configurations
DEFAULT_LIMITS = {
    "chat": RateLimitConfig(name="chat", max_requests=60, window_seconds=60),
    "agent": RateLimitConfig(name="agent", max_requests=10, window_seconds=60),
    "api": RateLimitConfig(name="api", max_requests=100, window_seconds=60),
    "upload": RateLimitConfig(name="upload", max_requests=10, window_seconds=60),
    "websocket": RateLimitConfig(name="websocket", max_requests=5, window_seconds=60),
}


@dataclass
class _SlidingWindowEntry:
    """Internal entry for sliding window rate tracking."""

    timestamps: list = field(default_factory=list)


class RateLimiter:
    """In-memory sliding window rate limiter.

    Uses a sliding window algorithm to track request counts per user per
    rate limit category. Expired entries are cleaned up periodically.

    Thread-safe via asyncio.Lock for concurrent request handling.
    """

    def __init__(
        self,
        limits: Optional[dict[str, RateLimitConfig]] = None,
        cleanup_interval_seconds: int = 300,
    ) -> None:
        """Initialize the rate limiter.

        Args:
            limits: Rate limit configurations by category name.
                    Defaults to DEFAULT_LIMITS.
            cleanup_interval_seconds: How often to clean up expired entries.
        """
        self._limits = limits or DEFAULT_LIMITS.copy()
        self._cleanup_interval = cleanup_interval_seconds

        # Storage: {category: {user_id: _SlidingWindowEntry}}
        self._windows: dict[str, dict[str, _SlidingWindowEntry]] = defaultdict(
            lambda: defaultdict(_SlidingWindowEntry)
        )
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None

    def add_limit(self, config: RateLimitConfig) -> None:
        """Add or update a rate limit configuration.

        Args:
            config: The rate limit configuration to add
        """
        self._limits[config.name] = config

    async def check(self, category: str, user_id: str) -> tuple[bool, dict[str, int]]:
        """Check if a request is allowed under the rate limit.

        Args:
            category: Rate limit category (e.g., "chat", "agent", "api")
            user_id: The user making the request

        Returns:
            Tuple of (allowed: bool, headers: dict) where headers contains
            rate limit information for the response.

        Raises:
            ValueError: If the category is not configured
        """
        config = self._limits.get(category)
        if not config:
            # Unknown category - allow but log
            logger.warning("Unknown rate limit category: %s", category)
            return True, {}

        now = time.monotonic()
        window_start = now - config.window_seconds

        async with self._lock:
            entry = self._windows[category][user_id]

            # Remove expired timestamps
            entry.timestamps = [
                ts for ts in entry.timestamps if ts > window_start
            ]

            current_count = len(entry.timestamps)
            remaining = max(0, config.max_requests - current_count)

            headers = {
                "X-RateLimit-Limit": config.max_requests,
                "X-RateLimit-Remaining": remaining,
                "X-RateLimit-Reset": int(now + config.window_seconds),
                "X-RateLimit-Category": category,
            }

            if current_count >= config.max_requests:
                # Calculate retry-after based on oldest timestamp in window
                if entry.timestamps:
                    retry_after = int(
                        entry.timestamps[0] + config.window_seconds - now
                    ) + 1
                    headers["Retry-After"] = max(1, retry_after)
                else:
                    headers["Retry-After"] = config.window_seconds

                logger.warning(
                    "Rate limit exceeded: user=%s category=%s count=%d limit=%d",
                    user_id,
                    category,
                    current_count,
                    config.max_requests,
                )
                return False, headers

            # Record the request
            entry.timestamps.append(now)
            headers["X-RateLimit-Remaining"] = remaining - 1

            return True, headers

    async def start_cleanup(self) -> None:
        """Start the periodic cleanup task for expired entries."""
        if self._cleanup_task is not None:
            return
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop_cleanup(self) -> None:
        """Stop the periodic cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None

    async def _cleanup_loop(self) -> None:
        """Periodically clean up expired entries to prevent memory growth."""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Rate limiter cleanup error: %s", e)

    async def _cleanup_expired(self) -> None:
        """Remove entries with no recent timestamps."""
        now = time.monotonic()

        async with self._lock:
            for category, users in list(self._windows.items()):
                config = self._limits.get(category)
                if not config:
                    continue

                window_start = now - config.window_seconds
                expired_users = []

                for user_id, entry in users.items():
                    entry.timestamps = [
                        ts for ts in entry.timestamps if ts > window_start
                    ]
                    if not entry.timestamps:
                        expired_users.append(user_id)

                for user_id in expired_users:
                    del users[user_id]

    def get_stats(self) -> dict[str, int]:
        """Get current rate limiter statistics.

        Returns:
            Dict with tracked user counts per category
        """
        return {
            category: len(users)
            for category, users in self._windows.items()
        }


# =========================================================================
# FastAPI Integration
# =========================================================================


def rate_limit(category: str, max_requests: int = 0, window_seconds: int = 0):
    """FastAPI dependency factory for rate limiting.

    If max_requests and window_seconds are 0, uses the default config
    for the given category.

    Args:
        category: Rate limit category name
        max_requests: Override max requests (0 = use default)
        window_seconds: Override window (0 = use default)

    Returns:
        FastAPI dependency function

    Usage:
        ```python
        @app.post("/chat/messages")
        async def send_message(
            current_user: TokenData = Depends(get_current_user),
            _: None = Depends(rate_limit("chat")),
        ):
            ...
        ```
    """
    async def _check_rate_limit(request: Request) -> None:
        limiter = get_rate_limiter()

        # Register custom limit if provided
        if max_requests > 0 and window_seconds > 0:
            limiter.add_limit(
                RateLimitConfig(
                    name=category,
                    max_requests=max_requests,
                    window_seconds=window_seconds,
                )
            )

        # Extract user_id from request state (set by auth middleware)
        user_id = getattr(request.state, "user_id", None)
        if user_id is None:
            # Fall back to IP-based limiting for unauthenticated requests
            user_id = f"ip:{request.client.host}" if request.client else "ip:unknown"

        allowed, headers = await limiter.check(category, user_id)

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {category}. "
                       f"Try again in {headers.get('Retry-After', 60)} seconds.",
                headers={k: str(v) for k, v in headers.items()},
            )

    return _check_rate_limit


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Global rate limit middleware for general API requests.

    Applies the "api" rate limit category to all requests.
    Specific endpoints can have tighter limits via the rate_limit dependency.
    """

    def __init__(self, app, limiter: Optional["RateLimiter"] = None) -> None:
        super().__init__(app)
        self._limiter = limiter or get_rate_limiter()

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip rate limiting for health checks and static files
        if request.url.path in ("/health", "/metrics", "/docs", "/openapi.json"):
            return await call_next(request)

        # Extract user_id
        user_id = getattr(request.state, "user_id", None)
        if user_id is None:
            user_id = f"ip:{request.client.host}" if request.client else "ip:unknown"

        allowed, headers = await self._limiter.check("api", user_id)

        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded. Please slow down.",
                    "retry_after": headers.get("Retry-After", 60),
                },
                headers={k: str(v) for k, v in headers.items()},
            )

        response = await call_next(request)

        # Add rate limit headers to response
        for key, value in headers.items():
            response.headers[key] = str(value)

        return response


# =========================================================================
# Global Instance
# =========================================================================

_rate_limiter: Optional[RateLimiter] = None


def get_rate_limiter() -> RateLimiter:
    """Get the global rate limiter instance.

    Returns:
        The global RateLimiter instance (creates one if needed)
    """
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


def init_rate_limiter(
    limits: Optional[dict[str, RateLimitConfig]] = None,
) -> RateLimiter:
    """Initialize the global rate limiter with custom configuration.

    Args:
        limits: Custom rate limit configurations

    Returns:
        The initialized RateLimiter instance
    """
    global _rate_limiter
    _rate_limiter = RateLimiter(limits=limits)
    return _rate_limiter
