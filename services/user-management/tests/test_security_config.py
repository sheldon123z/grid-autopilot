"""
Security configuration tests for P0 security fixes.

Tests cover:
1. JWT secret key validation and enforcement
2. Order By parameter whitelist (SQL injection prevention)
3. Rate limit configuration

OWASP References:
- A03:2021 - Injection
- A05:2021 - Security Misconfiguration
- A07:2021 - Identification and Authentication Failures
"""
import os
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi import HTTPException
from fastapi.testclient import TestClient


class TestJWTSecretEnforcement:
    """Test JWT secret key validation and enforcement.

    OWASP A07:2021 - Identification and Authentication Failures
    """

    def test_jwt_secret_secure_with_strong_key(self):
        """Test that a strong JWT key is detected as secure."""
        from config import Settings

        # Create settings with a strong key
        with patch.dict(os.environ, {
            "JWT_SECRET_KEY": "a" * 64,  # 64 character key
            "DATABASE_URL": "sqlite+aiosqlite:///./test.db"
        }, clear=False):
            test_settings = Settings()
            assert test_settings.is_jwt_secret_secure is True

    def test_jwt_secret_insecure_with_default_key(self):
        """Test that default JWT key is detected as insecure."""
        from config import Settings

        with patch.dict(os.environ, {
            "JWT_SECRET_KEY": "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
            "DATABASE_URL": "sqlite+aiosqlite:///./test.db"
        }, clear=False):
            test_settings = Settings()
            assert test_settings.is_jwt_secret_secure is False

    def test_jwt_secret_insecure_with_short_key(self):
        """Test that short JWT key (< 32 chars) is detected as insecure."""
        from config import Settings

        with patch.dict(os.environ, {
            "JWT_SECRET_KEY": "short_key",  # Less than 32 characters
            "DATABASE_URL": "sqlite+aiosqlite:///./test.db"
        }, clear=False):
            test_settings = Settings()
            assert test_settings.is_jwt_secret_secure is False

    def test_jwt_secret_insecure_with_common_weak_keys(self):
        """Test that common weak keys are detected as insecure."""
        from config import Settings

        weak_keys = ["secret", "changeme", "your-secret-key-change-this-in-production"]

        for weak_key in weak_keys:
            with patch.dict(os.environ, {
                "JWT_SECRET_KEY": weak_key,
                "DATABASE_URL": "sqlite+aiosqlite:///./test.db"
            }, clear=False):
                test_settings = Settings()
                assert test_settings.is_jwt_secret_secure is False, f"Key '{weak_key}' should be insecure"

    @pytest.mark.asyncio
    async def test_app_startup_fails_in_production_with_insecure_jwt(self):
        """Test that app startup fails in production with insecure JWT secret."""
        # This test verifies the RuntimeError is raised in the lifespan function
        from contextlib import asynccontextmanager
        from unittest.mock import MagicMock

        # Mock settings to simulate production with insecure key
        mock_settings = MagicMock()
        mock_settings.DEBUG = False
        mock_settings.is_jwt_secret_secure = False
        mock_settings.SERVICE_NAME = "test-service"
        mock_settings.VERSION = "0.0.1"

        with patch('main.settings', mock_settings):
            from main import lifespan

            with pytest.raises(RuntimeError) as exc_info:
                async with lifespan(MagicMock()):
                    pass

            assert "SECURITY CRITICAL" in str(exc_info.value)
            assert "JWT_SECRET_KEY" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_app_startup_succeeds_in_debug_with_insecure_jwt(self):
        """Test that app startup succeeds in DEBUG mode with insecure JWT (with warning)."""
        from unittest.mock import MagicMock

        # Mock settings to simulate debug mode with insecure key
        mock_settings = MagicMock()
        mock_settings.DEBUG = True
        mock_settings.is_jwt_secret_secure = False
        mock_settings.SERVICE_NAME = "test-service"
        mock_settings.VERSION = "0.0.1"

        with patch('main.settings', mock_settings):
            from main import lifespan

            # Should not raise - just log warning
            async with lifespan(MagicMock()):
                pass  # Success


