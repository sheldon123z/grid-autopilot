"""
Tests for rate limiter module.

Covers sliding window algorithm, per-category limits, headers generation,
cleanup of expired entries, statistics, and configuration.
"""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from shared.security.rate_limiter import (DEFAULT_LIMITS, RateLimitConfig,
                                          RateLimiter, _SlidingWindowEntry,
                                          get_rate_limiter, init_rate_limiter)

# ===========================================================================
# RateLimitConfig
# ===========================================================================


class TestRateLimitConfig:
    """Tests for RateLimitConfig dataclass."""

    def test_basic_config(self):
        cfg = RateLimitConfig(name="test", max_requests=10, window_seconds=60)
        assert cfg.name == "test"
        assert cfg.max_requests == 10
        assert cfg.window_seconds == 60
        assert cfg.burst_multiplier == 1.5

    def test_burst_limit(self):
        cfg = RateLimitConfig(name="test", max_requests=10, window_seconds=60)
        assert cfg.burst_limit == 15  # 10 * 1.5

    def test_custom_burst_multiplier(self):
        cfg = RateLimitConfig(name="test", max_requests=10, window_seconds=60, burst_multiplier=2.0)
        assert cfg.burst_limit == 20

    def test_burst_limit_truncates(self):
        cfg = RateLimitConfig(name="test", max_requests=7, window_seconds=60, burst_multiplier=1.5)
        assert cfg.burst_limit == 10  # int(7 * 1.5) = 10


class TestDefaultLimits:
    """Tests for default rate limit configurations."""

    def test_has_chat_limit(self):
        assert "chat" in DEFAULT_LIMITS
        assert DEFAULT_LIMITS["chat"].max_requests == 60

    def test_has_agent_limit(self):
        assert "agent" in DEFAULT_LIMITS
        assert DEFAULT_LIMITS["agent"].max_requests == 10

    def test_has_api_limit(self):
        assert "api" in DEFAULT_LIMITS
        assert DEFAULT_LIMITS["api"].max_requests == 100

    def test_has_upload_limit(self):
        assert "upload" in DEFAULT_LIMITS
        assert DEFAULT_LIMITS["upload"].max_requests == 10

    def test_has_websocket_limit(self):
        assert "websocket" in DEFAULT_LIMITS
        assert DEFAULT_LIMITS["websocket"].max_requests == 5


# ===========================================================================
# RateLimiter - Core Algorithm
# ===========================================================================


class TestRateLimiterCheck:
    """Tests for RateLimiter.check sliding window algorithm."""

    @pytest.fixture
    def limiter(self):
        """Create a limiter with a small limit for easy testing."""
        limits = {
            "test": RateLimitConfig(name="test", max_requests=3, window_seconds=60),
        }
        return RateLimiter(limits=limits)

    @pytest.mark.asyncio
    async def test_first_request_allowed(self, limiter):
        allowed, headers = await limiter.check("test", "user-1")
        assert allowed is True
        assert headers["X-RateLimit-Limit"] == 3
        assert headers["X-RateLimit-Remaining"] == 2  # 3-1=2 after recording
        assert headers["X-RateLimit-Category"] == "test"

    @pytest.mark.asyncio
    async def test_within_limit_allowed(self, limiter):
        await limiter.check("test", "user-1")
        await limiter.check("test", "user-1")
        allowed, headers = await limiter.check("test", "user-1")
        assert allowed is True
        assert headers["X-RateLimit-Remaining"] == 0

    @pytest.mark.asyncio
    async def test_exceeds_limit_rejected(self, limiter):
        # Use up all 3 allowed requests
        for _ in range(3):
            await limiter.check("test", "user-1")

        # 4th request should be rejected
        allowed, headers = await limiter.check("test", "user-1")
        assert allowed is False
        assert "Retry-After" in headers
        assert headers["Retry-After"] >= 1

    @pytest.mark.asyncio
    async def test_different_users_independent(self, limiter):
        # Exhaust user-1's limit
        for _ in range(3):
            await limiter.check("test", "user-1")

        # user-2 should still be allowed
        allowed, _ = await limiter.check("test", "user-2")
        assert allowed is True

    @pytest.mark.asyncio
    async def test_unknown_category_allowed(self, limiter):
        allowed, headers = await limiter.check("unknown_category", "user-1")
        assert allowed is True
        assert headers == {}

    @pytest.mark.asyncio
    async def test_expired_requests_cleared(self):
        """Requests outside the window should not count."""
        limits = {
            "test": RateLimitConfig(name="test", max_requests=2, window_seconds=1),
        }
        limiter = RateLimiter(limits=limits)

        # Use up both requests
        await limiter.check("test", "user-1")
        await limiter.check("test", "user-1")

        # Wait for window to expire
        await asyncio.sleep(1.1)

        # Should be allowed again
        allowed, _ = await limiter.check("test", "user-1")
        assert allowed is True

    @pytest.mark.asyncio
    async def test_headers_include_reset_time(self, limiter):
        _, headers = await limiter.check("test", "user-1")
        assert "X-RateLimit-Reset" in headers
        assert isinstance(headers["X-RateLimit-Reset"], int)


# ===========================================================================
# RateLimiter - Configuration
# ===========================================================================


