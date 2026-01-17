"""
Rate limiter with Redis support for production and in-memory fallback for development.

For production, set REDIS_URL environment variable.
For development, uses in-memory rate limiting (not distributed).
"""
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class BaseRateLimiter(ABC):
    """Abstract base class for rate limiters."""

    @abstractmethod
    def is_allowed(self, key: str, max_requests: int, window_minutes: int) -> Tuple[bool, int]:
        """
        Check if request is allowed.

        Args:
            key: Unique key (e.g., IP address, user ID)
            max_requests: Maximum requests allowed in window
            window_minutes: Time window in minutes

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        pass

    @abstractmethod
    def reset(self, key: str) -> None:
        """Reset rate limit for a key."""
        pass


class InMemoryRateLimiter(BaseRateLimiter):
    """
    Simple in-memory rate limiter using sliding window.

    WARNING: This is NOT suitable for production in distributed environments.
    Use RedisRateLimiter for production deployments.
    """

    def __init__(self):
        self._requests: Dict[str, list[datetime]] = {}
        logger.warning(
            "SECURITY WARNING: Using in-memory rate limiter. "
            "This is NOT distributed and will reset on service restart. "
            "Set REDIS_URL for production use."
        )

    def is_allowed(self, key: str, max_requests: int, window_minutes: int) -> Tuple[bool, int]:
        """Check if request is allowed using sliding window."""
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=window_minutes)

        # Get or create request list for this key
        if key not in self._requests:
            self._requests[key] = []

        # Remove old requests outside the window
        self._requests[key] = [
            req_time for req_time in self._requests[key]
            if req_time > window_start
        ]

        # Check if limit exceeded
        current_count = len(self._requests[key])
        if current_count >= max_requests:
            return False, 0

        # Add current request
        self._requests[key].append(now)
        remaining = max_requests - current_count - 1

        return True, remaining

    def reset(self, key: str) -> None:
        """Reset rate limit for a key."""
        if key in self._requests:
            del self._requests[key]

    def cleanup_old_entries(self, max_age_minutes: int = 60) -> None:
        """
        Clean up old entries to prevent memory leak.
        Should be called periodically.
        """
        cutoff = datetime.utcnow() - timedelta(minutes=max_age_minutes)
        keys_to_delete = []

        for key, requests in self._requests.items():
            # Filter out old requests
            self._requests[key] = [req for req in requests if req > cutoff]

            # Mark empty keys for deletion
            if not self._requests[key]:
                keys_to_delete.append(key)

        # Delete empty keys
        for key in keys_to_delete:
            del self._requests[key]


class RedisRateLimiter(BaseRateLimiter):
    """
    Redis-based distributed rate limiter using sliding window algorithm.

    This implementation is suitable for production deployments with multiple
    service instances. It provides:
    - Distributed rate limiting across all service instances
    - Persistence across service restarts
    - Atomic operations for thread safety
    """

    def __init__(self, redis_url: str):
        """
        Initialize Redis rate limiter.

        Args:
            redis_url: Redis connection URL (e.g., redis://localhost:6379/0)
        """
        try:
            import redis
            self._redis = redis.from_url(redis_url, decode_responses=True)
            # Test connection
            self._redis.ping()
            logger.info("Redis rate limiter initialized successfully")
        except ImportError:
            raise ImportError(
                "redis package not installed. Install with: pip install redis"
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redis: {e}")

    def is_allowed(self, key: str, max_requests: int, window_minutes: int) -> Tuple[bool, int]:
        """
        Check if request is allowed using Redis sorted sets (sliding window).

        Uses ZADD and ZREMRANGEBYSCORE for atomic sliding window implementation.
        """
        import time

        now = time.time()
        window_seconds = window_minutes * 60
        window_start = now - window_seconds

        redis_key = f"ratelimit:{key}"

        # Use pipeline for atomic operations
        pipe = self._redis.pipeline()

        # Remove old entries outside the window
        pipe.zremrangebyscore(redis_key, 0, window_start)

        # Count current requests in window
        pipe.zcard(redis_key)

        # Execute commands
        results = pipe.execute()
        current_count = results[1]

        # Check if limit exceeded
        if current_count >= max_requests:
            return False, 0

        # Add current request with timestamp as score
        pipe = self._redis.pipeline()
        pipe.zadd(redis_key, {str(now): now})
        pipe.expire(redis_key, window_seconds + 60)  # TTL slightly longer than window
        pipe.execute()

        remaining = max_requests - current_count - 1
        return True, remaining

    def reset(self, key: str) -> None:
        """Reset rate limit for a key by deleting the Redis key."""
        redis_key = f"ratelimit:{key}"
        self._redis.delete(redis_key)

    def get_current_count(self, key: str, window_minutes: int) -> int:
        """Get current request count for a key."""
        import time

        now = time.time()
        window_start = now - (window_minutes * 60)
        redis_key = f"ratelimit:{key}"

        # Remove old entries and count current
        self._redis.zremrangebyscore(redis_key, 0, window_start)
        return self._redis.zcard(redis_key)


def create_rate_limiter() -> BaseRateLimiter:
    """
    Create appropriate rate limiter based on environment.

    Returns:
        RedisRateLimiter if REDIS_URL is set, otherwise InMemoryRateLimiter

    Production environments should always set REDIS_URL.
    """
    redis_url = os.getenv("REDIS_URL")

    if redis_url:
        try:
            return RedisRateLimiter(redis_url)
        except Exception as e:
            logger.error(
                f"Failed to initialize Redis rate limiter: {e}. "
                "Falling back to in-memory rate limiter."
            )
            return InMemoryRateLimiter()

    # Development fallback
    return InMemoryRateLimiter()


# Global rate limiter instance
rate_limiter = create_rate_limiter()