class TestOrderByWhitelist:
    """Test Order By parameter whitelist for SQL injection prevention.

    OWASP A03:2021 - Injection
    """

    def test_user_sort_field_enum_values(self):
        """Test that UserSortField enum contains expected safe values."""
        from api.user_routes import UserSortField

        # Verify enum values
        assert UserSortField.CREATED_AT.value == "created_at"
        assert UserSortField.UPDATED_AT.value == "updated_at"
        assert UserSortField.USERNAME.value == "username"
        assert UserSortField.EMAIL.value == "email"
        assert UserSortField.LAST_LOGIN_AT.value == "last_login_at"

    def test_user_sort_field_enum_is_str_enum(self):
        """Test that UserSortField is a string enum for FastAPI compatibility."""
        from api.user_routes import UserSortField
        from enum import Enum

        assert issubclass(UserSortField, str)
        assert issubclass(UserSortField, Enum)

    def test_invalid_order_by_rejected_by_fastapi(self):
        """Test that invalid order_by values are rejected with 422 error.

        FastAPI automatically validates Enum parameters and returns 422
        for invalid values, preventing SQL injection.
        """
        import sys
        from pathlib import Path

        # Add the service directory to the path
        service_path = str(Path(__file__).parent.parent)
        if service_path not in sys.path:
            sys.path.insert(0, service_path)

        # Create test client with mocked dependencies
        with patch('main.settings') as mock_settings:
            mock_settings.DEBUG = True
            mock_settings.is_jwt_secret_secure = True
            mock_settings.SERVICE_NAME = "test"
            mock_settings.VERSION = "0.0.1"
            mock_settings.CORS_ORIGINS = ["http://localhost:3000"]

            from main import app
            client = TestClient(app, raise_server_exceptions=False)

            # Test SQL injection attempt via order_by parameter
            # FastAPI should reject this with 422 because it's not a valid enum value
            response = client.get(
                "/api/v1/users/cursor?order_by=id;DROP TABLE users",
                headers={"Authorization": "Bearer fake_token"}
            )

            # Should be 422 (validation error) or 401 (unauthorized)
            # The key point is it should NOT be 200 or 500
            assert response.status_code in [401, 422], \
                f"Expected 401 or 422, got {response.status_code}"

    def test_valid_order_by_accepted(self):
        """Test that valid order_by enum values are accepted."""
        from api.user_routes import UserSortField

        valid_values = ["created_at", "updated_at", "username", "email", "last_login_at"]

        for value in valid_values:
            # Should be able to create enum from valid value
            sort_field = UserSortField(value)
            assert sort_field.value == value


