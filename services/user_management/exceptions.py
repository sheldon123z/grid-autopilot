"""
Custom exceptions for user management system.

This module provides a unified exception hierarchy for consistent error handling
across the user-management service.
"""

from typing import Any


class UserManagementException(Exception):
    """Base exception for user management system."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        """
        Initialize exception.

        Args:
            message: Human-readable error message
            details: Additional error details
        """
        self.message = message
        self.details = details or {}
        super().__init__(message)


class UserNotFoundException(UserManagementException):
    """User not found exception."""

    status_code = 404
    error_code = "USER_NOT_FOUND"


class OrganizationNotFoundException(UserManagementException):
    """Organization not found exception."""

    status_code = 404
    error_code = "ORGANIZATION_NOT_FOUND"


class RoleNotFoundException(UserManagementException):
    """Role not found exception."""

    status_code = 404
    error_code = "ROLE_NOT_FOUND"


class PermissionNotFoundException(UserManagementException):
    """Permission not found exception."""

    status_code = 404
    error_code = "PERMISSION_NOT_FOUND"


class PermissionDeniedException(UserManagementException):
    """Permission denied exception."""

    status_code = 403
    error_code = "PERMISSION_DENIED"


class ValidationException(UserManagementException):
    """Validation error exception."""

    status_code = 422
    error_code = "VALIDATION_ERROR"


class AuthenticationException(UserManagementException):
    """Authentication failed exception."""

    status_code = 401
    error_code = "AUTHENTICATION_FAILED"


class DuplicateResourceException(UserManagementException):
    """Duplicate resource exception."""

    status_code = 409
    error_code = "DUPLICATE_RESOURCE"


class RateLimitExceededException(UserManagementException):
    """Rate limit exceeded exception."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"


class AccountLockedException(UserManagementException):
    """Account locked exception."""

    status_code = 403
    error_code = "ACCOUNT_LOCKED"


class AccountInactiveException(UserManagementException):
    """Account inactive exception."""

    status_code = 403
    error_code = "ACCOUNT_INACTIVE"


class InvalidCredentialsException(UserManagementException):
    """Invalid credentials exception."""

    status_code = 401
    error_code = "INVALID_CREDENTIALS"


class InvalidTokenException(UserManagementException):
    """Invalid token exception."""

    status_code = 401
    error_code = "INVALID_TOKEN"


class PasswordValidationException(UserManagementException):
    """Password validation failed exception."""

    status_code = 400
    error_code = "PASSWORD_VALIDATION_FAILED"


class UserAlreadyExistsException(UserManagementException):
    """User already exists exception."""

    status_code = 409
    error_code = "USER_ALREADY_EXISTS"
