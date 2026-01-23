"""
Tests for rate limiting middleware.
"""
import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException, Request

from middleware.rate_limit import rate_limit_login, rate_limit_api
from utils.rate_limit import InMemoryRateLimiter


@pytest.fixture
def mock_request():
    """Create mock request with client IP."""
    request = Mock(spec=Request)
    request.client = Mock()
    request.client.host = "127.0.0.1"
    return request


@pytest.fixture
def mock_request_no_client():
    """Create mock request without client info."""
    request = Mock(spec=Request)
    request.client = None
    return request


@pytest.fixture
def reset_rate_limiter():
    """Reset rate limiter before each test."""
    from utils.rate_limit import rate_limiter
    if hasattr(rate_limiter, '_requests'):
        rate_limiter._requests.clear()
    yield
    if hasattr(rate_limiter, '_requests'):
        rate_limiter._requests.clear()


@pytest.mark.asyncio
async def test_rate_limit_login_success(mock_request, reset_rate_limiter):
    """Test successful login rate limit check."""
    result = await rate_limit_login(mock_request)

    assert "remaining" in result
    assert result["remaining"] >= 0


@pytest.mark.asyncio
async def test_rate_limit_login_exceeded(mock_request, reset_rate_limiter):
    """Test login rate limit exceeded."""
    # Make 5 successful requests (the limit)
    for _ in range(5):
        await rate_limit_login(mock_request)

    # 6th request should be blocked
    with pytest.raises(HTTPException) as exc_info:
        await rate_limit_login(mock_request)

    assert exc_info.value.status_code == 429
    assert "too many" in str(exc_info.value.detail).lower()
    assert exc_info.value.headers["Retry-After"] == "60"


@pytest.mark.asyncio
async def test_rate_limit_login_remaining_count(mock_request, reset_rate_limiter):
    """Test that remaining count decreases correctly."""
    result1 = await rate_limit_login(mock_request)
    assert result1["remaining"] == 4  # Started with 5, used 1

    result2 = await rate_limit_login(mock_request)
    assert result2["remaining"] == 3  # Used 2

    result3 = await rate_limit_login(mock_request)
    assert result3["remaining"] == 2  # Used 3


@pytest.mark.asyncio
async def test_rate_limit_login_no_client_ip(mock_request_no_client, reset_rate_limiter):
    """Test rate limit with no client IP (uses 'unknown')."""
    result = await rate_limit_login(mock_request_no_client)

    assert "remaining" in result
    assert result["remaining"] >= 0


@pytest.mark.asyncio
async def test_rate_limit_api_success(mock_request, reset_rate_limiter):
    """Test successful API rate limit check."""
    result = await rate_limit_api(mock_request)

    assert "remaining" in result
    assert result["remaining"] >= 0


@pytest.mark.asyncio
async def test_rate_limit_api_exceeded(mock_request, reset_rate_limiter):
    """Test API rate limit exceeded."""
    # Make 100 successful requests (the limit)
    for _ in range(100):
        await rate_limit_api(mock_request)

    # 101st request should be blocked
    with pytest.raises(HTTPException) as exc_info:
        await rate_limit_api(mock_request)

    assert exc_info.value.status_code == 429
    assert "rate limit exceeded" in str(exc_info.value.detail).lower()
    assert exc_info.value.headers["Retry-After"] == "60"


@pytest.mark.asyncio
async def test_rate_limit_api_remaining_count(mock_request, reset_rate_limiter):
    """Test that API remaining count decreases correctly."""
    result1 = await rate_limit_api(mock_request)
    assert result1["remaining"] == 99  # Started with 100, used 1

    result2 = await rate_limit_api(mock_request)
    assert result2["remaining"] == 98  # Used 2


@pytest.mark.asyncio
async def test_rate_limit_different_ips(reset_rate_limiter):
    """Test that different IPs have separate rate limits."""
    request1 = Mock(spec=Request)
    request1.client = Mock()
    request1.client.host = "192.168.1.1"

    request2 = Mock(spec=Request)
    request2.client = Mock()
    request2.client.host = "192.168.1.2"

    # Each IP should have its own limit
    result1 = await rate_limit_login(request1)
    result2 = await rate_limit_login(request2)

    # Both should have 4 remaining (used 1 each)
    assert result1["remaining"] == 4
    assert result2["remaining"] == 4


@pytest.mark.asyncio
async def test_rate_limit_login_and_api_separate(mock_request, reset_rate_limiter):
    """Test that login and API rate limits are separate."""
    # Use login endpoint
    login_result = await rate_limit_login(mock_request)
    assert login_result["remaining"] == 4  # Login limit: 5-1=4

    # Use API endpoint - should have separate counter
    api_result = await rate_limit_api(mock_request)
    assert api_result["remaining"] == 99  # API limit: 100-1=99


@pytest.mark.asyncio
async def test_rate_limit_sliding_window():
    """Test sliding window behavior (requests expire)."""
    rate_limiter = InMemoryRateLimiter()

    # Make 5 requests
    for i in range(5):
        is_allowed, remaining = rate_limiter.is_allowed(
            key="test_key",
            max_requests=5,
            window_minutes=1,
        )
        assert is_allowed is True

    # 6th request should fail
    is_allowed, remaining = rate_limiter.is_allowed(
        key="test_key",
        max_requests=5,
        window_minutes=1,
    )
    assert is_allowed is False
    assert remaining == 0