class TestRateLimitConfiguration:
    """Test rate limit configuration.

    OWASP A05:2021 - Security Misconfiguration
    """

    def test_rate_limit_config_defaults(self):
        """Test that rate limit configuration has sensible defaults."""
        from config import settings

        # Login rate limits
        assert settings.RATE_LIMIT_LOGIN_MAX >= 1
        assert settings.RATE_LIMIT_LOGIN_MAX <= 20  # Should not be too high
        assert settings.RATE_LIMIT_LOGIN_WINDOW >= 30  # At least 30 seconds

        # API rate limits
        assert settings.RATE_LIMIT_API_MAX >= 10
        assert settings.RATE_LIMIT_API_WINDOW >= 30

        # Trusted IPs should be a list
        assert isinstance(settings.RATE_LIMIT_TRUSTED_IPS, list)

    def test_rate_limit_config_customizable(self):
        """Test that rate limit configuration can be customized via env vars."""
        from config import Settings

        with patch.dict(os.environ, {
            "RATE_LIMIT_LOGIN_MAX": "10",
            "RATE_LIMIT_LOGIN_WINDOW": "120",
            "RATE_LIMIT_API_MAX": "200",
            "RATE_LIMIT_API_WINDOW": "30",
            "DATABASE_URL": "sqlite+aiosqlite:///./test.db"
        }, clear=False):
            test_settings = Settings()
            assert test_settings.RATE_LIMIT_LOGIN_MAX == 10
            assert test_settings.RATE_LIMIT_LOGIN_WINDOW == 120
            assert test_settings.RATE_LIMIT_API_MAX == 200
            assert test_settings.RATE_LIMIT_API_WINDOW == 30

    @pytest.mark.asyncio
    async def test_rate_limit_middleware_uses_config(self):
        """Test that rate limit middleware reads from configuration."""
        from middleware.rate_limit import rate_limit_login, rate_limit_api
        from config import settings
        from unittest.mock import MagicMock, AsyncMock

        # Create mock request
        mock_request = MagicMock()
        mock_request.client.host = "192.168.1.100"
        mock_request.headers = {}

        # Mock the rate_limiter
        with patch('middleware.rate_limit.rate_limiter') as mock_limiter:
            mock_limiter.is_allowed.return_value = (True, 4)

            # Call login rate limiter
            await rate_limit_login(mock_request)

            # Verify it uses config values
            mock_limiter.is_allowed.assert_called_with(
                key=f"login:192.168.1.100",
                max_requests=settings.RATE_LIMIT_LOGIN_MAX,
                window_minutes=max(1, settings.RATE_LIMIT_LOGIN_WINDOW // 60),
            )

    @pytest.mark.asyncio
    async def test_trusted_ip_bypasses_rate_limit(self):
        """Test that trusted IPs bypass rate limiting."""
        from middleware.rate_limit import rate_limit_login
        from unittest.mock import MagicMock

        mock_request = MagicMock()
        mock_request.client.host = "10.0.0.1"
        mock_request.headers = {}

        # Mock settings with trusted IP
        with patch('middleware.rate_limit.settings') as mock_settings:
            mock_settings.RATE_LIMIT_TRUSTED_IPS = ["10.0.0.1"]
            mock_settings.RATE_LIMIT_LOGIN_MAX = 5
            mock_settings.RATE_LIMIT_LOGIN_WINDOW = 60

            with patch('middleware.rate_limit.rate_limiter') as mock_limiter:
                result = await rate_limit_login(mock_request)

                # Rate limiter should NOT be called for trusted IP
                mock_limiter.is_allowed.assert_not_called()

                # Should return trusted flag
                assert result.get("trusted") is True

    @pytest.mark.asyncio
    async def test_rate_limit_exceeded_returns_429(self):
        """Test that exceeding rate limit returns 429 status."""
        from middleware.rate_limit import rate_limit_login
        from fastapi import HTTPException
        from unittest.mock import MagicMock

        mock_request = MagicMock()
        mock_request.client.host = "192.168.1.100"
        mock_request.headers = {}

        with patch('middleware.rate_limit.settings') as mock_settings:
            mock_settings.RATE_LIMIT_TRUSTED_IPS = []
            mock_settings.RATE_LIMIT_LOGIN_MAX = 5
            mock_settings.RATE_LIMIT_LOGIN_WINDOW = 60

            with patch('middleware.rate_limit.rate_limiter') as mock_limiter:
                mock_limiter.is_allowed.return_value = (False, 0)

                with pytest.raises(HTTPException) as exc_info:
                    await rate_limit_login(mock_request)

                assert exc_info.value.status_code == 429
                assert "Retry-After" in exc_info.value.headers


class TestClientIPExtraction:
    """Test client IP extraction for rate limiting."""

    @pytest.mark.asyncio
    async def test_ip_extraction_from_x_forwarded_for(self):
        """Test IP extraction from X-Forwarded-For header."""
        from middleware.rate_limit import _get_client_ip
        from unittest.mock import MagicMock

        mock_request = MagicMock()
        mock_request.headers = {"X-Forwarded-For": "203.0.113.1, 192.168.1.1"}
        mock_request.client.host = "10.0.0.1"

        ip = _get_client_ip(mock_request)
        assert ip == "203.0.113.1"  # Should get first IP from chain

    @pytest.mark.asyncio
    async def test_ip_extraction_from_x_real_ip(self):
        """Test IP extraction from X-Real-IP header."""
        from middleware.rate_limit import _get_client_ip
        from unittest.mock import MagicMock

        mock_request = MagicMock()
        mock_request.headers = {"X-Real-IP": "203.0.113.2"}
        mock_request.client.host = "10.0.0.1"

        ip = _get_client_ip(mock_request)
        assert ip == "203.0.113.2"

    @pytest.mark.asyncio
    async def test_ip_extraction_fallback_to_client_host(self):
        """Test IP extraction falls back to request.client.host."""
        from middleware.rate_limit import _get_client_ip
        from unittest.mock import MagicMock

        mock_request = MagicMock()
        mock_request.headers = {}  # No proxy headers
        mock_request.client.host = "192.168.1.100"

        ip = _get_client_ip(mock_request)
        assert ip == "192.168.1.100"


class TestSecurityIntegration:
    """Integration tests for security fixes."""

    def test_all_security_configs_present(self):
        """Test that all required security configurations are present."""
        from config import settings

        # JWT Security
        assert hasattr(settings, 'JWT_SECRET_KEY')
        assert hasattr(settings, 'is_jwt_secret_secure')

        # Rate Limiting
        assert hasattr(settings, 'RATE_LIMIT_LOGIN_MAX')
        assert hasattr(settings, 'RATE_LIMIT_LOGIN_WINDOW')
        assert hasattr(settings, 'RATE_LIMIT_API_MAX')
        assert hasattr(settings, 'RATE_LIMIT_API_WINDOW')
        assert hasattr(settings, 'RATE_LIMIT_TRUSTED_IPS')

        # Password Security
        assert hasattr(settings, 'PASSWORD_MIN_LENGTH')
        assert hasattr(settings, 'PASSWORD_BCRYPT_ROUNDS')

    def test_user_sort_field_enum_exists(self):
        """Test that UserSortField enum is properly defined."""
        from api.user_routes import UserSortField

        # Should have at least the basic sort fields
        assert len(UserSortField) >= 3


# Run with: pytest tests/test_security_config.py -v
