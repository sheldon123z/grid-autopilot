"""
Redis cache service with cache-aside and write-behind patterns.
"""

import asyncio
import hashlib
import json
import logging
from collections.abc import Callable
from functools import wraps
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class CacheConfig(BaseModel):
    """Redis cache configuration."""

    redis_url: str = "redis://localhost:6379"
    key_prefix: str = "digital-twin"
    default_ttl_seconds: int = 300
    max_connections: int = 10
    socket_timeout: float = 5.0
    socket_connect_timeout: float = 5.0


class CacheService(Generic[T]):
    """
    Redis cache service with type support.

    Provides cache operations with automatic serialization/deserialization
    using Pydantic models.
    """

    def __init__(self, config: CacheConfig):
        self.config = config
        self._pool = None
        self._client = None
        self._connected = False

    async def connect(self) -> None:
        """Initialize Redis connection pool."""
        try:
            import redis.asyncio as redis

            self._pool = redis.ConnectionPool.from_url(
                self.config.redis_url,
                max_connections=self.config.max_connections,
                socket_timeout=self.config.socket_timeout,
                socket_connect_timeout=self.config.socket_connect_timeout,
            )
            self._client = redis.Redis(connection_pool=self._pool)
            # Test connection
            await self._client.ping()
            self._connected = True
            logger.info("Redis cache connected")
        except ImportError:
            logger.warning("redis package not installed, cache disabled")
            self._connected = False
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            self._connected = False

    async def disconnect(self) -> None:
        """Close Redis connections."""
        if self._client:
            await self._client.close()
        if self._pool:
            await self._pool.disconnect()
        self._connected = False
        logger.info("Redis cache disconnected")

    @property
    def is_connected(self) -> bool:
        """Check if Redis is connected."""
        return self._connected

    def _make_key(self, key: str) -> str:
        """Create prefixed cache key."""
        return f"{self.config.key_prefix}:{key}"

    async def get(
        self,
        key: str,
        model_class: type[T] | None = None,
    ) -> T | dict | None:
        """
        Get value from cache.

        Args:
            key: Cache key
            model_class: Optional Pydantic model class for deserialization

        Returns:
            Cached value or None if not found
        """
        if not self._connected or not self._client:
            return None

        full_key = self._make_key(key)
        try:
            data = await self._client.get(full_key)
            if data is None:
                return None

            parsed = json.loads(data)
            if model_class:
                return model_class(**parsed)
            return parsed

        except Exception as e:
            logger.warning(f"Cache get error for {key}: {e}")
            return None

    async def set(
        self,
        key: str,
        value: BaseModel | dict,
        ttl_seconds: int | None = None,
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache (Pydantic model or dict)
            ttl_seconds: Time-to-live in seconds

        Returns:
            True if successful
        """
        if not self._connected or not self._client:
            return False

        full_key = self._make_key(key)
        ttl = ttl_seconds or self.config.default_ttl_seconds

        try:
            if isinstance(value, BaseModel):
                data = value.model_dump_json()
            else:
                data = json.dumps(value)

            await self._client.setex(full_key, ttl, data)
            return True

        except Exception as e:
            logger.warning(f"Cache set error for {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """
        Delete value from cache.

        Args:
            key: Cache key

        Returns:
            True if successful
        """
        if not self._connected or not self._client:
            return False

        full_key = self._make_key(key)
        try:
            await self._client.delete(full_key)
            return True
        except Exception as e:
            logger.warning(f"Cache delete error for {key}: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Key pattern with wildcards

        Returns:
            Number of keys deleted
        """
        if not self._connected or not self._client:
            return 0

        full_pattern = self._make_key(pattern)
        try:
            keys = []
            async for key in self._client.scan_iter(match=full_pattern):
                keys.append(key)

            if keys:
                await self._client.delete(*keys)
            return len(keys)

        except Exception as e:
            logger.warning(f"Cache delete pattern error for {pattern}: {e}")
            return 0

    async def get_or_set(
        self,
        key: str,
        factory: Callable[[], T],
        model_class: type[T],
        ttl_seconds: int | None = None,
    ) -> T:
        """
        Get from cache or compute and cache.

        Args:
            key: Cache key
            factory: Function to compute value if not cached
            model_class: Pydantic model class
            ttl_seconds: Time-to-live in seconds

        Returns:
            Cached or computed value
        """
        # Try cache first
        cached = await self.get(key, model_class)
        if cached is not None:
            return cached

        # Compute value
        if asyncio.iscoroutinefunction(factory):
            value = await factory()
        else:
            value = factory()

        # Cache it
        await self.set(key, value, ttl_seconds)

        return value

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        if not self._connected or not self._client:
            return False

        full_key = self._make_key(key)
        try:
            return await self._client.exists(full_key) > 0
        except Exception:
            return False

    async def ttl(self, key: str) -> int:
        """Get remaining TTL for a key."""
        if not self._connected or not self._client:
            return -2

        full_key = self._make_key(key)
        try:
            return await self._client.ttl(full_key)
        except Exception:
            return -2

    async def publish(self, channel: str, message: dict) -> None:
        """
        Publish message to Redis Pub/Sub channel.

        Args:
            channel: Channel name
            message: Message to publish
        """
        if not self._connected or not self._client:
            return

        try:
            await self._client.publish(
                f"{self.config.key_prefix}:{channel}",
                json.dumps(message),
            )
        except Exception as e:
            logger.warning(f"Pub/Sub publish error: {e}")

    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment a counter."""
        if not self._connected or not self._client:
            return 0

        full_key = self._make_key(key)
        try:
            return await self._client.incrby(full_key, amount)
        except Exception as e:
            logger.warning(f"Cache incr error: {e}")
            return 0


def cached(
    key_template: str,
    ttl_seconds: int = 300,
    model_class: type[BaseModel] | None = None,
):
    """
    Decorator for cache-aside pattern.

    Usage:
        @cached("asset:{asset_id}", ttl_seconds=3600, model_class=Asset)
        async def get_asset(self, asset_id: str) -> Asset:
            return await self.db.get_asset(asset_id)

    Args:
        key_template: Key template with placeholders matching arg names
        ttl_seconds: Time-to-live in seconds
        model_class: Optional Pydantic model class for deserialization
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            # Build cache key from template and arguments
            # Simple implementation - could be enhanced
            cache_key = key_template.format(*args, **kwargs)

            # Try cache first if cache service available
            if hasattr(self, "cache") and self.cache:
                cached_value = await self.cache.get(cache_key, model_class)
                if cached_value is not None:
                    return cached_value

            # Call function
            result = await func(self, *args, **kwargs)

            # Cache result
            if hasattr(self, "cache") and self.cache and result is not None:
                await self.cache.set(cache_key, result, ttl_seconds)

            return result

        return wrapper

    return decorator


def make_cache_key(*parts: Any) -> str:
    """
    Create a cache key from multiple parts.

    Args:
        *parts: Key components

    Returns:
        Cache key string
    """
    key_parts = [str(p) for p in parts if p is not None]
    return ":".join(key_parts)


def hash_dict(d: dict) -> str:
    """
    Create a hash of a dictionary for cache keys.

    Args:
        d: Dictionary to hash

    Returns:
        Hash string
    """
    serialized = json.dumps(d, sort_keys=True, default=str)
    return hashlib.md5(serialized.encode()).hexdigest()[:12]
