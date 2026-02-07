"""
Unified logging configuration for Grid AutoPilot.

Provides JSON structured logging with request ID tracking, service name injection,
and configurable log levels for consistent logging across all services.
"""

import contextvars
import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, Optional, TypeVar, Union

# Context variable for request ID tracking
request_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "request_id", default=None
)

# Context variable for cross-service correlation ID
correlation_id_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "correlation_id", default=None
)

# Context variable for additional context data
log_context_var: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar(
    "log_context", default={}
)

T = TypeVar("T")


class LogLevel(Enum):
    """Log level enumeration."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

    @classmethod
    def from_string(cls, level: str) -> "LogLevel":
        """Convert string to LogLevel."""
        return cls[level.upper()]

    def to_logging_level(self) -> int:
        """Convert to Python logging level."""
        return getattr(logging, self.value)


class JsonFormatter(logging.Formatter):
    """
    JSON log formatter for structured logging.

    Produces JSON-formatted log records suitable for log aggregation systems
    like ELK, Splunk, or CloudWatch.
    """

    def __init__(
        self,
        service_name: str,
        environment: str = "development",
        include_timestamp: bool = True,
        include_hostname: bool = True,
    ):
        super().__init__()
        self.service_name = service_name
        self.environment = environment
        self.include_timestamp = include_timestamp
        self.include_hostname = include_hostname
        self._hostname: Optional[str] = None

    @property
    def hostname(self) -> str:
        """Get hostname lazily."""
        if self._hostname is None:
            import socket

            try:
                self._hostname = socket.gethostname()
            except Exception:
                self._hostname = "unknown"
        return self._hostname

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data: Dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
            "environment": self.environment,
        }

        # Add timestamp
        if self.include_timestamp:
            log_data["timestamp"] = datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat()

        # Add hostname
        if self.include_hostname:
            log_data["hostname"] = self.hostname

        # Add request ID if available
        request_id = request_id_var.get()
        if request_id:
            log_data["request_id"] = request_id

        # Add correlation ID for cross-service tracing
        correlation_id = correlation_id_var.get()
        if correlation_id:
            log_data["correlation_id"] = correlation_id

        # Add OpenTelemetry trace context if available
        try:
            from opentelemetry import trace as otel_trace

            span = otel_trace.get_current_span()
            span_context = span.get_span_context()
            if span_context and span_context.is_valid:
                log_data["trace_id"] = format(span_context.trace_id, "032x")
                log_data["span_id"] = format(span_context.span_id, "016x")
        except (ImportError, Exception):
            pass

        # Add context data
        context = log_context_var.get()
        if context:
            log_data["context"] = context

        # Add source location
        log_data["source"] = {
            "file": record.pathname,
            "line": record.lineno,
            "function": record.funcName,
            "module": record.module,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": self.formatException(record.exc_info),
            }

        # Add extra fields from record
        extra_fields = {
            k: v
            for k, v in record.__dict__.items()
            if k
            not in {
                "name",
                "msg",
                "args",
                "created",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "stack_info",
                "exc_info",
                "exc_text",
                "thread",
                "threadName",
                "message",
                "taskName",
            }
        }
        if extra_fields:
            log_data["extra"] = extra_fields

        return json.dumps(log_data, default=str, ensure_ascii=False)


class ConsoleFormatter(logging.Formatter):
    """
    Human-readable console log formatter.

    Produces colored, easy-to-read log output for development environments.
    """

    COLORS = {
        "DEBUG": "\033[36m",  # Cyan
        "INFO": "\033[32m",  # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",  # Red
        "CRITICAL": "\033[35m",  # Magenta
    }
    RESET = "\033[0m"

    def __init__(self, service_name: str, use_colors: bool = True):
        super().__init__()
        self.service_name = service_name
        self.use_colors = use_colors

    def format(self, record: logging.LogRecord) -> str:
        """Format log record for console output."""
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        # Get request ID if available
        request_id = request_id_var.get()
        request_id_str = f"[{request_id[:8]}]" if request_id else ""

        # Format level with color
        level = record.levelname
        if self.use_colors and level in self.COLORS:
            level = f"{self.COLORS[level]}{level}{self.RESET}"

        # Build message
        parts = [
            timestamp,
            f"[{self.service_name}]",
            request_id_str,
            level,
            record.name,
            "-",
            record.getMessage(),
        ]

        message = " ".join(p for p in parts if p)

        # Add exception info if present
        if record.exc_info:
            message += "\n" + self.formatException(record.exc_info)

        return message


class LoggerConfig:
    """Configuration for the logging system."""

    def __init__(
        self,
        service_name: str,
        level: Union[str, LogLevel] = LogLevel.INFO,
        format_type: str = "json",  # "json" or "console"
        environment: str = "development",
        include_timestamp: bool = True,
        include_hostname: bool = True,
        use_colors: bool = True,
        log_to_file: Optional[str] = None,
        propagate: bool = False,
    ):
        self.service_name = service_name
        self.level = LogLevel.from_string(level) if isinstance(level, str) else level
        self.format_type = format_type
        self.environment = environment
        self.include_timestamp = include_timestamp
        self.include_hostname = include_hostname
        self.use_colors = use_colors
        self.log_to_file = log_to_file
        self.propagate = propagate


def configure_logging(config: LoggerConfig) -> logging.Logger:
    """
    Configure the root logger with the specified settings.

    Args:
        config: LoggerConfig instance with logging settings

    Returns:
        Configured root logger
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(config.level.to_logging_level())

    # Remove existing handlers
    root_logger.handlers.clear()

    # Create formatter based on format type
    if config.format_type == "json":
        formatter = JsonFormatter(
            service_name=config.service_name,
            environment=config.environment,
            include_timestamp=config.include_timestamp,
            include_hostname=config.include_hostname,
        )
    else:
        formatter = ConsoleFormatter(
            service_name=config.service_name,
            use_colors=config.use_colors,
        )

    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(config.level.to_logging_level())
    root_logger.addHandler(console_handler)

    # Add file handler if specified
    if config.log_to_file:
        file_handler = logging.FileHandler(config.log_to_file)
        # Always use JSON format for file logging
        file_formatter = JsonFormatter(
            service_name=config.service_name,
            environment=config.environment,
            include_timestamp=config.include_timestamp,
            include_hostname=config.include_hostname,
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(config.level.to_logging_level())
        root_logger.addHandler(file_handler)

    root_logger.propagate = config.propagate

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance by name.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def generate_request_id() -> str:
    """Generate a unique request ID."""
    return str(uuid.uuid4())


def set_request_id(request_id: Optional[str] = None) -> str:
    """
    Set the request ID for the current context.

    Args:
        request_id: Optional request ID. If not provided, a new one is generated.

    Returns:
        The request ID that was set
    """
    if request_id is None:
        request_id = generate_request_id()
    request_id_var.set(request_id)
    return request_id


def get_request_id() -> Optional[str]:
    """Get the current request ID."""
    return request_id_var.get()


def clear_request_id() -> None:
    """Clear the current request ID."""
    request_id_var.set(None)


def set_correlation_id(correlation_id: Optional[str] = None) -> str:
    """Set the correlation ID for cross-service tracing.

    Args:
        correlation_id: Optional correlation ID. If not provided, a new one is generated.

    Returns:
        The correlation ID that was set
    """
    if correlation_id is None:
        correlation_id = generate_request_id()
    correlation_id_var.set(correlation_id)
    return correlation_id


def get_correlation_id() -> Optional[str]:
    """Get the current correlation ID."""
    return correlation_id_var.get()


def clear_correlation_id() -> None:
    """Clear the current correlation ID."""
    correlation_id_var.set(None)


def set_log_context(context: Dict[str, Any]) -> None:
    """
    Set additional context data for logging.

    Args:
        context: Dictionary of context data to include in logs
    """
    log_context_var.set(context)


def update_log_context(**kwargs: Any) -> None:
    """
    Update the current log context with additional fields.

    Args:
        **kwargs: Key-value pairs to add to the context
    """
    current = log_context_var.get()
    log_context_var.set({**current, **kwargs})


def clear_log_context() -> None:
    """Clear the current log context."""
    log_context_var.set({})


class RequestContext:
    """
    Context manager for request-scoped logging.

    Usage:
        with RequestContext(request_id="abc123", user_id="user1"):
            logger.info("Processing request")

        # With correlation ID for cross-service tracing
        with RequestContext(request_id="abc", correlation_id="corr-123"):
            logger.info("Cross-service call")
    """

    def __init__(
        self,
        request_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        **context: Any,
    ):
        self.request_id = request_id
        self.correlation_id = correlation_id
        self.context = context
        self._previous_request_id: Optional[str] = None
        self._previous_correlation_id: Optional[str] = None
        self._previous_context: Dict[str, Any] = {}

    def __enter__(self) -> "RequestContext":
        """Enter context, setting request ID, correlation ID, and context."""
        self._previous_request_id = request_id_var.get()
        self._previous_correlation_id = correlation_id_var.get()
        self._previous_context = log_context_var.get()

        set_request_id(self.request_id)
        if self.correlation_id is not None:
            set_correlation_id(self.correlation_id)
        set_log_context(self.context)

        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit context, restoring previous state."""
        request_id_var.set(self._previous_request_id)
        correlation_id_var.set(self._previous_correlation_id)
        log_context_var.set(self._previous_context)


def log_execution(
    logger: Optional[logging.Logger] = None,
    level: int = logging.INFO,
    log_args: bool = False,
    log_result: bool = False,
):
    """
    Decorator to log function execution.

    Args:
        logger: Logger to use. If None, uses the function's module logger.
        level: Log level for the messages.
        log_args: Whether to log function arguments.
        log_result: Whether to log the return value.
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal logger
        if logger is None:
            logger = logging.getLogger(func.__module__)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            func_name = func.__qualname__

            # Log start
            start_msg = f"Starting {func_name}"
            if log_args:
                start_msg += f" with args={args}, kwargs={kwargs}"
            logger.log(level, start_msg)

            try:
                result = func(*args, **kwargs)

                # Log success
                end_msg = f"Completed {func_name}"
                if log_result:
                    end_msg += f" with result={result}"
                logger.log(level, end_msg)

                return result

            except Exception as e:
                logger.exception(f"Error in {func_name}: {e}")
                raise

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            func_name = func.__qualname__

            # Log start
            start_msg = f"Starting {func_name}"
            if log_args:
                start_msg += f" with args={args}, kwargs={kwargs}"
            logger.log(level, start_msg)

            try:
                result = await func(*args, **kwargs)

                # Log success
                end_msg = f"Completed {func_name}"
                if log_result:
                    end_msg += f" with result={result}"
                logger.log(level, end_msg)

                return result

            except Exception as e:
                logger.exception(f"Error in {func_name}: {e}")
                raise

        import asyncio

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def log_decision(func: Callable[..., T]) -> Callable[..., T]:
    """
    Decorator for logging AI/intelligent agent decisions.

    Specifically designed for tracking decision-making processes
    in the Grid AutoPilot system.
    """
    logger = get_logger(func.__module__)

    @wraps(func)
    async def async_wrapper(*args, **kwargs) -> T:
        func_name = func.__qualname__
        request_id = get_request_id()

        logger.info(
            f"Decision started: {func_name}",
            extra={
                "decision_function": func_name,
                "decision_state": "started",
                "request_id": request_id,
            },
        )

        try:
            result = await func(*args, **kwargs)

            logger.info(
                f"Decision completed: {func_name}",
                extra={
                    "decision_function": func_name,
                    "decision_state": "completed",
                    "request_id": request_id,
                },
            )

            return result

        except Exception as e:
            logger.error(
                f"Decision failed: {func_name} - {e}",
                extra={
                    "decision_function": func_name,
                    "decision_state": "failed",
                    "error": str(e),
                    "request_id": request_id,
                },
                exc_info=True,
            )
            raise

    @wraps(func)
    def sync_wrapper(*args, **kwargs) -> T:
        func_name = func.__qualname__
        request_id = get_request_id()

        logger.info(
            f"Decision started: {func_name}",
            extra={
                "decision_function": func_name,
                "decision_state": "started",
                "request_id": request_id,
            },
        )

        try:
            result = func(*args, **kwargs)

            logger.info(
                f"Decision completed: {func_name}",
                extra={
                    "decision_function": func_name,
                    "decision_state": "completed",
                    "request_id": request_id,
                },
            )

            return result

        except Exception as e:
            logger.error(
                f"Decision failed: {func_name} - {e}",
                extra={
                    "decision_function": func_name,
                    "decision_state": "failed",
                    "error": str(e),
                    "request_id": request_id,
                },
                exc_info=True,
            )
            raise

    import asyncio

    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


# FastAPI middleware helper
def create_request_id_middleware():
    """
    Create a FastAPI middleware for automatic request ID handling.

    Usage:
        from fastapi import FastAPI
        app = FastAPI()
        app.middleware("http")(create_request_id_middleware())
    """

    async def middleware(request, call_next):
        # Get or generate request ID
        request_id = request.headers.get("X-Request-ID") or generate_request_id()

        # Get or generate correlation ID (propagated across services)
        correlation_id = request.headers.get("X-Correlation-ID") or generate_request_id()

        # Set context
        set_request_id(request_id)
        set_correlation_id(correlation_id)

        try:
            response = await call_next(request)
            # Add IDs to response headers for propagation
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Correlation-ID"] = correlation_id
            return response
        finally:
            clear_request_id()
            clear_correlation_id()
            clear_log_context()

    return middleware
