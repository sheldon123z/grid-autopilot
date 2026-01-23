"""
Cache Performance Metrics for User Management Service.

Provides comprehensive cache monitoring including:
- Hit/miss rate tracking by cache type
- Latency metrics for cache operations
- Memory usage tracking
- Eviction rate monitoring
- TTL effectiveness analysis

Task Covered:
    - 2.8.4.5 Monitor cache hit rate
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from threading import Lock
from typing import Any, Callable, Dict, List, Optional

from prometheus_client import Counter, Gauge, Histogram, Summary


# Cache operation counters by cache type
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['cache_type', 'key_prefix']  # cache_type: redis, memory, etc.
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['cache_type', 'key_prefix']
)

cache_sets_total = Counter(
    'cache_sets_total',
    'Total cache set operations',
    ['cache_type', 'key_prefix']
)

cache_deletes_total = Counter(
    'cache_deletes_total',
    'Total cache delete operations',
    ['cache_type', 'key_prefix']
)

cache_errors_total = Counter(
    'cache_errors_total',
    'Total cache errors',
    ['cache_type', 'error_type']
)

# Cache hit rate gauges
cache_hit_rate_gauge = Gauge(
    'cache_hit_rate_percent',
    'Cache hit rate as percentage',
    ['cache_type']
)

# Cache latency metrics
cache_operation_duration_seconds = Histogram(
    'cache_operation_duration_seconds',
    'Cache operation duration in seconds',
    ['cache_type', 'operation'],  # operation: get, set, delete
    buckets=(0.0001, 0.0005, 0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5)
)

# Cache size metrics
cache_size_bytes = Gauge(
    'cache_size_bytes',
    'Current cache size in bytes',
    ['cache_type']
)

cache_keys_count = Gauge(
    'cache_keys_count',
    'Number of keys in cache',
    ['cache_type']
)

# Cache eviction metrics
cache_evictions_total = Counter(
    'cache_evictions_total',
    'Total cache evictions',
    ['cache_type', 'reason']  # reason: ttl, lru, manual
)

# Memory cache specific metrics
memory_cache_max_size = Gauge(
    'memory_cache_max_size',
    'Maximum memory cache size',
    ['cache_type']
)

memory_cache_utilization = Gauge(
    'memory_cache_utilization_percent',
    'Memory cache utilization percentage',
    ['cache_type']
)


@dataclass
class CacheStats:
    """Statistics for a single cache type."""

    cache_type: str
    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    errors: int = 0
    total_get_time_ms: float = 0.0
    total_set_time_ms: float = 0.0
    get_count: int = 0
    set_count: int = 0
    start_time: datetime = field(default_factory=datetime.now)

    @property
    def total_operations(self) -> int:
        """Total number of operations."""
        return self.hits + self.misses + self.sets + self.deletes

    @property
    def hit_rate(self) -> float:
        """Calculate hit rate percentage."""
        total_gets = self.hits + self.misses
        if total_gets == 0:
            return 0.0
        return (self.hits / total_gets) * 100

    @property
    def avg_get_latency_ms(self) -> float:
        """Average get operation latency."""
        if self.get_count == 0:
            return 0.0
        return self.total_get_time_ms / self.get_count

    @property
    def avg_set_latency_ms(self) -> float:
        """Average set operation latency."""
        if self.set_count == 0:
            return 0.0
        return self.total_set_time_ms / self.set_count


class CacheMetricsCollector:
    """
    Collects and manages cache metrics for monitoring.

    Usage:
        collector = CacheMetricsCollector()

        # Track a cache hit
        collector.record_hit("redis", "user")

        # Track a cache miss
        collector.record_miss("redis", "user")

        # Use decorator for automatic tracking
        @collector.track_operation("redis", "user", "get")
        def get_user_from_cache(user_id):
            return redis.get(f"user:{user_id}")
    """

    def __init__(self):
        self._stats: Dict[str, CacheStats] = {}
        self._lock = Lock()
        self._window_size = 1000  # Rolling window size for hit rate calculation
        self._recent_results: Dict[str, List[bool]] = {}  # True = hit, False = miss

    def _get_stats(self, cache_type: str) -> CacheStats:
        """Get or create stats for a cache type."""
        if cache_type not in self._stats:
            self._stats[cache_type] = CacheStats(cache_type=cache_type)
        return self._stats[cache_type]

    def record_hit(self, cache_type: str, key_prefix: str = "default"):
        """Record a cache hit."""
        with self._lock:
            stats = self._get_stats(cache_type)
            stats.hits += 1

            # Update rolling window
            if cache_type not in self._recent_results:
                self._recent_results[cache_type] = []
            self._recent_results[cache_type].append(True)
            if len(self._recent_results[cache_type]) > self._window_size:
                self._recent_results[cache_type].pop(0)

        # Update Prometheus metrics
        cache_hits_total.labels(cache_type=cache_type, key_prefix=key_prefix).inc()
        self._update_hit_rate_gauge(cache_type)

    def record_miss(self, cache_type: str, key_prefix: str = "default"):
        """Record a cache miss."""
        with self._lock:
            stats = self._get_stats(cache_type)
            stats.misses += 1

            # Update rolling window
            if cache_type not in self._recent_results:
                self._recent_results[cache_type] = []
            self._recent_results[cache_type].append(False)
            if len(self._recent_results[cache_type]) > self._window_size:
                self._recent_results[cache_type].pop(0)

        # Update Prometheus metrics
        cache_misses_total.labels(cache_type=cache_type, key_prefix=key_prefix).inc()
        self._update_hit_rate_gauge(cache_type)

    def record_set(self, cache_type: str, key_prefix: str = "default"):
        """Record a cache set operation."""
        with self._lock:
            stats = self._get_stats(cache_type)
            stats.sets += 1

        cache_sets_total.labels(cache_type=cache_type, key_prefix=key_prefix).inc()

    def record_delete(self, cache_type: str, key_prefix: str = "default"):
        """Record a cache delete operation."""
        with self._lock:
            stats = self._get_stats(cache_type)
            stats.deletes += 1

        cache_deletes_total.labels(cache_type=cache_type, key_prefix=key_prefix).inc()

    def record_error(self, cache_type: str, error_type: str):
        """Record a cache error."""
        with self._lock:
            stats = self._get_stats(cache_type)
            stats.errors += 1

        cache_errors_total.labels(cache_type=cache_type, error_type=error_type).inc()

    def record_latency(
        self,
        cache_type: str,
        operation: str,
        duration_seconds: float,
    ):
        """Record operation latency."""
        with self._lock:
            stats = self._get_stats(cache_type)
            if operation == "get":
                stats.total_get_time_ms += duration_seconds * 1000
                stats.get_count += 1
            elif operation == "set":
                stats.total_set_time_ms += duration_seconds * 1000
                stats.set_count += 1

        cache_operation_duration_seconds.labels(
            cache_type=cache_type,
            operation=operation
        ).observe(duration_seconds)

    def record_eviction(self, cache_type: str, reason: str = "ttl"):
        """Record a cache eviction."""
        cache_evictions_total.labels(cache_type=cache_type, reason=reason).inc()

    def update_cache_size(
        self,
        cache_type: str,
        size_bytes: int,
        keys_count: int,
    ):
        """Update cache size metrics."""
        cache_size_bytes.labels(cache_type=cache_type).set(size_bytes)
        cache_keys_count.labels(cache_type=cache_type).set(keys_count)

    def update_memory_cache_utilization(
        self,
        cache_type: str,
        current_size: int,
        max_size: int,
    ):
        """Update memory cache utilization metrics."""
        memory_cache_max_size.labels(cache_type=cache_type).set(max_size)
        utilization = (current_size / max_size * 100) if max_size > 0 else 0.0
        memory_cache_utilization.labels(cache_type=cache_type).set(utilization)

    def _update_hit_rate_gauge(self, cache_type: str):
        """Update the hit rate gauge for a cache type."""
        with self._lock:
            results = self._recent_results.get(cache_type, [])
            if results:
                hit_rate = (sum(results) / len(results)) * 100
                cache_hit_rate_gauge.labels(cache_type=cache_type).set(hit_rate)

    def get_hit_rate(self, cache_type: str) -> float:
        """Get current hit rate for a cache type."""
        with self._lock:
            results = self._recent_results.get(cache_type, [])
            if not results:
                return 0.0
            return (sum(results) / len(results)) * 100

    def get_stats(self, cache_type: str) -> Optional[CacheStats]:
        """Get statistics for a cache type."""
        with self._lock:
            return self._stats.get(cache_type)

    def get_all_stats(self) -> Dict[str, CacheStats]:
        """Get statistics for all cache types."""
        with self._lock:
            return dict(self._stats)

    def track_operation(
        self,
        cache_type: str,
        key_prefix: str = "default",
        operation: str = "get",
    ):
        """
        Decorator to track cache operations.

        Args:
            cache_type: Type of cache (redis, memory, etc.)
            key_prefix: Prefix for the cache key
            operation: Type of operation (get, set, delete)

        Usage:
            @collector.track_operation("redis", "user", "get")
            def get_user(user_id):
                return cache.get(f"user:{user_id}")
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                start_time = time.perf_counter()
                result = None
                error = None

                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    error = e
                    raise
                finally:
                    duration = time.perf_counter() - start_time
                    self.record_latency(cache_type, operation, duration)

                    if error:
                        self.record_error(cache_type, type(error).__name__)
                    elif operation == "get":
                        if result is not None:
                            self.record_hit(cache_type, key_prefix)
                        else:
                            self.record_miss(cache_type, key_prefix)
                    elif operation == "set":
                        self.record_set(cache_type, key_prefix)
                    elif operation == "delete":
                        self.record_delete(cache_type, key_prefix)

            return wrapper
        return decorator

    def track_async_operation(
        self,
        cache_type: str,
        key_prefix: str = "default",
        operation: str = "get",
    ):
        """
        Async decorator to track cache operations.

        Args:
            cache_type: Type of cache (redis, memory, etc.)
            key_prefix: Prefix for the cache key
            operation: Type of operation (get, set, delete)
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs) -> Any:
                start_time = time.perf_counter()
                result = None
                error = None

                try:
                    result = await func(*args, **kwargs)
                    return result
                except Exception as e:
                    error = e
                    raise
                finally:
                    duration = time.perf_counter() - start_time
                    self.record_latency(cache_type, operation, duration)

                    if error:
                        self.record_error(cache_type, type(error).__name__)
                    elif operation == "get":
                        if result is not None:
                            self.record_hit(cache_type, key_prefix)
                        else:
                            self.record_miss(cache_type, key_prefix)
                    elif operation == "set":
                        self.record_set(cache_type, key_prefix)
                    elif operation == "delete":
                        self.record_delete(cache_type, key_prefix)

            return wrapper
        return decorator

    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive cache metrics report."""
        report = {
            "timestamp": datetime.now().isoformat(),
            "cache_types": {},
            "summary": {
                "total_hits": 0,
                "total_misses": 0,
                "total_errors": 0,
                "overall_hit_rate": 0.0,
            },
        }

        total_hits = 0
        total_misses = 0
        total_errors = 0

        with self._lock:
            for cache_type, stats in self._stats.items():
                total_hits += stats.hits
                total_misses += stats.misses
                total_errors += stats.errors

                report["cache_types"][cache_type] = {
                    "hits": stats.hits,
                    "misses": stats.misses,
                    "sets": stats.sets,
                    "deletes": stats.deletes,
                    "errors": stats.errors,
                    "hit_rate_percent": round(stats.hit_rate, 2),
                    "rolling_hit_rate_percent": round(self.get_hit_rate(cache_type), 2),
                    "avg_get_latency_ms": round(stats.avg_get_latency_ms, 3),
                    "avg_set_latency_ms": round(stats.avg_set_latency_ms, 3),
                    "total_operations": stats.total_operations,
                }

        report["summary"]["total_hits"] = total_hits
        report["summary"]["total_misses"] = total_misses
        report["summary"]["total_errors"] = total_errors

        total_gets = total_hits + total_misses
        if total_gets > 0:
            report["summary"]["overall_hit_rate"] = round(
                (total_hits / total_gets) * 100, 2
            )

        return report