@pytest.mark.asyncio
async def test_rate_limit_reset():
    """Test resetting rate limit for a key."""
    rate_limiter = InMemoryRateLimiter()

    # Make some requests
    for _ in range(3):
        rate_limiter.is_allowed("test_key", max_requests=5, window_minutes=1)

    # Reset the key
    rate_limiter.reset("test_key")

    # Should be able to make 5 more requests
    is_allowed, remaining = rate_limiter.is_allowed(
        "test_key",
        max_requests=5,
        window_minutes=1,
    )
    assert is_allowed is True
    assert remaining == 4  # Full limit restored


@pytest.mark.asyncio
async def test_rate_limit_cleanup_old_entries():
    """Test cleaning up old rate limit entries."""
    rate_limiter = InMemoryRateLimiter()

    # Add some requests
    rate_limiter.is_allowed("key1", max_requests=5, window_minutes=1)
    rate_limiter.is_allowed("key2", max_requests=5, window_minutes=1)

    # Cleanup with short max_age should not remove recent entries
    rate_limiter.cleanup_old_entries(max_age_minutes=60)

    # Keys should still exist
    assert "key1" in rate_limiter._requests
    assert "key2" in rate_limiter._requests


@pytest.mark.asyncio
async def test_rate_limit_concurrent_requests(mock_request, reset_rate_limiter):
    """Test rate limiting with concurrent requests."""
    import asyncio

    async def make_request():
        try:
            return await rate_limit_login(mock_request)
        except HTTPException:
            return None

    # Make 10 concurrent requests (limit is 5)
    tasks = [make_request() for _ in range(10)]
    results = await asyncio.gather(*tasks)

    # Some should succeed, some should fail
    successful = [r for r in results if r is not None]
    failed = [r for r in results if r is None]

    # At least 5 should succeed (the limit)
    assert len(successful) >= 5
    # At least some should fail
    assert len(failed) >= 5


@pytest.mark.asyncio
async def test_rate_limit_boundary_condition(mock_request, reset_rate_limiter):
    """Test exact boundary at rate limit."""
    # Make exactly 5 requests (the limit)
    for i in range(5):
        result = await rate_limit_login(mock_request)
        expected_remaining = 4 - i
        assert result["remaining"] == expected_remaining

    # Next request should fail
    with pytest.raises(HTTPException):
        await rate_limit_login(mock_request)


@pytest.mark.asyncio
async def test_rate_limit_multiple_keys():
    """Test rate limiting with multiple different keys."""
    rate_limiter = InMemoryRateLimiter()

    # Test with different keys
    keys = ["key1", "key2", "key3"]

    for key in keys:
        is_allowed, remaining = rate_limiter.is_allowed(
            key=key,
            max_requests=5,
            window_minutes=1,
        )
        assert is_allowed is True
        assert remaining == 4  # Each key starts fresh


@pytest.mark.asyncio
async def test_rate_limit_empty_requests():
    """Test rate limiter with no prior requests."""
    rate_limiter = InMemoryRateLimiter()

    is_allowed, remaining = rate_limiter.is_allowed(
        key="new_key",
        max_requests=10,
        window_minutes=1,
    )

    assert is_allowed is True
    assert remaining == 9  # 10 - 1 used


@pytest.mark.asyncio
async def test_rate_limit_redis_fallback():
    """Test fallback to in-memory when Redis fails."""
    with patch('utils.rate_limit.RedisRateLimiter') as mock_redis:
        mock_redis.side_effect = Exception("Redis connection failed")

        from utils.rate_limit import create_rate_limiter
        rate_limiter = create_rate_limiter()

        # Should fall back to in-memory
        assert isinstance(rate_limiter, InMemoryRateLimiter)


@pytest.mark.asyncio
async def test_rate_limit_window_expiration():
    """Test that requests outside window are not counted."""
    from datetime import datetime, timedelta

    rate_limiter = InMemoryRateLimiter()

    # Manually add old requests (outside window)
    old_time = datetime.utcnow() - timedelta(minutes=5)
    rate_limiter._requests["test_key"] = [old_time] * 10  # 10 old requests

    # New request should succeed (old requests expired)
    is_allowed, remaining = rate_limiter.is_allowed(
        key="test_key",
        max_requests=5,
        window_minutes=1,
    )

    assert is_allowed is True
    assert remaining == 4  # Should start fresh


@pytest.mark.asyncio
async def test_rate_limit_zero_remaining():
    """Test behavior when remaining count reaches zero."""
    rate_limiter = InMemoryRateLimiter()

    # Make max_requests - 1 requests
    for _ in range(4):
        rate_limiter.is_allowed("test_key", max_requests=5, window_minutes=1)

    # Last allowed request
    is_allowed, remaining = rate_limiter.is_allowed(
        "test_key",
        max_requests=5,
        window_minutes=1,
    )
    assert is_allowed is True
    assert remaining == 0  # Used all requests

    # Next request should fail
    is_allowed, remaining = rate_limiter.is_allowed(
        "test_key",
        max_requests=5,
        window_minutes=1,
    )
    assert is_allowed is False
    assert remaining == 0
