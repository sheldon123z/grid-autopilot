"""
Global Error Handling Module.

Provides standardized error handling, retry mechanisms, and error responses
for all services in the Grid AutoPilot system.

Features:
- Consistent error response format
- Automatic retry with exponential backoff
- Circuit breaker pattern
- Error classification and logging
- FastAPI exception handlers

Usage:
    from shared.errors import (
        GridAutopilotError,
        ServiceUnavailableError,
        retry_with_backoff,
        setup_fastapi_error_handlers,
    )

    # In service code:
    @retry_with_backoff(max_retries=3)
    def call_external_service():
        # ... code that might fail ...
        pass

    # In FastAPI app:
    app = FastAPI()
    setup_fastapi_error_handlers(app)
"""

import functools
import logging
import time
from typing import Any, Callable, Dict, Optional, Type
from enum import Enum

logger = logging.getLogger(__name__)


# =============================================================================
# Error Categories
# =============================================================================

class ErrorCategory(str, Enum):
    """Categories for error classification."""
    CLIENT_ERROR = "client_error"  # 4xx - client's fault
    SERVER_ERROR = "server_error"  # 5xx - server's fault
    VALIDATION_ERROR = "validation_error"
    AUTHENTICATION_ERROR = "authentication_error"
    AUTHORIZATION_ERROR = "authorization_error"
    NOT_FOUND_ERROR = "not_found_error"
    RATE_LIMIT_ERROR = "rate_limit_error"
    TIMEOUT_ERROR = "timeout_error"
    DEPENDENCY_ERROR = "dependency_error"


# =============================================================================
# Base Error Classes
# =============================================================================

class GridAutopilotError(Exception):
    """
    Base exception for all Grid AutoPilot errors.

    All custom exceptions should inherit from this.
    """

    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.SERVER_ERROR,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.status_code = status_code
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for JSON response."""
        return {
            "error": {
                "type": self.__class__.__name__,
                "category": self.category.value,
                "message": self.message,
                "status_code": self.status_code,
                "details": self.details,
            }
        }


# =============================================================================
# Specific Error Classes
# =============================================================================

class ValidationError(GridAutopilotError):
    """Validation failed (400)."""

    def __init__(self, message: str, details: Optional[Dict] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.VALIDATION_ERROR,
            status_code=400,
            details=details,
        )


class AuthenticationError(GridAutopilotError):
    """Authentication required or failed (401)."""

    def __init__(self, message: str = "Authentication required", details: Optional[Dict] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.AUTHENTICATION_ERROR,
            status_code=401,
            details=details,
        )


class AuthorizationError(GridAutopilotError):
    """Authorization failed - insufficient permissions (403)."""

    def __init__(self, message: str = "Insufficient permissions", details: Optional[Dict] = None):
        super().__init__(
            message=message,
            category=ErrorCategory.AUTHORIZATION_ERROR,
            status_code=403,
            details=details,
        )


class NotFoundError(GridAutopilotError):
    """Resource not found (404)."""

    def __init__(self, resource: str, resource_id: Optional[str] = None):
        message = f"{resource} not found"
        if resource_id:
            message += f": {resource_id}"

        super().__init__(
            message=message,
            category=ErrorCategory.NOT_FOUND_ERROR,
            status_code=404,
            details={"resource": resource, "resource_id": resource_id},
        )


class RateLimitError(GridAutopilotError):
    """Rate limit exceeded (429)."""

    def __init__(self, message: str = "Rate limit exceeded", retry_after: Optional[int] = None):
        details = {}
        if retry_after:
            details["retry_after"] = retry_after

        super().__init__(
            message=message,
            category=ErrorCategory.RATE_LIMIT_ERROR,
            status_code=429,
            details=details,
        )


class ServiceUnavailableError(GridAutopilotError):
    """Service temporarily unavailable (503)."""

    def __init__(self, service: str, message: Optional[str] = None):
        msg = message or f"Service {service} is temporarily unavailable"
        super().__init__(
            message=msg,
            category=ErrorCategory.DEPENDENCY_ERROR,
            status_code=503,
            details={"service": service},
        )


class TimeoutError(GridAutopilotError):
    """Operation timed out (504)."""

    def __init__(self, operation: str, timeout: float):
        super().__init__(
            message=f"Operation '{operation}' timed out after {timeout}s",
            category=ErrorCategory.TIMEOUT_ERROR,
            status_code=504,
            details={"operation": operation, "timeout": timeout},
        )


# =============================================================================
# Retry Mechanism
# =============================================================================

def retry_with_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,),
    on_retry: Optional[Callable] = None,
):
    """
    Decorator for automatic retry with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay in seconds
        backoff_factor: Multiplier for each retry delay
        exceptions: Tuple of exceptions to catch and retry
        on_retry: Optional callback function(attempt, exception, delay)

    Example:
        @retry_with_backoff(max_retries=3)
        def fetch_data():
            return requests.get("http://example.com/api")
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries:
                        # Last attempt failed, re-raise
                        logger.error(
                            f"Function {func.__name__} failed after {max_retries} retries: {e}"
                        )
                        raise

                    # Log retry
                    logger.warning(
                        f"Function {func.__name__} failed (attempt {attempt + 1}/{max_retries}), "
                        f"retrying in {delay:.2f}s: {e}"
                    )

                    # Call on_retry callback if provided
                    if on_retry:
                        on_retry(attempt, e, delay)

                    # Wait before retry
                    time.sleep(delay)

                    # Exponential backoff
                    delay *= backoff_factor

        return wrapper

    return decorator