# Global collector instance
cache_metrics = CacheMetricsCollector()


# Convenience functions for direct metric tracking
def track_cache_hit(cache_type: str = "redis", key_prefix: str = "default"):
    """Track a cache hit."""
    cache_metrics.record_hit(cache_type, key_prefix)


def track_cache_miss(cache_type: str = "redis", key_prefix: str = "default"):
    """Track a cache miss."""
    cache_metrics.record_miss(cache_type, key_prefix)


def track_cache_set(cache_type: str = "redis", key_prefix: str = "default"):
    """Track a cache set operation."""
    cache_metrics.record_set(cache_type, key_prefix)


def track_cache_error(cache_type: str = "redis", error_type: str = "unknown"):
    """Track a cache error."""
    cache_metrics.record_error(cache_type, error_type)


def get_cache_hit_rate(cache_type: str = "redis") -> float:
    """Get current cache hit rate."""
    return cache_metrics.get_hit_rate(cache_type)


def get_cache_report() -> Dict[str, Any]:
    """Get comprehensive cache metrics report."""
    return cache_metrics.generate_report()


# Example usage
if __name__ == "__main__":
    import random

    print("Cache Metrics Demo")
    print("=" * 60)

    # Simulate cache operations
    for i in range(100):
        if random.random() > 0.3:  # 70% hit rate
            track_cache_hit("redis", "user")
        else:
            track_cache_miss("redis", "user")

        if random.random() > 0.5:  # 50% hit rate for memory cache
            track_cache_hit("memory", "session")
        else:
            track_cache_miss("memory", "session")

    # Some sets
    for _ in range(20):
        track_cache_set("redis", "user")
        track_cache_set("memory", "session")

    # A few errors
    for _ in range(5):
        track_cache_error("redis", "ConnectionError")

    # Print report
    report = get_cache_report()
    print(f"\nTimestamp: {report['timestamp']}")
    print("\nCache Statistics:")
    print("-" * 40)

    for cache_type, stats in report["cache_types"].items():
        print(f"\n{cache_type.upper()}:")
        print(f"  Hits: {stats['hits']}, Misses: {stats['misses']}")
        print(f"  Hit Rate: {stats['hit_rate_percent']}%")
        print(f"  Rolling Hit Rate: {stats['rolling_hit_rate_percent']}%")
        print(f"  Errors: {stats['errors']}")

    print("\n" + "-" * 40)
    print(f"\nOverall Summary:")
    print(f"  Total Hits: {report['summary']['total_hits']}")
    print(f"  Total Misses: {report['summary']['total_misses']}")
    print(f"  Overall Hit Rate: {report['summary']['overall_hit_rate']}%")
