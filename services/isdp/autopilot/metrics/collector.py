"""
Metrics Collector

Collects metrics from autopilot operations including tool invocations,
success rates, and cruise effectiveness.
"""

import asyncio
import functools
import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TypeVar

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

T = TypeVar("T")


class CruiseMetrics(BaseModel):
    """Metrics for a cruise operation."""

    cruise_id: str
    coverage_rate: float = Field(
        default=0.0,
        description="Cruise coverage rate (0-1)"
    )
    alarm_noise_reduction_rate: float = Field(
        default=0.0,
        description="Rate of noise reduction in alarms (0-1)"
    )
    avg_locate_time_seconds: float = Field(
        default=0.0,
        description="Average time to locate faults in seconds"
    )
    suggestion_adoption_rate: float = Field(
        default=0.0,
        description="Rate at which suggestions are adopted (0-1)"
    )
    ticket_close_time_hours: float = Field(
        default=0.0,
        description="Average time to close tickets in hours"
    )
    false_positive_rate: float = Field(
        default=0.0,
        description="Rate of false positives (0-1)"
    )
    total_alarms_processed: int = 0
    total_faults_diagnosed: int = 0
    total_tickets_generated: int = 0
    total_disposals_executed: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SessionMetrics(BaseModel):
    """Metrics for a session."""

    session_id: str
    cruise_id: Optional[str] = None
    total_steps: int = 0
    successful_steps: int = 0
    failed_steps: int = 0
    tool_call_count: int = 0
    tool_error_count: int = 0
    total_duration_seconds: float = 0.0
    avg_step_duration_seconds: float = 0.0
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class ToolMetrics(BaseModel):
    """Metrics for tool invocations."""

    tool_name: str
    invocation_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    total_duration_ms: float = 0.0
    avg_duration_ms: float = 0.0
    min_duration_ms: float = float("inf")
    max_duration_ms: float = 0.0
    last_invocation: Optional[datetime] = None