# =============================================================================
# Circuit Breaker
# =============================================================================

class CircuitState(str, Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.

    Prevents cascading failures by stopping calls to failing services.

    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, reject all requests immediately
    - HALF_OPEN: Testing recovery, allow limited requests

    Usage:
        breaker = CircuitBreaker(failure_threshold=5, timeout=60)

        @breaker.call
        def risky_operation():
            return external_api.fetch()
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception,
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            timeout: Seconds to wait before trying half-open
            expected_exception: Exception type to count as failure
        """
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception

        self.failure_count = 0
        self.last_failure_time = 0.0
        self.state = CircuitState.CLOSED

    def call(self, func: Callable) -> Callable:
        """Decorator to wrap function with circuit breaker."""

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Check circuit state
            if self.state == CircuitState.OPEN:
                # Check if timeout has passed
                if time.time() - self.last_failure_time >= self.timeout:
                    logger.info(f"Circuit breaker entering HALF_OPEN state")
                    self.state = CircuitState.HALF_OPEN
                else:
                    # Circuit still open, reject immediately
                    raise ServiceUnavailableError(
                        service=func.__name__,
                        message=f"Circuit breaker is OPEN (failed {self.failure_count} times)",
                    )

            try:
                result = func(*args, **kwargs)

                # Success - reset if in half-open
                if self.state == CircuitState.HALF_OPEN:
                    logger.info(f"Circuit breaker closing after successful call")
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0

                return result

            except self.expected_exception as e:
                # Failure - increment counter
                self.failure_count += 1
                self.last_failure_time = time.time()

                if self.failure_count >= self.failure_threshold:
                    logger.error(
                        f"Circuit breaker opening after {self.failure_count} failures"
                    )
                    self.state = CircuitState.OPEN

                raise

        return wrapper

    def reset(self):
        """Manually reset circuit breaker."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        logger.info("Circuit breaker manually reset")


# =============================================================================
# FastAPI Integration
# =============================================================================

def setup_fastapi_error_handlers(app):
    """
    Set up FastAPI exception handlers for Grid AutoPilot errors.

    Args:
        app: FastAPI application instance
    """
    from fastapi import Request, status
    from fastapi.responses import JSONResponse

    @app.exception_handler(GridAutopilotError)
    async def grid_error_handler(request: Request, exc: GridAutopilotError):
        """Handle Grid AutoPilot custom errors."""
        logger.error(
            f"GridAutopilotError: {exc.category.value} - {exc.message}",
            extra={"details": exc.details},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        """Handle unexpected errors."""
        logger.exception(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "type": "InternalServerError",
                    "category": ErrorCategory.SERVER_ERROR.value,
                    "message": "An unexpected error occurred",
                    "details": {"exception": str(exc)},
                }
            },
        )

    logger.info("FastAPI error handlers configured")


# =============================================================================
# Error Response Builder
# =============================================================================

def build_error_response(
    message: str,
    category: ErrorCategory = ErrorCategory.SERVER_ERROR,
    status_code: int = 500,
    details: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Build a standardized error response.

    Args:
        message: Error message
        category: Error category
        status_code: HTTP status code
        details: Additional details

    Returns:
        Error response dictionary
    """
    return {
        "error": {
            "type": "Error",
            "category": category.value,
            "message": message,
            "status_code": status_code,
            "details": details or {},
        }
    }
