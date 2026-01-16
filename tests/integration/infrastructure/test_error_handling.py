"""
Integration tests for error handling infrastructure.

Tests the error handling modules across Grid AutoPilot services.
"""

import pytest
import asyncio
import time
from typing import Optional
import sys
from pathlib import Path

# Add shared modules to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared"))

from errors.error_handler import (
    GridAutopilotError,
    ValidationError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    RateLimitError,
    ServiceUnavailableError,
    TimeoutError as GridTimeoutError,
    retry_with_backoff,
    CircuitBreaker,
)


class TestGridAutopilotErrors:
    """Test custom error classes."""

    def test_validation_error(self):
        """Test ValidationError creation and attributes."""
        error = ValidationError("test-field", "Invalid value", details={"min": 0, "max": 100})

        assert error.field == "test-field"
        assert error.message == "Invalid value"
        assert error.details == {"min": 0, "max": 100}
        assert error.status_code == 400
        assert str(error) == "Validation error in field 'test-field': Invalid value"

    def test_authentication_error(self):
        """Test AuthenticationError creation."""
        error = AuthenticationError("Invalid token")

        assert error.message == "Invalid token"
        assert error.status_code == 401

    def test_authorization_error(self):
        """Test AuthorizationError creation."""
        error = AuthorizationError("admin", "delete_user")

        assert error.resource == "admin"
        assert error.action == "delete_user"
        assert error.status_code == 403
        assert "admin" in error.message
        assert "delete_user" in error.message

    def test_not_found_error(self):
        """Test NotFoundError creation."""
        error = NotFoundError("User", "user-123")

        assert error.resource_type == "User"
        assert error.resource_id == "user-123"
        assert error.status_code == 404
        assert "User" in error.message
        assert "user-123" in error.message

    def test_rate_limit_error(self):
        """Test RateLimitError creation."""
        error = RateLimitError(limit=100, window=60, retry_after=30)

        assert error.limit == 100
        assert error.window == 60
        assert error.retry_after == 30
        assert error.status_code == 429

    def test_service_unavailable_error(self):
        """Test ServiceUnavailableError creation."""
        error = ServiceUnavailableError("database", "Connection pool exhausted")

        assert error.service == "database"
        assert error.reason == "Connection pool exhausted"
        assert error.status_code == 503
        assert "database" in error.message

    def test_timeout_error(self):
        """Test TimeoutError creation."""
        error = GridTimeoutError("api-call", 30.0)

        assert error.operation == "api-call"
        assert error.timeout_seconds == 30.0
        assert error.status_code == 504

    def test_error_to_dict(self):
        """Test error serialization to dict."""
        error = ValidationError("email", "Invalid format", details={"pattern": "^[a-z]+@[a-z]+\\.[a-z]+$"})

        error_dict = error.to_dict()

        assert error_dict["error"] == "ValidationError"
        assert error_dict["message"] == "Validation error in field 'email': Invalid format"
        assert error_dict["status_code"] == 400
        assert error_dict["field"] == "email"
        assert error_dict["details"]["pattern"] == "^[a-z]+@[a-z]+\\.[a-z]+$"
        assert "timestamp" in error_dict


class TestRetryWithBackoff:
    """Test retry decorator."""

    @pytest.mark.asyncio
    async def test_retry_success_on_first_attempt(self):
        """Test function succeeds on first attempt."""
        call_count = 0

        @retry_with_backoff(max_retries=3, base_delay=0.1)
        async def successful_function():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await successful_function()

        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_success_on_third_attempt(self):
        """Test function succeeds after retries."""
        call_count = 0

        @retry_with_backoff(max_retries=5, base_delay=0.1)
        async def flaky_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"

        result = await flaky_function()

        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted(self):
        """Test all retries exhausted."""
        call_count = 0

        @retry_with_backoff(max_retries=3, base_delay=0.1)
        async def always_fails():
            nonlocal call_count
            call_count += 1
            raise Exception("Permanent failure")

        with pytest.raises(Exception, match="Permanent failure"):
            await always_fails()

        assert call_count == 4  # Initial + 3 retries

    @pytest.mark.asyncio
    async def test_retry_with_specific_exceptions(self):
        """Test retry only on specific exceptions."""
        call_count = 0

        @retry_with_backoff(max_retries=3, base_delay=0.1, retryable_exceptions=(ValueError,))
        async def specific_exception_function():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("Retryable")
            elif call_count == 2:
                raise TypeError("Not retryable")
            return "success"

        # Should not retry on TypeError
        with pytest.raises(TypeError):
            await specific_exception_function()

        assert call_count == 2  # Initial + 1 retry on ValueError, then TypeError

    @pytest.mark.asyncio
    async def test_retry_exponential_backoff(self):
        """Test exponential backoff timing."""
        call_times = []

        @retry_with_backoff(max_retries=3, base_delay=0.1)
        async def timing_function():
            call_times.append(time.time())
            if len(call_times) < 3:
                raise Exception("Retry")
            return "success"

        await timing_function()

        # Verify exponential backoff: delays should be ~0.1, ~0.2, then success
        assert len(call_times) == 3
        delay1 = call_times[1] - call_times[0]
        delay2 = call_times[2] - call_times[1]

        assert 0.08 < delay1 < 0.15  # ~0.1s ± jitter
        assert 0.15 < delay2 < 0.30  # ~0.2s ± jitter


