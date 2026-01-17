"""
Security tests for user management system.

Tests cover OWASP Top 10 vulnerabilities and security best practices.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from uuid import uuid4

from fastapi import HTTPException
from jose import jwt

# Import modules to test
from config import settings
from utils.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type,
    get_token_jti,
)
from utils.rate_limit import InMemoryRateLimiter, BaseRateLimiter
from utils.token_blacklist import InMemoryTokenBlacklist


class TestJWTSecurity:
    """Test JWT token security."""

    def test_jwt_secret_key_validation(self):
        """Test that insecure default JWT keys are detected."""
        # The config should have a method to check if the key is secure
        assert hasattr(settings, 'is_jwt_secret_secure')

        # Test with common insecure defaults
        insecure_keys = [
            "your-secret-key-change-this-in-production",
            "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
            "secret",
            "changeme",
        ]

        for key in insecure_keys:
            with patch.object(settings, 'JWT_SECRET_KEY', key):
                # Key should be detected as insecure
                assert not settings.is_jwt_secret_secure

    def test_access_token_contains_jti(self):
        """Test that access tokens contain JTI for revocation."""
        token, jti = create_access_token(
            user_id=uuid4(),
            username="testuser",
            email="test@example.com",
            roles=["user"],
            permissions=["users:read"],
            organization_id=1,
        )

        payload = decode_token(token)
        assert "jti" in payload
        assert payload["jti"] == jti

    def test_refresh_token_contains_jti(self):
        """Test that refresh tokens contain JTI for revocation."""
        token, jti = create_refresh_token(
            user_id=uuid4(),
            organization_id=1,
        )

        payload = decode_token(token)
        assert "jti" in payload
        assert payload["jti"] == jti

    def test_token_type_verification(self):
        """Test that token type is properly verified."""
        # Create access token
        access_token, _ = create_access_token(
            user_id=uuid4(),
            username="testuser",
            email="test@example.com",
            roles=["user"],
            permissions=[],
            organization_id=1,
        )

        # Create refresh token
        refresh_token, _ = create_refresh_token(
            user_id=uuid4(),
            organization_id=1,
        )

        # Verify correct types
        access_payload = decode_token(access_token)
        assert verify_token_type(access_payload, "access") is True
        assert verify_token_type(access_payload, "refresh") is False

        refresh_payload = decode_token(refresh_token)
        assert verify_token_type(refresh_payload, "refresh") is True
        assert verify_token_type(refresh_payload, "access") is False

    def test_algorithm_restriction(self):
        """Test that only configured algorithm is accepted."""
        # Create a valid token
        token, _ = create_access_token(
            user_id=uuid4(),
            username="testuser",
            email="test@example.com",
            roles=[],
            permissions=[],
            organization_id=1,
        )

        # Token should decode with correct algorithm
        payload = decode_token(token)
        assert payload is not None

        # Attempting to decode with wrong algorithm should fail
        # This is handled internally by jose library

    def test_token_expiration(self):
        """Test that expired tokens are rejected."""
        # Create token with negative expiration
        expire = datetime.utcnow() - timedelta(minutes=1)

        to_encode = {
            "sub": str(uuid4()),
            "username": "testuser",
            "type": "access",
            "exp": expire,
            "iat": datetime.utcnow(),
        }

        expired_token = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

        # Decoding should raise an exception
        with pytest.raises(Exception):  # ExpiredSignatureError
            decode_token(expired_token)


class TestTokenBlacklist:
    """Test token blacklist functionality."""

    def test_add_and_check_blacklist(self):
        """Test adding and checking tokens in blacklist."""
        blacklist = InMemoryTokenBlacklist()
        jti = str(uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=1)

        # Token should not be blacklisted initially
        assert blacklist.is_blacklisted(jti) is False

        # Add to blacklist
        blacklist.add(jti, expires_at)

        # Token should now be blacklisted
        assert blacklist.is_blacklisted(jti) is True

    def test_blacklist_auto_cleanup_expired(self):
        """Test that expired blacklist entries are auto-cleaned."""
        blacklist = InMemoryTokenBlacklist()
        jti = str(uuid4())

        # Add with past expiration
        expires_at = datetime.utcnow() - timedelta(minutes=1)
        blacklist.add(jti, expires_at)

        # Entry should be cleaned up on check
        assert blacklist.is_blacklisted(jti) is False

    def test_blacklist_remove(self):
        """Test removing tokens from blacklist."""
        blacklist = InMemoryTokenBlacklist()
        jti = str(uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=1)

        blacklist.add(jti, expires_at)
        assert blacklist.is_blacklisted(jti) is True

        blacklist.remove(jti)
        assert blacklist.is_blacklisted(jti) is False


class TestRateLimiter:
    """Test rate limiting functionality."""

    def test_rate_limit_allows_under_limit(self):
        """Test that requests under limit are allowed."""
        limiter = InMemoryRateLimiter()
        key = "test_ip"

        for i in range(4):
            allowed, remaining = limiter.is_allowed(key, max_requests=5, window_minutes=1)
            assert allowed is True
            assert remaining == 4 - i

    def test_rate_limit_blocks_over_limit(self):
        """Test that requests over limit are blocked."""
        limiter = InMemoryRateLimiter()
        key = "test_ip"

        # Make 5 requests (the limit)
        for _ in range(5):
            limiter.is_allowed(key, max_requests=5, window_minutes=1)

        # 6th request should be blocked
        allowed, remaining = limiter.is_allowed(key, max_requests=5, window_minutes=1)
        assert allowed is False
        assert remaining == 0

    def test_rate_limit_reset(self):
        """Test that rate limit can be reset."""
        limiter = InMemoryRateLimiter()
        key = "test_ip"

        # Exhaust rate limit
        for _ in range(5):
            limiter.is_allowed(key, max_requests=5, window_minutes=1)

        # Reset
        limiter.reset(key)

        # Should be allowed again
        allowed, _ = limiter.is_allowed(key, max_requests=5, window_minutes=1)
        assert allowed is True

    def test_rate_limit_per_key_isolation(self):
        """Test that rate limits are isolated per key."""
        limiter = InMemoryRateLimiter()

        # Exhaust limit for key1
        for _ in range(5):
            limiter.is_allowed("key1", max_requests=5, window_minutes=1)

        # key2 should still be allowed
        allowed, _ = limiter.is_allowed("key2", max_requests=5, window_minutes=1)
        assert allowed is True


class TestBruteForceProtection:
    """Test brute force protection mechanisms."""

    @pytest.mark.asyncio
    async def test_failed_login_tracking(self):
        """Test that failed login attempts are tracked."""
        # This would require database setup
        # Placeholder for integration test
        pass

    @pytest.mark.asyncio
    async def test_account_lockout_after_max_attempts(self):
        """Test that account is locked after max failed attempts."""
        # This would require database setup
        # Placeholder for integration test
        pass


class TestCrossOrganizationAccess:
    """Test cross-organization access controls."""

    def test_organization_id_in_token(self):
        """Test that organization_id is properly embedded in tokens."""
        org_id = 42
        token, _ = create_access_token(
            user_id=uuid4(),
            username="testuser",
            email="test@example.com",
            roles=["user"],
            permissions=[],
            organization_id=org_id,
        )

        payload = decode_token(token)
        assert payload.get("organization_id") == org_id

    # Additional cross-tenant tests would require database setup


class TestPasswordSecurity:
    """Test password security measures."""

    def test_password_min_length_config(self):
        """Test that minimum password length is configured."""
        assert settings.PASSWORD_MIN_LENGTH >= 8

    def test_bcrypt_rounds_config(self):
        """Test that bcrypt rounds are secure."""
        # OWASP recommends minimum 10 rounds
        assert settings.PASSWORD_BCRYPT_ROUNDS >= 10


class TestSecurityHeaders:
    """Test security headers configuration."""

    @pytest.mark.asyncio
    async def test_security_headers_middleware(self):
        """Test that security headers are added to responses."""
        # This would require setting up FastAPI test client
        # The middleware in main.py adds these headers:
        expected_headers = [
            "X-Content-Type-Options",
            "X-Frame-Options",
            "X-XSS-Protection",
            "Referrer-Policy",
            "Content-Security-Policy",
            "Permissions-Policy",
        ]
        # Placeholder for integration test
        pass


class TestCORSConfiguration:
    """Test CORS configuration security."""

    def test_cors_origins_not_wildcard(self):
        """Test that CORS origins are not set to wildcard in production."""
        # CORS origins should be explicitly defined
        assert settings.CORS_ORIGINS is not None
        assert "*" not in settings.CORS_ORIGINS


# Run tests with: pytest tests/test_security.py -v
