"""
JWT Token blacklist for secure token revocation.

Provides both in-memory (development) and Redis (production) implementations
for tracking invalidated tokens.

Usage:
    from utils.token_blacklist import token_blacklist

    # Invalidate a token (e.g., on logout)
    token_blacklist.add(token_jti, expires_at)

    # Check if token is blacklisted
    if token_blacklist.is_blacklisted(token_jti):
        raise HTTPException(status_code=401, detail="Token has been revoked")
"""
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class BaseTokenBlacklist(ABC):
    """Abstract base class for token blacklist implementations."""

    @abstractmethod
    def add(self, jti: str, expires_at: datetime) -> None:
        """
        Add a token to the blacklist.

        Args:
            jti: JWT ID (unique token identifier)
            expires_at: Token expiration time (for auto-cleanup)
        """
        pass

    @abstractmethod
    def is_blacklisted(self, jti: str) -> bool:
        """
        Check if a token is blacklisted.

        Args:
            jti: JWT ID to check

        Returns:
            True if token is blacklisted, False otherwise
        """
        pass

    @abstractmethod
    def remove(self, jti: str) -> None:
        """Remove a token from the blacklist."""
        pass


class InMemoryTokenBlacklist(BaseTokenBlacklist):
    """
    In-memory token blacklist for development.

    WARNING: This is NOT suitable for production in distributed environments.
    Blacklisted tokens will be lost on service restart.
    """

    def __init__(self):
        # Dict mapping JTI to expiration time
        self._blacklist: Dict[str, datetime] = {}
        logger.warning(
            "SECURITY WARNING: Using in-memory token blacklist. "
            "This is NOT distributed and will reset on service restart. "
            "Set REDIS_URL for production use."
        )

    def add(self, jti: str, expires_at: datetime) -> None:
        """Add token to blacklist with expiration."""
        self._blacklist[jti] = expires_at
        logger.debug(f"Token {jti[:8]}... added to blacklist until {expires_at}")

    def is_blacklisted(self, jti: str) -> bool:
        """Check if token is blacklisted."""
        if jti not in self._blacklist:
            return False

        # Check if entry has expired
        expires_at = self._blacklist[jti]
        if datetime.utcnow() > expires_at:
            # Auto-cleanup expired entry
            del self._blacklist[jti]
            return False

        return True

    def remove(self, jti: str) -> None:
        """Remove token from blacklist."""
        if jti in self._blacklist:
            del self._blacklist[jti]

    def cleanup_expired(self) -> int:
        """
        Clean up expired entries to prevent memory leak.

        Returns:
            Number of entries cleaned up
        """
        now = datetime.utcnow()
        expired_jtis = [
            jti for jti, expires_at in self._blacklist.items()
            if now > expires_at
        ]

        for jti in expired_jtis:
            del self._blacklist[jti]

        return len(expired_jtis)


class RedisTokenBlacklist(BaseTokenBlacklist):
    """
    Redis-based distributed token blacklist.

    Suitable for production deployments with:
    - Distributed blacklist across all service instances
    - Automatic expiration of blacklist entries
    - Persistence across service restarts
    """

    def __init__(self, redis_url: str):
        """
        Initialize Redis token blacklist.

        Args:
            redis_url: Redis connection URL
        """
        try:
            import redis
            self._redis = redis.from_url(redis_url, decode_responses=True)
            self._redis.ping()
            logger.info("Redis token blacklist initialized successfully")
        except ImportError:
            raise ImportError(
                "redis package not installed. Install with: pip install redis"
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redis: {e}")

        self._key_prefix = "token_blacklist:"

    def add(self, jti: str, expires_at: datetime) -> None:
        """Add token to Redis blacklist with TTL."""
        key = f"{self._key_prefix}{jti}"

        # Calculate TTL in seconds
        ttl_seconds = int((expires_at - datetime.utcnow()).total_seconds())

        if ttl_seconds > 0:
            # Store with automatic expiration
            self._redis.setex(key, ttl_seconds, "1")
            logger.debug(f"Token {jti[:8]}... added to Redis blacklist (TTL: {ttl_seconds}s)")

    def is_blacklisted(self, jti: str) -> bool:
        """Check if token is in Redis blacklist."""
        key = f"{self._key_prefix}{jti}"
        return self._redis.exists(key) > 0

    def remove(self, jti: str) -> None:
        """Remove token from Redis blacklist."""
        key = f"{self._key_prefix}{jti}"
        self._redis.delete(key)


def create_token_blacklist() -> BaseTokenBlacklist:
    """
    Create appropriate token blacklist based on environment.

    Returns:
        RedisTokenBlacklist if REDIS_URL is set, otherwise InMemoryTokenBlacklist
    """
    redis_url = os.getenv("REDIS_URL")

    if redis_url:
        try:
            return RedisTokenBlacklist(redis_url)
        except Exception as e:
            logger.error(
                f"Failed to initialize Redis token blacklist: {e}. "
                "Falling back to in-memory blacklist."
            )
            return InMemoryTokenBlacklist()

    return InMemoryTokenBlacklist()


# Global token blacklist instance
token_blacklist = create_token_blacklist()