class TestRateLimiterConfig:
    """Tests for RateLimiter configuration and management."""

    def test_default_limits(self):
        limiter = RateLimiter()
        assert "chat" in limiter._limits
        assert "agent" in limiter._limits
        assert "api" in limiter._limits

    def test_custom_limits(self):
        custom = {
            "custom": RateLimitConfig(name="custom", max_requests=5, window_seconds=30),
        }
        limiter = RateLimiter(limits=custom)
        assert "custom" in limiter._limits
        assert "chat" not in limiter._limits

    def test_add_limit(self):
        limiter = RateLimiter()
        new_config = RateLimitConfig(name="new_cat", max_requests=20, window_seconds=120)
        limiter.add_limit(new_config)
        assert "new_cat" in limiter._limits
        assert limiter._limits["new_cat"].max_requests == 20

    def test_add_limit_overwrites(self):
        limiter = RateLimiter()
        original = limiter._limits["chat"].max_requests
        limiter.add_limit(RateLimitConfig(name="chat", max_requests=999, window_seconds=60))
        assert limiter._limits["chat"].max_requests == 999

    @pytest.mark.asyncio
    async def test_get_stats_empty(self):
        limiter = RateLimiter()
        stats = limiter.get_stats()
        assert stats == {}

    @pytest.mark.asyncio
    async def test_get_stats_after_requests(self):
        limiter = RateLimiter()
        await limiter.check("chat", "user-1")
        await limiter.check("chat", "user-2")
        await limiter.check("api", "user-1")
        stats = limiter.get_stats()
        assert stats["chat"] == 2
        assert stats["api"] == 1


# ===========================================================================
# RateLimiter - Cleanup
# ===========================================================================


class TestRateLimiterCleanup:
    """Tests for RateLimiter cleanup of expired entries."""

    @pytest.mark.asyncio
    async def test_cleanup_removes_expired(self):
        limits = {
            "test": RateLimitConfig(name="test", max_requests=100, window_seconds=1),
        }
        limiter = RateLimiter(limits=limits)

        # Make some requests
        await limiter.check("test", "user-1")
        await limiter.check("test", "user-2")

        assert limiter.get_stats()["test"] == 2

        # Wait for window to expire
        await asyncio.sleep(1.1)

        # Run cleanup
        await limiter._cleanup_expired()

        # Entries should be removed
        stats = limiter.get_stats()
        assert stats.get("test", 0) == 0

    @pytest.mark.asyncio
    async def test_cleanup_keeps_active(self):
        limits = {
            "test": RateLimitConfig(name="test", max_requests=100, window_seconds=60),
        }
        limiter = RateLimiter(limits=limits)

        await limiter.check("test", "user-1")
        await limiter._cleanup_expired()

        # Active entry should remain
        assert limiter.get_stats()["test"] == 1

    @pytest.mark.asyncio
    async def test_start_stop_cleanup(self):
        limiter = RateLimiter(cleanup_interval_seconds=1)
        await limiter.start_cleanup()
        assert limiter._cleanup_task is not None

        await limiter.stop_cleanup()
        assert limiter._cleanup_task is None

    @pytest.mark.asyncio
    async def test_start_cleanup_idempotent(self):
        limiter = RateLimiter(cleanup_interval_seconds=1)
        await limiter.start_cleanup()
        task1 = limiter._cleanup_task

        await limiter.start_cleanup()
        task2 = limiter._cleanup_task

        assert task1 is task2
        await limiter.stop_cleanup()


# ===========================================================================
# Global Instance
# ===========================================================================


class TestGlobalInstance:
    """Tests for global rate limiter instance management."""

    def test_init_rate_limiter(self):
        custom = {
            "custom": RateLimitConfig(name="custom", max_requests=5, window_seconds=30),
        }
        limiter = init_rate_limiter(limits=custom)
        assert "custom" in limiter._limits

        # get_rate_limiter should return the same instance
        assert get_rate_limiter() is limiter

    def test_get_rate_limiter_creates_default(self):
        # Reset global
        import shared.security.rate_limiter as module

        module._rate_limiter = None

        limiter = get_rate_limiter()
        assert limiter is not None
        assert "chat" in limiter._limits


# ===========================================================================
# Concurrent Access
# ===========================================================================


class TestRateLimiterConcurrency:
    """Tests for concurrent access safety."""

    @pytest.mark.asyncio
    async def test_concurrent_requests_counted_correctly(self):
        limits = {
            "test": RateLimitConfig(name="test", max_requests=10, window_seconds=60),
        }
        limiter = RateLimiter(limits=limits)

        # Send 10 concurrent requests
        tasks = [limiter.check("test", "user-1") for _ in range(10)]
        results = await asyncio.gather(*tasks)

        allowed_count = sum(1 for allowed, _ in results if allowed)
        rejected_count = sum(1 for allowed, _ in results if not allowed)

        # All 10 should be allowed (limit is 10)
        assert allowed_count == 10
        assert rejected_count == 0

    @pytest.mark.asyncio
    async def test_concurrent_over_limit(self):
        limits = {
            "test": RateLimitConfig(name="test", max_requests=5, window_seconds=60),
        }
        limiter = RateLimiter(limits=limits)

        # Send 10 concurrent requests (limit is 5)
        tasks = [limiter.check("test", "user-1") for _ in range(10)]
        results = await asyncio.gather(*tasks)

        allowed_count = sum(1 for allowed, _ in results if allowed)
        rejected_count = sum(1 for allowed, _ in results if not allowed)

        assert allowed_count == 5
        assert rejected_count == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