class MetricsCollector:
    """
    Collects and aggregates metrics from autopilot operations.

    Features:
    - Automatic tool invocation metrics
    - Session-level metrics tracking
    - Cruise effectiveness metrics
    - Instrumentation decorators
    """

    def __init__(self, store=None):
        """
        Initialize MetricsCollector.

        Args:
            store: MetricsStore instance for persistence
        """
        self.store = store

        # In-memory metric accumulators
        self._tool_metrics: Dict[str, ToolMetrics] = {}
        self._session_metrics: Dict[str, SessionMetrics] = {}
        self._cruise_metrics: Dict[str, CruiseMetrics] = {}

        # Active timers
        self._active_timers: Dict[str, float] = {}

    def start_session(
        self,
        session_id: str,
        cruise_id: Optional[str] = None,
    ) -> SessionMetrics:
        """
        Start tracking metrics for a new session.

        Args:
            session_id: Session identifier
            cruise_id: Optional associated cruise ID

        Returns:
            Created session metrics
        """
        metrics = SessionMetrics(
            session_id=session_id,
            cruise_id=cruise_id,
        )
        self._session_metrics[session_id] = metrics
        logger.debug(f"Started session metrics: {session_id}")
        return metrics

    def end_session(self, session_id: str) -> Optional[SessionMetrics]:
        """
        End a session and finalize its metrics.

        Args:
            session_id: Session identifier

        Returns:
            Final session metrics
        """
        if session_id not in self._session_metrics:
            return None

        metrics = self._session_metrics[session_id]
        metrics.completed_at = datetime.utcnow()
        metrics.total_duration_seconds = (
            metrics.completed_at - metrics.started_at
        ).total_seconds()

        if metrics.total_steps > 0:
            metrics.avg_step_duration_seconds = (
                metrics.total_duration_seconds / metrics.total_steps
            )

        # Persist to store
        if self.store:
            asyncio.create_task(self.store.save_session_metrics(metrics))

        logger.debug(f"Ended session metrics: {session_id}")
        return metrics

    def record_step(
        self,
        session_id: str,
        success: bool,
        duration_seconds: Optional[float] = None,
    ) -> None:
        """
        Record a step execution in a session.

        Args:
            session_id: Session identifier
            success: Whether the step succeeded
            duration_seconds: Optional step duration
        """
        if session_id not in self._session_metrics:
            return

        metrics = self._session_metrics[session_id]
        metrics.total_steps += 1

        if success:
            metrics.successful_steps += 1
        else:
            metrics.failed_steps += 1

    def record_tool_invocation(
        self,
        tool_name: str,
        session_id: Optional[str] = None,
        success: bool = True,
        duration_ms: float = 0.0,
        error: Optional[str] = None,
    ) -> None:
        """
        Record a tool invocation.

        Args:
            tool_name: Name of the tool
            session_id: Optional session ID
            success: Whether the invocation succeeded
            duration_ms: Duration in milliseconds
            error: Optional error message
        """
        # Update tool metrics
        if tool_name not in self._tool_metrics:
            self._tool_metrics[tool_name] = ToolMetrics(tool_name=tool_name)

        metrics = self._tool_metrics[tool_name]
        metrics.invocation_count += 1
        metrics.total_duration_ms += duration_ms
        metrics.last_invocation = datetime.utcnow()

        if success:
            metrics.success_count += 1
        else:
            metrics.failure_count += 1

        if duration_ms > 0:
            metrics.min_duration_ms = min(metrics.min_duration_ms, duration_ms)
            metrics.max_duration_ms = max(metrics.max_duration_ms, duration_ms)
            metrics.avg_duration_ms = (
                metrics.total_duration_ms / metrics.invocation_count
            )

        # Update session metrics
        if session_id and session_id in self._session_metrics:
            session_metrics = self._session_metrics[session_id]
            session_metrics.tool_call_count += 1
            if not success:
                session_metrics.tool_error_count += 1

    def start_cruise(self, cruise_id: str) -> CruiseMetrics:
        """
        Start tracking metrics for a cruise operation.

        Args:
            cruise_id: Cruise identifier

        Returns:
            Created cruise metrics
        """
        metrics = CruiseMetrics(cruise_id=cruise_id)
        self._cruise_metrics[cruise_id] = metrics
        logger.debug(f"Started cruise metrics: {cruise_id}")
        return metrics

    def update_cruise_metrics(
        self,
        cruise_id: str,
        **updates,
    ) -> Optional[CruiseMetrics]:
        """
        Update cruise metrics with new values.

        Args:
            cruise_id: Cruise identifier
            **updates: Metric updates as keyword arguments

        Returns:
            Updated metrics
        """
        if cruise_id not in self._cruise_metrics:
            return None

        metrics = self._cruise_metrics[cruise_id]

        for key, value in updates.items():
            if hasattr(metrics, key):
                setattr(metrics, key, value)

        metrics.timestamp = datetime.utcnow()
        return metrics

    def record_alarm_processed(
        self,
        cruise_id: str,
        is_noise: bool = False,
    ) -> None:
        """Record an alarm being processed."""
        if cruise_id not in self._cruise_metrics:
            return

        metrics = self._cruise_metrics[cruise_id]
        metrics.total_alarms_processed += 1

    def record_fault_diagnosed(
        self,
        cruise_id: str,
        locate_time_seconds: float,
    ) -> None:
        """Record a fault diagnosis with localization time."""
        if cruise_id not in self._cruise_metrics:
            return

        metrics = self._cruise_metrics[cruise_id]
        metrics.total_faults_diagnosed += 1

        # Update average locate time
        total = metrics.avg_locate_time_seconds * (metrics.total_faults_diagnosed - 1)
        metrics.avg_locate_time_seconds = (
            total + locate_time_seconds
        ) / metrics.total_faults_diagnosed

    def record_ticket_generated(self, cruise_id: str) -> None:
        """Record a ticket being generated."""
        if cruise_id not in self._cruise_metrics:
            return

        metrics = self._cruise_metrics[cruise_id]
        metrics.total_tickets_generated += 1

    def record_disposal_executed(self, cruise_id: str) -> None:
        """Record a disposal being executed."""
        if cruise_id not in self._cruise_metrics:
            return

        metrics = self._cruise_metrics[cruise_id]
        metrics.total_disposals_executed += 1

    def get_tool_metrics(self, tool_name: str) -> Optional[ToolMetrics]:
        """Get metrics for a specific tool."""
        return self._tool_metrics.get(tool_name)

    def get_all_tool_metrics(self) -> Dict[str, ToolMetrics]:
        """Get metrics for all tools."""
        return dict(self._tool_metrics)

    def get_session_metrics(self, session_id: str) -> Optional[SessionMetrics]:
        """Get metrics for a specific session."""
        return self._session_metrics.get(session_id)

    def get_cruise_metrics(self, cruise_id: str) -> Optional[CruiseMetrics]:
        """Get metrics for a specific cruise."""
        return self._cruise_metrics.get(cruise_id)

    def start_timer(self, timer_id: str) -> None:
        """Start a named timer."""
        self._active_timers[timer_id] = time.time()

    def stop_timer(self, timer_id: str) -> float:
        """
        Stop a named timer and return elapsed time in seconds.

        Args:
            timer_id: Timer identifier

        Returns:
            Elapsed time in seconds
        """
        if timer_id not in self._active_timers:
            return 0.0

        start_time = self._active_timers.pop(timer_id)
        return time.time() - start_time


# Global collector instance
_global_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance."""
    global _global_collector
    if _global_collector is None:
        _global_collector = MetricsCollector()
    return _global_collector


def set_metrics_collector(collector: MetricsCollector) -> None:
    """Set the global metrics collector instance."""
    global _global_collector
    _global_collector = collector


def collect_metrics(metric_name: str) -> Callable:
    """
    Decorator to automatically collect metrics for a function.

    Usage:
        @collect_metrics("cruise.diagnose_fault")
        async def diagnose_fault(alarm_id: str):
            ...

    Args:
        metric_name: Name for the metric (e.g., "cruise.locate_time")

    Returns:
        Decorated function
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            collector = get_metrics_collector()
            start_time = time.time()
            error = None

            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                error = str(e)
                raise
            finally:
                duration_ms = (time.time() - start_time) * 1000
                session_id = kwargs.get("session_id")

                collector.record_tool_invocation(
                    tool_name=metric_name,
                    session_id=session_id,
                    success=error is None,
                    duration_ms=duration_ms,
                    error=error,
                )

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            collector = get_metrics_collector()
            start_time = time.time()
            error = None

            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                error = str(e)
                raise
            finally:
                duration_ms = (time.time() - start_time) * 1000
                session_id = kwargs.get("session_id")

                collector.record_tool_invocation(
                    tool_name=metric_name,
                    session_id=session_id,
                    success=error is None,
                    duration_ms=duration_ms,
                    error=error,
                )

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
