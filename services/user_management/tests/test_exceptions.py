"""
Test unified exception handling.
"""

from datetime import datetime

import pytest
from exceptions import (AccountInactiveException, AccountLockedException,
                        AuthenticationException, DuplicateResourceException,
                        InvalidCredentialsException, InvalidTokenException,
                        OrganizationNotFoundException,
                        PasswordValidationException, PermissionDeniedException,
                        RateLimitExceededException, RoleNotFoundException,
                        UserNotFoundException, ValidationException)
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


class TestExceptionStatusCodes:
    """Test exception status codes and error codes."""

    def test_user_not_found_exception(self):
        """Test UserNotFoundException attributes."""
        exc = UserNotFoundException("User not found")
        assert exc.status_code == 404
        assert exc.error_code == "USER_NOT_FOUND"
        assert exc.message == "User not found"
        assert exc.details == {}

    def test_organization_not_found_exception(self):
        """Test OrganizationNotFoundException attributes."""
        exc = OrganizationNotFoundException("Organization not found")
        assert exc.status_code == 404
        assert exc.error_code == "ORGANIZATION_NOT_FOUND"

    def test_role_not_found_exception(self):
        """Test RoleNotFoundException attributes."""
        exc = RoleNotFoundException("Role not found")
        assert exc.status_code == 404
        assert exc.error_code == "ROLE_NOT_FOUND"

    def test_permission_denied_exception(self):
        """Test PermissionDeniedException attributes."""
        exc = PermissionDeniedException("Access denied")
        assert exc.status_code == 403
        assert exc.error_code == "PERMISSION_DENIED"

    def test_validation_exception(self):
        """Test ValidationException attributes."""
        exc = ValidationException("Validation failed", details={"field": "error"})
        assert exc.status_code == 422
        assert exc.error_code == "VALIDATION_ERROR"
        assert exc.details == {"field": "error"}

    def test_authentication_exception(self):
        """Test AuthenticationException attributes."""
        exc = AuthenticationException("Auth failed")
        assert exc.status_code == 401
        assert exc.error_code == "AUTHENTICATION_FAILED"

    def test_duplicate_resource_exception(self):
        """Test DuplicateResourceException attributes."""
        exc = DuplicateResourceException("Duplicate entry")
        assert exc.status_code == 409
        assert exc.error_code == "DUPLICATE_RESOURCE"

    def test_rate_limit_exceeded_exception(self):
        """Test RateLimitExceededException attributes."""
        exc = RateLimitExceededException("Rate limit exceeded")
        assert exc.status_code == 429
        assert exc.error_code == "RATE_LIMIT_EXCEEDED"

    def test_account_locked_exception(self):
        """Test AccountLockedException attributes."""
        exc = AccountLockedException("Account locked")
        assert exc.status_code == 403
        assert exc.error_code == "ACCOUNT_LOCKED"

    def test_account_inactive_exception(self):
        """Test AccountInactiveException attributes."""
        exc = AccountInactiveException("Account inactive")
        assert exc.status_code == 403
        assert exc.error_code == "ACCOUNT_INACTIVE"

    def test_invalid_credentials_exception(self):
        """Test InvalidCredentialsException attributes."""
        exc = InvalidCredentialsException("Invalid credentials")
        assert exc.status_code == 401
        assert exc.error_code == "INVALID_CREDENTIALS"

    def test_invalid_token_exception(self):
        """Test InvalidTokenException attributes."""
        exc = InvalidTokenException("Invalid token")
        assert exc.status_code == 401
        assert exc.error_code == "INVALID_TOKEN"

    def test_password_validation_exception(self):
        """Test PasswordValidationException attributes."""
        exc = PasswordValidationException("Password too weak")
        assert exc.status_code == 400
        assert exc.error_code == "PASSWORD_VALIDATION_FAILED"


class TestExceptionHandlers:
    """Test exception handlers in the application."""

    def test_user_management_exception_handler(self, client):
        """Test that custom exceptions return proper error format."""
        # Try to login with invalid credentials
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "nonexistent",
                "password": "WrongPass123!",
            },
        )

        # Should return 401 with proper error format
        assert response.status_code == 401

        data = response.json()
        assert "error_code" in data
        assert "message" in data
        assert "details" in data
        assert "correlation_id" in data
        assert "timestamp" in data

        # Verify error code is correct
        assert data["error_code"] == "INVALID_CREDENTIALS"

    def test_validation_error_handler(self, client):
        """Test that validation errors return proper format."""
        # Try to login with invalid data
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "ab",  # Too short (min 3 chars)
                "password": "short",  # Too short (min 8 chars)
            },
        )

        # Should return 422 with proper error format
        assert response.status_code == 422

        data = response.json()
        assert data["error_code"] == "VALIDATION_ERROR"
        assert "errors" in data["details"]
        assert "correlation_id" in data
        assert "timestamp" in data


class TestCorrelationID:
    """Test correlation ID middleware."""

    def test_correlation_id_generated(self, client):
        """Test that correlation ID is generated automatically."""
        response = client.get("/health")

        # Should have correlation ID header
        assert "X-Correlation-ID" in response.headers
        correlation_id = response.headers["X-Correlation-ID"]
        assert len(correlation_id) > 0

    def test_correlation_id_from_request(self, client):
        """Test that correlation ID is preserved from request."""
        test_correlation_id = "test-correlation-123"

        response = client.get("/health", headers={"X-Correlation-ID": test_correlation_id})

        # Should return the same correlation ID
        assert response.headers["X-Correlation-ID"] == test_correlation_id

    def test_correlation_id_in_error_response(self, client):
        """Test that correlation ID is included in error responses."""
        test_correlation_id = "error-test-456"

        response = client.post(
            "/api/v1/auth/login",
            headers={"X-Correlation-ID": test_correlation_id},
            json={
                "username": "nonexistent",
                "password": "WrongPass123!",
            },
        )

        # Should return correlation ID in both header and body
        assert response.headers["X-Correlation-ID"] == test_correlation_id

        data = response.json()
        assert data["correlation_id"] == test_correlation_id


class TestErrorResponseFormat:
    """Test error response format consistency."""

    def test_error_response_format(self, client):
        """Test that all errors follow the standard format."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "testuser",
                "password": "TestPass123!",
            },
        )

        # Should return error in standard format
        assert response.status_code in [401, 404, 422, 500]

        data = response.json()

        # Check all required fields are present
        required_fields = ["error_code", "message", "details", "correlation_id", "timestamp"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Check types
        assert isinstance(data["error_code"], str)
        assert isinstance(data["message"], str)
        assert isinstance(data["details"], dict)
        assert isinstance(data["correlation_id"], str)
        assert isinstance(data["timestamp"], str)

        # Verify timestamp is valid ISO format
        datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))

    def test_validation_error_format(self, client):
        """Test validation error format."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "x",  # Too short
                "password": "y",  # Too short
            },
        )

        assert response.status_code == 422

        data = response.json()
        assert data["error_code"] == "VALIDATION_ERROR"
        assert "errors" in data["details"]
        assert isinstance(data["details"]["errors"], list)


class TestExceptionDetails:
    """Test exception details propagation."""

    def test_exception_with_details(self):
        """Test that exception details are properly stored."""
        details = {
            "field": "username",
            "constraint": "min_length",
            "value": 3,
        }

        exc = ValidationException("Validation failed", details=details)

        assert exc.details == details
        assert exc.details["field"] == "username"

    def test_exception_without_details(self):
        """Test that exception works without details."""
        exc = UserNotFoundException("User not found")

        assert exc.details == {}
