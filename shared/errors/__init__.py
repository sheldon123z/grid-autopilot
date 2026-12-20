"""
Error Handling Module.

Provides standardized error handling for all services.
"""

from .error_handler import (AuthenticationError, AuthorizationError,
                            CircuitBreaker, CircuitState, ErrorCategory,
                            GridAutopilotError, NotFoundError, RateLimitError,
                            ServiceUnavailableError, TimeoutError,
                            ValidationError, build_error_response,
                            retry_with_backoff, setup_fastapi_error_handlers)

__all__ = [
    # Base error
    "GridAutopilotError",
    # Specific errors
    "ValidationError",
    "AuthenticationError",
    "AuthorizationError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "TimeoutError",
    # Enums
    "ErrorCategory",
    "CircuitState",
    # Utilities
    "retry_with_backoff",
    "CircuitBreaker",
    "build_error_response",
    "setup_fastapi_error_handlers",
]