class TestCircuitBreaker:
    """Test circuit breaker pattern."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_closed_state(self):
        """Test circuit breaker in CLOSED state (normal operation)."""
        breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=1.0,
            expected_exception=Exception
        )

        async def successful_call():
            return "success"

        result = await breaker.call(successful_call)

        assert result == "success"
        assert breaker.state == "CLOSED"
        assert breaker.failure_count == 0

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_after_threshold(self):
        """Test circuit breaker opens after failure threshold."""
        breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=1.0,
            expected_exception=Exception
        )

        async def failing_call():
            raise Exception("Service unavailable")

        # Fail 3 times to reach threshold
        for _ in range(3):
            with pytest.raises(Exception):
                await breaker.call(failing_call)

        # Circuit should now be OPEN
        assert breaker.state == "OPEN"
        assert breaker.failure_count == 3

        # Next call should fail fast without executing function
        with pytest.raises(Exception, match="Circuit breaker is OPEN"):
            await breaker.call(failing_call)

    @pytest.mark.asyncio
    async def test_circuit_breaker_half_open_recovery(self):
        """Test circuit breaker transitions to HALF_OPEN and recovers."""
        breaker = CircuitBreaker(
            failure_threshold=2,
            recovery_timeout=0.5,  # Short timeout for testing
            expected_exception=Exception
        )

        call_count = 0

        async def flaky_call():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise Exception("Fail")
            return "success"

        # Fail twice to open circuit
        for _ in range(2):
            with pytest.raises(Exception):
                await breaker.call(flaky_call)

        assert breaker.state == "OPEN"

        # Wait for recovery timeout
        await asyncio.sleep(0.6)

        # Next call should transition to HALF_OPEN and succeed
        result = await breaker.call(flaky_call)

        assert result == "success"
        assert breaker.state == "CLOSED"
        assert breaker.failure_count == 0

    @pytest.mark.asyncio
    async def test_circuit_breaker_half_open_failure(self):
        """Test circuit breaker stays OPEN if HALF_OPEN test fails."""
        breaker = CircuitBreaker(
            failure_threshold=2,
            recovery_timeout=0.5,
            expected_exception=Exception
        )

        async def always_fails():
            raise Exception("Always fails")

        # Open circuit
        for _ in range(2):
            with pytest.raises(Exception):
                await breaker.call(always_fails)

        assert breaker.state == "OPEN"

        # Wait for recovery timeout
        await asyncio.sleep(0.6)

        # HALF_OPEN test should fail and reopen circuit
        with pytest.raises(Exception):
            await breaker.call(always_fails)

        assert breaker.state == "OPEN"

    @pytest.mark.asyncio
    async def test_circuit_breaker_success_resets_count(self):
        """Test successful calls reset failure count."""
        breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=1.0,
            expected_exception=Exception
        )

        call_count = 0

        async def mixed_call():
            nonlocal call_count
            call_count += 1
            if call_count in [1, 3]:  # Fail on 1st and 3rd calls
                raise Exception("Fail")
            return "success"

        # Call 1: Fail (count = 1)
        with pytest.raises(Exception):
            await breaker.call(mixed_call)
        assert breaker.failure_count == 1

        # Call 2: Success (count reset to 0)
        result = await breaker.call(mixed_call)
        assert result == "success"
        assert breaker.failure_count == 0

        # Call 3: Fail (count = 1)
        with pytest.raises(Exception):
            await breaker.call(mixed_call)
        assert breaker.failure_count == 1

        # Circuit should still be CLOSED (didn't reach threshold)
        assert breaker.state == "CLOSED"


class TestErrorHandlerIntegration:
    """Integration tests for error handlers in services."""

    @pytest.mark.skip(reason="Requires running service")
    def test_validation_error_response(self):
        """Test ValidationError response from service endpoint."""
        import requests

        # Example: Call an endpoint that triggers validation error
        response = requests.post(
            "http://localhost:8000/v1/completions",
            json={"max_tokens": -1}  # Invalid value
        )

        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert data["error"] == "ValidationError"

    @pytest.mark.skip(reason="Requires running service")
    def test_not_found_error_response(self):
        """Test NotFoundError response from service endpoint."""
        import requests

        response = requests.get("http://localhost:8000/api/v1/templates/nonexistent")

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"] == "NotFoundError"

    @pytest.mark.skip(reason="Requires running service")
    def test_service_unavailable_error_response(self):
        """Test ServiceUnavailableError when dependency is down."""
        import requests

        # This would require a service with a down dependency
        # Placeholder for integration testing
        pass


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "-s"])
