"""
Fallback Handler Service

Provides fallback strategies when tools or services are unavailable.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypeVar

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

T = TypeVar("T")


class FallbackStrategy(str, Enum):
    """Available fallback strategies."""

    RETRY = "retry"           # Retry the operation
    SKIP = "skip"             # Skip and continue
    SUBSTITUTE = "substitute"  # Use alternative tool
    FAIL = "fail"             # Fail immediately
    CACHE = "cache"           # Return cached result
    DEFAULT = "default"       # Return default value


class ToolHealth(str, Enum):
    """Health status of a tool."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ToolHealthStatus(BaseModel):
    """Health status information for a tool."""

    tool_name: str
    status: ToolHealth = ToolHealth.UNKNOWN
    last_check: Optional[datetime] = None
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    failure_count: int = 0
    success_count: int = 0
    avg_response_time_ms: Optional[float] = None
    error_message: Optional[str] = None


class FallbackConfig(BaseModel):
    """Configuration for fallback behavior."""

    strategy: FallbackStrategy = FallbackStrategy.RETRY
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    retry_backoff_factor: float = 2.0
    timeout_seconds: float = 30.0
    substitute_tool: Optional[str] = None
    default_value: Optional[Any] = None
    cache_ttl_seconds: int = 300


class FallbackResult(BaseModel):
    """Result from a fallback operation."""

    success: bool
    result: Optional[Any] = None
    strategy_used: FallbackStrategy
    attempts: int = 1
    error: Optional[str] = None
    original_tool: str
    substitute_tool_used: Optional[str] = None


class ToolHealthChecker:
    """
    Service for monitoring tool health.

    Tracks success/failure rates and provides health status.
    """

    def __init__(
        self,
        unhealthy_threshold: int = 3,
        degraded_threshold: int = 1,
        health_window_minutes: int = 5,
    ):
        """
        Initialize ToolHealthChecker.

        Args:
            unhealthy_threshold: Consecutive failures to mark unhealthy
            degraded_threshold: Consecutive failures to mark degraded
            health_window_minutes: Time window for health calculation
        """
        self.unhealthy_threshold = unhealthy_threshold
        self.degraded_threshold = degraded_threshold
        self.health_window = timedelta(minutes=health_window_minutes)

        self._tool_status: Dict[str, ToolHealthStatus] = {}
        self._health_callbacks: List[Callable[[str, ToolHealth], None]] = []

    def register_callback(
        self,
        callback: Callable[[str, ToolHealth], None],
    ) -> None:
        """Register a callback for health status changes."""
        self._health_callbacks.append(callback)

    def record_success(
        self,
        tool_name: str,
        response_time_ms: Optional[float] = None,
    ) -> None:
        """
        Record a successful tool invocation.

        Args:
            tool_name: Name of the tool
            response_time_ms: Response time in milliseconds
        """
        if tool_name not in self._tool_status:
            self._tool_status[tool_name] = ToolHealthStatus(tool_name=tool_name)

        status = self._tool_status[tool_name]
        old_health = status.status

        status.last_check = datetime.utcnow()
        status.last_success = datetime.utcnow()
        status.success_count += 1
        status.failure_count = 0
        status.error_message = None
        status.status = ToolHealth.HEALTHY

        if response_time_ms:
            if status.avg_response_time_ms is None:
                status.avg_response_time_ms = response_time_ms
            else:
                # Exponential moving average
                status.avg_response_time_ms = (
                    0.8 * status.avg_response_time_ms + 0.2 * response_time_ms
                )

        if old_health != status.status:
            self._notify_health_change(tool_name, status.status)

    def record_failure(
        self,
        tool_name: str,
        error_message: Optional[str] = None,
    ) -> None:
        """
        Record a failed tool invocation.

        Args:
            tool_name: Name of the tool
            error_message: Error message from the failure
        """
        if tool_name not in self._tool_status:
            self._tool_status[tool_name] = ToolHealthStatus(tool_name=tool_name)

        status = self._tool_status[tool_name]
        old_health = status.status

        status.last_check = datetime.utcnow()
        status.last_failure = datetime.utcnow()
        status.failure_count += 1
        status.error_message = error_message

        if status.failure_count >= self.unhealthy_threshold:
            status.status = ToolHealth.UNHEALTHY
        elif status.failure_count >= self.degraded_threshold:
            status.status = ToolHealth.DEGRADED

        if old_health != status.status:
            self._notify_health_change(tool_name, status.status)
            logger.warning(
                f"Tool {tool_name} health changed: {old_health.value} -> {status.status.value}"
            )

    def get_health(self, tool_name: str) -> ToolHealthStatus:
        """Get health status for a tool."""
        if tool_name not in self._tool_status:
            return ToolHealthStatus(tool_name=tool_name, status=ToolHealth.UNKNOWN)
        return self._tool_status[tool_name]

    def get_all_health(self) -> Dict[str, ToolHealthStatus]:
        """Get health status for all tools."""
        return dict(self._tool_status)

    def is_healthy(self, tool_name: str) -> bool:
        """Check if a tool is healthy."""
        status = self.get_health(tool_name)
        return status.status in (ToolHealth.HEALTHY, ToolHealth.UNKNOWN)

    def _notify_health_change(self, tool_name: str, new_health: ToolHealth) -> None:
        """Notify callbacks of health status change."""
        for callback in self._health_callbacks:
            try:
                callback(tool_name, new_health)
            except Exception as e:
                logger.error(f"Error in health callback: {e}")


