"""
Redis Cache Configuration

Implements Phase 2.8.4 query caching for multi-tenant system.

Features:
- User permissions caching (TTL 10 minutes)
- Organization configuration caching (TTL 1 hour)
- Automatic cache invalidation on data changes
- Cache key prefixing for multi-tenancy
"""
import json
import logging
from typing import Optional, Any, Callable
from functools import wraps
import redis
from redis.connection import ConnectionPool

logger = logging.getLogger(__name__)


class RedisCache:
    """
    Redis cache manager for application data.

    Provides caching with automatic invalidation and multi-tenant support.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        max_connections: int = 50,
        socket_timeout: int = 5,
        socket_connect_timeout: int = 5,
        decode_responses: bool = True,
    ):
        """
        Initialize Redis cache.

        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            password: Redis password
            max_connections: Maximum connections in pool
            socket_timeout: Socket timeout in seconds
            socket_connect_timeout: Connection timeout in seconds
            decode_responses: Auto-decode responses to strings
        """
        self.pool = ConnectionPool(
            host=host,
            port=port,
            db=db,
            password=password,
            max_connections=max_connections,
            socket_timeout=socket_timeout,
            socket_connect_timeout=socket_connect_timeout,
            decode_responses=decode_responses,
        )

        self.redis = redis.Redis(connection_pool=self.pool)
        self.key_prefix = "grid_autopilot:"

        # Test connection
        try:
            self.redis.ping()
            logger.info(f"Redis cache connected: {host}:{port}/{db}")
        except redis.ConnectionError as e:
            logger.error(f"Redis connection failed: {e}")
            raise

    def _make_key(self, key: str) -> str:
        """
        Create prefixed cache key.

        Args:
            key: Base key

        Returns:
            Prefixed key
        """
        return f"{self.key_prefix}{key}"

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        try:
            value = self.redis.get(self._make_key(key))
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error for key '{key}': {e}")
            return None

    def set(
        self,
        key: str,
        value: Any,
        ttl: int = 600,  # 10 minutes default
    ) -> bool:
        """
        Set value in cache with TTL.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds

        Returns:
            True if successful
        """
        try:
            serialized = json.dumps(value)
            return self.redis.setex(
                self._make_key(key),
                ttl,
                serialized
            )
        except Exception as e:
            logger.error(f"Cache set error for key '{key}': {e}")
            return False

    def delete(self, key: str) -> bool:
        """
        Delete key from cache.

        Args:
            key: Cache key

        Returns:
            True if successful
        """
        try:
            return bool(self.redis.delete(self._make_key(key)))
        except Exception as e:
            logger.error(f"Cache delete error for key '{key}': {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Key pattern (supports wildcards)

        Returns:
            Number of keys deleted
        """
        try:
            keys = self.redis.keys(self._make_key(pattern))
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Cache delete pattern error for '{pattern}': {e}")
            return 0

    def invalidate_user(self, user_id: str) -> int:
        """
        Invalidate all caches for a user.

        Args:
            user_id: User UUID

        Returns:
            Number of keys deleted
        """
        pattern = f"user:{user_id}:*"
        count = self.delete_pattern(pattern)
        logger.info(f"Invalidated {count} cache keys for user {user_id}")
        return count

    def invalidate_organization(self, org_id: int) -> int:
        """
        Invalidate all caches for an organization.

        Args:
            org_id: Organization ID

        Returns:
            Number of keys deleted
        """
        pattern = f"org:{org_id}:*"
        count = self.delete_pattern(pattern)
        logger.info(f"Invalidated {count} cache keys for organization {org_id}")
        return count

    def health_check(self) -> bool:
        """
        Check Redis health.

        Returns:
            True if healthy

        Raises:
            RuntimeError: If health check fails
        """
        try:
            self.redis.ping()
            return True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            raise RuntimeError(f"Redis health check failed: {e}")

    def get_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        try:
            info = self.redis.info("stats")
            memory = self.redis.info("memory")

            return {
                "total_connections": info.get("total_connections_received", 0),
                "total_commands": info.get("total_commands_processed", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "hit_rate": self._calculate_hit_rate(
                    info.get("keyspace_hits", 0),
                    info.get("keyspace_misses", 0)
                ),
                "used_memory_mb": memory.get("used_memory", 0) / 1024 / 1024,
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {}

    @staticmethod
    def _calculate_hit_rate(hits: int, misses: int) -> float:
        """Calculate cache hit rate percentage."""
        total = hits + misses
        if total == 0:
            return 0.0
        return round((hits / total) * 100, 2)


# User permissions cache
class UserPermissionsCache:
    """Cache for user roles and permissions."""

    TTL = 600  # 10 minutes

    def __init__(self, cache: RedisCache):
        self.cache = cache

    def get_permissions(self, user_id: str, org_id: int) -> Optional[dict]:
        """
        Get cached user permissions.

        Args:
            user_id: User UUID
            org_id: Organization ID

        Returns:
            Dict with roles and permissions or None
        """
        key = f"user:{user_id}:org:{org_id}:permissions"
        return self.cache.get(key)

    def set_permissions(
        self,
        user_id: str,
        org_id: int,
        roles: list,
        permissions: list
    ) -> bool:
        """
        Cache user permissions.

        Args:
            user_id: User UUID
            org_id: Organization ID
            roles: List of role slugs
            permissions: List of permission strings

        Returns:
            True if successful
        """
        key = f"user:{user_id}:org:{org_id}:permissions"
        value = {
            "roles": roles,
            "permissions": permissions,
        }
        return self.cache.set(key, value, ttl=self.TTL)

    def invalidate(self, user_id: str, org_id: Optional[int] = None):
        """
        Invalidate user permission cache.

        Args:
            user_id: User UUID
            org_id: Organization ID (if None, invalidates all orgs)
        """
        if org_id:
            key = f"user:{user_id}:org:{org_id}:permissions"
            self.cache.delete(key)
        else:
            pattern = f"user:{user_id}:org:*:permissions"
            self.cache.delete_pattern(pattern)


# Organization configuration cache
class OrganizationConfigCache:
    """Cache for organization settings."""

    TTL = 3600  # 1 hour

    def __init__(self, cache: RedisCache):
        self.cache = cache

    def get_config(self, org_id: int) -> Optional[dict]:
        """
        Get cached organization configuration.

        Args:
            org_id: Organization ID

        Returns:
            Organization config or None
        """
        key = f"org:{org_id}:config"
        return self.cache.get(key)

    def set_config(self, org_id: int, config: dict) -> bool:
        """
        Cache organization configuration.

        Args:
            org_id: Organization ID
            config: Organization settings

        Returns:
            True if successful
        """
        key = f"org:{org_id}:config"
        return self.cache.set(key, config, ttl=self.TTL)

    def invalidate(self, org_id: int):
        """
        Invalidate organization config cache.

        Args:
            org_id: Organization ID
        """
        key = f"org:{org_id}:config"
        self.cache.delete(key)


# Decorator for caching function results
def cache_result(
    cache: RedisCache,
    key_func: Callable,
    ttl: int = 600,
):
    """
    Decorator to cache function results.

    Args:
        cache: Redis cache instance
        key_func: Function to generate cache key from args
        ttl: Time to live in seconds

    Usage:
        @cache_result(cache, lambda user_id: f"user:{user_id}:profile", ttl=300)
        def get_user_profile(user_id: str):
            return db.query(User).filter(User.id == user_id).first()
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = key_func(*args, **kwargs)

            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache hit for key: {cache_key}")
                return cached_value

            # Cache miss - call function
            logger.debug(f"Cache miss for key: {cache_key}")
            result = func(*args, **kwargs)

            # Cache result
            if result is not None:
                cache.set(cache_key, result, ttl=ttl)

            return result

        return wrapper
    return decorator


# Global cache instance
_global_cache: Optional[RedisCache] = None
_permissions_cache: Optional[UserPermissionsCache] = None
_org_cache: Optional[OrganizationConfigCache] = None


def initialize_cache(
    host: str = "localhost",
    port: int = 6379,
    password: Optional[str] = None,
) -> RedisCache:
    """
    Initialize global cache instance.

    Args:
        host: Redis host
        port: Redis port
        password: Redis password

    Returns:
        Redis cache instance
    """
    global _global_cache, _permissions_cache, _org_cache

    _global_cache = RedisCache(host=host, port=port, password=password)
    _permissions_cache = UserPermissionsCache(_global_cache)
    _org_cache = OrganizationConfigCache(_global_cache)

    logger.info("Global cache initialized")
    return _global_cache


def get_cache() -> RedisCache:
    """Get global cache instance."""
    if _global_cache is None:
        raise RuntimeError("Cache not initialized. Call initialize_cache() first.")
    return _global_cache


def get_permissions_cache() -> UserPermissionsCache:
    """Get user permissions cache."""
    if _permissions_cache is None:
        raise RuntimeError("Cache not initialized. Call initialize_cache() first.")
    return _permissions_cache


def get_org_cache() -> OrganizationConfigCache:
    """Get organization cache."""
    if _org_cache is None:
        raise RuntimeError("Cache not initialized. Call initialize_cache() first.")
    return _org_cache


# Example usage
if __name__ == "__main__":
    # Initialize cache
    cache = RedisCache()

    # Test basic operations
    cache.set("test_key", {"value": 123}, ttl=60)
    print(f"Get: {cache.get('test_key')}")

    # Test permissions cache
    perm_cache = UserPermissionsCache(cache)
    perm_cache.set_permissions(
        "user-123",
        1,
        ["admin", "operator"],
        ["users:read", "users:write"]
    )
    perms = perm_cache.get_permissions("user-123", 1)
    print(f"Permissions: {perms}")

    # Get stats
    stats = cache.get_stats()
    print(f"Cache stats: {stats}")