class FallbackHandler:
    """
    Service for handling tool failures with fallback strategies.

    Provides retry logic, substitution, and graceful degradation.
    """

    def __init__(
        self,
        health_checker: Optional[ToolHealthChecker] = None,
        default_config: Optional[FallbackConfig] = None,
    ):
        """
        Initialize FallbackHandler.

        Args:
            health_checker: Tool health checker instance
            default_config: Default fallback configuration
        """
        self.health_checker = health_checker or ToolHealthChecker()
        self.default_config = default_config or FallbackConfig()

        # Tool-specific configurations
        self._tool_configs: Dict[str, FallbackConfig] = {}

        # Tool substitution mappings
        self._substitutions: Dict[str, str] = {}

        # Result cache
        self._cache: Dict[str, tuple[Any, datetime]] = {}

        # User notification queue
        self._notifications: List[Dict[str, Any]] = []

    def configure_tool(
        self,
        tool_name: str,
        config: FallbackConfig,
    ) -> None:
        """Configure fallback behavior for a specific tool."""
        self._tool_configs[tool_name] = config

    def register_substitution(
        self,
        primary_tool: str,
        substitute_tool: str,
    ) -> None:
        """Register a substitute tool for when primary is unavailable."""
        self._substitutions[primary_tool] = substitute_tool

    def get_config(self, tool_name: str) -> FallbackConfig:
        """Get fallback configuration for a tool."""
        return self._tool_configs.get(tool_name, self.default_config)

    async def execute_with_fallback(
        self,
        tool_name: str,
        tool_func: Callable[..., T],
        *args,
        **kwargs,
    ) -> FallbackResult:
        """
        Execute a tool function with fallback handling.

        Args:
            tool_name: Name of the tool
            tool_func: Tool function to execute
            *args: Positional arguments for the tool
            **kwargs: Keyword arguments for the tool

        Returns:
            FallbackResult with success status and result
        """
        config = self.get_config(tool_name)
        attempts = 0
        last_error = None

        # Check health before attempting
        if not self.health_checker.is_healthy(tool_name):
            logger.warning(f"Tool {tool_name} is unhealthy, checking fallback strategy")

            if config.strategy == FallbackStrategy.SUBSTITUTE:
                substitute = self._substitutions.get(
                    tool_name, config.substitute_tool
                )
                if substitute:
                    return await self._try_substitute(
                        tool_name, substitute, tool_func, args, kwargs, config
                    )

            if config.strategy == FallbackStrategy.CACHE:
                cached = self._get_cached(tool_name, args, kwargs)
                if cached is not None:
                    return FallbackResult(
                        success=True,
                        result=cached,
                        strategy_used=FallbackStrategy.CACHE,
                        original_tool=tool_name,
                    )

            if config.strategy == FallbackStrategy.DEFAULT:
                return FallbackResult(
                    success=True,
                    result=config.default_value,
                    strategy_used=FallbackStrategy.DEFAULT,
                    original_tool=tool_name,
                )

            if config.strategy == FallbackStrategy.SKIP:
                return FallbackResult(
                    success=True,
                    result=None,
                    strategy_used=FallbackStrategy.SKIP,
                    original_tool=tool_name,
                )

        # Attempt execution with retries
        while attempts < config.max_retries:
            attempts += 1

            try:
                start_time = datetime.utcnow()

                # Execute with timeout
                result = await asyncio.wait_for(
                    self._execute_tool(tool_func, args, kwargs),
                    timeout=config.timeout_seconds,
                )

                # Record success
                duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
                self.health_checker.record_success(tool_name, duration_ms)

                # Cache result
                self._cache_result(tool_name, args, kwargs, result, config.cache_ttl_seconds)

                return FallbackResult(
                    success=True,
                    result=result,
                    strategy_used=FallbackStrategy.RETRY if attempts > 1 else FallbackStrategy.RETRY,
                    attempts=attempts,
                    original_tool=tool_name,
                )

            except asyncio.TimeoutError:
                last_error = f"Timeout after {config.timeout_seconds}s"
                self.health_checker.record_failure(tool_name, last_error)
                logger.warning(f"Tool {tool_name} timeout (attempt {attempts})")

            except Exception as e:
                last_error = str(e)
                self.health_checker.record_failure(tool_name, last_error)
                logger.warning(f"Tool {tool_name} failed (attempt {attempts}): {e}")

            # Wait before retry
            if attempts < config.max_retries:
                delay = config.retry_delay_seconds * (
                    config.retry_backoff_factor ** (attempts - 1)
                )
                await asyncio.sleep(delay)

        # All retries failed, try fallback strategies
        if config.strategy == FallbackStrategy.SUBSTITUTE:
            substitute = self._substitutions.get(tool_name, config.substitute_tool)
            if substitute:
                return await self._try_substitute(
                    tool_name, substitute, tool_func, args, kwargs, config
                )

        if config.strategy == FallbackStrategy.CACHE:
            cached = self._get_cached(tool_name, args, kwargs)
            if cached is not None:
                self._add_notification(
                    tool_name,
                    "Using cached result due to tool unavailability",
                    "warning",
                )
                return FallbackResult(
                    success=True,
                    result=cached,
                    strategy_used=FallbackStrategy.CACHE,
                    attempts=attempts,
                    original_tool=tool_name,
                )

        if config.strategy == FallbackStrategy.DEFAULT:
            self._add_notification(
                tool_name,
                "Using default value due to tool unavailability",
                "warning",
            )
            return FallbackResult(
                success=True,
                result=config.default_value,
                strategy_used=FallbackStrategy.DEFAULT,
                attempts=attempts,
                original_tool=tool_name,
            )

        if config.strategy == FallbackStrategy.SKIP:
            self._add_notification(
                tool_name,
                f"Skipping tool due to unavailability: {last_error}",
                "info",
            )
            return FallbackResult(
                success=True,
                result=None,
                strategy_used=FallbackStrategy.SKIP,
                attempts=attempts,
                original_tool=tool_name,
            )

        # Fail strategy or no fallback available
        self._add_notification(
            tool_name,
            f"Tool failed after {attempts} attempts: {last_error}",
            "error",
        )
        return FallbackResult(
            success=False,
            result=None,
            strategy_used=FallbackStrategy.FAIL,
            attempts=attempts,
            error=last_error,
            original_tool=tool_name,
        )

    async def _execute_tool(
        self,
        tool_func: Callable,
        args: tuple,
        kwargs: dict,
    ) -> Any:
        """Execute tool function (handles both sync and async)."""
        if asyncio.iscoroutinefunction(tool_func):
            return await tool_func(*args, **kwargs)
        return tool_func(*args, **kwargs)

    async def _try_substitute(
        self,
        original_tool: str,
        substitute_tool: str,
        tool_func: Callable,
        args: tuple,
        kwargs: dict,
        config: FallbackConfig,
    ) -> FallbackResult:
        """Try executing substitute tool."""
        logger.info(f"Attempting substitute tool {substitute_tool} for {original_tool}")

        try:
            result = await asyncio.wait_for(
                self._execute_tool(tool_func, args, kwargs),
                timeout=config.timeout_seconds,
            )

            self._add_notification(
                original_tool,
                f"Used substitute tool {substitute_tool} due to unavailability",
                "info",
            )

            return FallbackResult(
                success=True,
                result=result,
                strategy_used=FallbackStrategy.SUBSTITUTE,
                original_tool=original_tool,
                substitute_tool_used=substitute_tool,
            )

        except Exception as e:
            logger.error(f"Substitute tool {substitute_tool} also failed: {e}")
            return FallbackResult(
                success=False,
                result=None,
                strategy_used=FallbackStrategy.SUBSTITUTE,
                error=f"Both {original_tool} and substitute {substitute_tool} failed",
                original_tool=original_tool,
                substitute_tool_used=substitute_tool,
            )

    def _cache_result(
        self,
        tool_name: str,
        args: tuple,
        kwargs: dict,
        result: Any,
        ttl_seconds: int,
    ) -> None:
        """Cache a tool result."""
        cache_key = f"{tool_name}:{hash(str(args))}:{hash(str(sorted(kwargs.items())))}"
        self._cache[cache_key] = (result, datetime.utcnow() + timedelta(seconds=ttl_seconds))

    def _get_cached(
        self,
        tool_name: str,
        args: tuple,
        kwargs: dict,
    ) -> Optional[Any]:
        """Get cached result if valid."""
        cache_key = f"{tool_name}:{hash(str(args))}:{hash(str(sorted(kwargs.items())))}"

        if cache_key in self._cache:
            result, expires = self._cache[cache_key]
            if datetime.utcnow() < expires:
                return result
            del self._cache[cache_key]

        return None

    def _add_notification(
        self,
        tool_name: str,
        message: str,
        level: str = "info",
    ) -> None:
        """Add a user notification."""
        self._notifications.append({
            "tool": tool_name,
            "message": message,
            "level": level,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def get_notifications(self, clear: bool = True) -> List[Dict[str, Any]]:
        """Get pending notifications."""
        notifications = list(self._notifications)
        if clear:
            self._notifications.clear()
        return notifications
