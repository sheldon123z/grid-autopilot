# -*- coding: utf-8 -*-
"""
Agent Executor with Timeout, Retry, and Circuit Breaker.

Provides reliable agent execution with:
- Configurable timeouts
- Exponential backoff retry
- Circuit breaker pattern for failure isolation
- Graceful cancellation
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Awaitable, Callable, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


@dataclass
class ExecutionResult:
    """Result of an agent execution attempt."""

    success: bool
    result: Optional[Any] = None
    error: Optional[Exception] = None
    attempts: int = 1
    total_time_ms: float = 0.0
    was_timeout: bool = False
    was_cancelled: bool = False


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker behavior."""

    failure_threshold: int = 5  # Failures before opening circuit
    success_threshold: int = 2  # Successes in half-open to close
    timeout_seconds: float = 30.0  # Time before trying again after open
    half_open_max_calls: int = 3  # Max concurrent calls in half-open


class CircuitBreaker:
    """
    Circuit breaker for agent failure isolation.

    Prevents cascading failures by:
    1. Tracking failures per agent
    2. Opening circuit when threshold reached
    3. Periodically testing recovery
    4. Closing circuit when recovered

    Example:
        breaker = CircuitBreaker("deep_research")

        if breaker.can_execute():
            try:
                result = await agent.invoke(...)
                breaker.record_success()
            except Exception as e:
                breaker.record_failure()
                raise
        else:
            raise CircuitOpenError(breaker.state)
    """

    def __init__(
        self,
        agent_name: str,
        config: Optional[CircuitBreakerConfig] = None,
    ):
        """
        Initialize circuit breaker.

        Args:
            agent_name: Name of the agent this breaker protects
            config: Optional custom configuration
        """
        self.agent_name = agent_name
        self.config = config or CircuitBreakerConfig()

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: Optional[datetime] = None
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        """Get current circuit state, checking for timeout recovery."""
        if self._state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
        return self._state

    def can_execute(self) -> bool:
        """Check if execution is allowed in current state."""
        state = self.state  # This may transition OPEN -> HALF_OPEN

        if state == CircuitState.CLOSED:
            return True
        elif state == CircuitState.HALF_OPEN:
            return self._half_open_calls < self.config.half_open_max_calls
        else:  # OPEN
            return False

    def record_success(self) -> None:
        """Record a successful execution."""
        if self._state == CircuitState.HALF_OPEN:
            self._success_count += 1
            if self._success_count >= self.config.success_threshold:
                self._close_circuit()
        elif self._state == CircuitState.CLOSED:
            # Reset failure count on success
            self._failure_count = 0

    def record_failure(self) -> None:
        """Record a failed execution."""
        self._failure_count += 1
        self._last_failure_time = datetime.utcnow()

        if self._state == CircuitState.HALF_OPEN:
            # Any failure in half-open reopens the circuit
            self._open_circuit()
        elif self._state == CircuitState.CLOSED:
            if self._failure_count >= self.config.failure_threshold:
                self._open_circuit()

    def force_open(self) -> None:
        """Manually open the circuit."""
        self._open_circuit()

    def force_close(self) -> None:
        """Manually close the circuit (use with caution)."""
        self._close_circuit()

    def get_stats(self) -> dict[str, Any]:
        """Get circuit breaker statistics."""
        return {
            "agent_name": self.agent_name,
            "state": self.state.value,
            "failure_count": self._failure_count,
            "success_count": self._success_count,
            "last_failure": (
                self._last_failure_time.isoformat() if self._last_failure_time else None
            ),
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "success_threshold": self.config.success_threshold,
                "timeout_seconds": self.config.timeout_seconds,
            },
        }

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt recovery."""
        if self._last_failure_time is None:
            return True
        elapsed = datetime.utcnow() - self._last_failure_time
        return elapsed.total_seconds() >= self.config.timeout_seconds

    def _open_circuit(self) -> None:
        """Open the circuit."""
        self._state = CircuitState.OPEN
        self._success_count = 0
        logger.warning(f"Circuit breaker OPENED for agent: {self.agent_name}")

    def _close_circuit(self) -> None:
        """Close the circuit."""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._half_open_calls = 0
        logger.info(f"Circuit breaker CLOSED for agent: {self.agent_name}")


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""

    max_attempts: int = 3
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 30.0
    exponential_base: float = 2.0
    jitter: bool = True  # Add randomness to prevent thundering herd


@dataclass
class TimeoutConfig:
    """Configuration for timeout behavior."""

    timeout_seconds: float = 60.0
    grace_period_seconds: float = 5.0  # Extra time for cleanup


class AgentExecutor:
    """
    Reliable agent executor with timeout and retry support.

    Features:
    - Configurable timeouts per agent
    - Exponential backoff retry with jitter
    - Circuit breaker integration
    - Graceful cancellation

    Example:
        executor = AgentExecutor()

        result = await executor.execute_with_timeout(
            agent.invoke({"message": "..."}),
            timeout=60.0,
            agent_name="deep_research"
        )

        if not result.success:
            if result.was_timeout:
                print("Agent timed out")
            elif result.was_cancelled:
                print("Agent was cancelled")
            else:
                print(f"Agent failed: {result.error}")
    """

    # Default timeouts per agent type
    DEFAULT_TIMEOUTS: dict[str, float] = {
        "supervisor": 120.0,
        "deep_research": 90.0,
        "knowledge_retrieval": 30.0,
        "brainstorm": 90.0,
        "default": 60.0,
    }

    def __init__(
        self,
        timeout_config: Optional[TimeoutConfig] = None,
        retry_config: Optional[RetryConfig] = None,
    ):
        """
        Initialize the executor.

        Args:
            timeout_config: Default timeout configuration
            retry_config: Default retry configuration
        """
        self.timeout_config = timeout_config or TimeoutConfig()
        self.retry_config = retry_config or RetryConfig()

        # Circuit breakers per agent
        self._circuit_breakers: dict[str, CircuitBreaker] = {}

        # Track active tasks for cancellation
        self._active_tasks: dict[str, asyncio.Task] = {}

    def get_circuit_breaker(self, agent_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for an agent."""
        if agent_name not in self._circuit_breakers:
            self._circuit_breakers[agent_name] = CircuitBreaker(agent_name)
        return self._circuit_breakers[agent_name]

    async def execute_with_timeout(
        self,
        coro: Awaitable[T],
        timeout: Optional[float] = None,
        agent_name: str = "default",
        task_id: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Execute an async operation with timeout.

        Args:
            coro: The coroutine to execute
            timeout: Timeout in seconds (default from config or agent type)
            agent_name: Name of the agent for logging and circuit breaker
            task_id: Optional task ID for tracking and cancellation

        Returns:
            ExecutionResult with success/failure status
        """
        if timeout is None:
            timeout = self.DEFAULT_TIMEOUTS.get(
                agent_name, self.timeout_config.timeout_seconds
            )

        # Check circuit breaker
        breaker = self.get_circuit_breaker(agent_name)
        if not breaker.can_execute():
            return ExecutionResult(
                success=False,
                error=Exception(f"Circuit breaker open for {agent_name}"),
                attempts=0,
            )

        start_time = time.time()
        task = asyncio.create_task(coro)

        if task_id:
            self._active_tasks[task_id] = task

        try:
            result = await asyncio.wait_for(
                task, timeout=timeout + self.timeout_config.grace_period_seconds
            )
            breaker.record_success()

            return ExecutionResult(
                success=True,
                result=result,
                total_time_ms=(time.time() - start_time) * 1000,
            )

        except asyncio.TimeoutError:
            breaker.record_failure()
            logger.warning(f"Agent {agent_name} timed out after {timeout}s")

            # Attempt graceful cancellation
            await self.graceful_cancel(task, timeout=self.timeout_config.grace_period_seconds)

            return ExecutionResult(
                success=False,
                error=TimeoutError(f"Agent {agent_name} exceeded {timeout}s timeout"),
                total_time_ms=(time.time() - start_time) * 1000,
                was_timeout=True,
            )

        except asyncio.CancelledError:
            return ExecutionResult(
                success=False,
                error=asyncio.CancelledError(),
                total_time_ms=(time.time() - start_time) * 1000,
                was_cancelled=True,
            )

        except Exception as e:
            breaker.record_failure()
            logger.exception(f"Agent {agent_name} failed with error")

            return ExecutionResult(
                success=False,
                error=e,
                total_time_ms=(time.time() - start_time) * 1000,
            )

        finally:
            if task_id and task_id in self._active_tasks:
                del self._active_tasks[task_id]

    async def retry_with_backoff(
        self,
        func: Callable[[], Awaitable[T]],
        agent_name: str = "default",
        max_attempts: Optional[int] = None,
        retryable_exceptions: Optional[tuple[type[Exception], ...]] = None,
    ) -> ExecutionResult:
        """
        Execute with exponential backoff retry.

        Args:
            func: Async function to execute (will be called on each attempt)
            agent_name: Name of the agent for logging
            max_attempts: Override default max attempts
            retryable_exceptions: Tuple of exception types to retry on

        Returns:
            ExecutionResult with final outcome
        """
        max_attempts = max_attempts or self.retry_config.max_attempts
        retryable = retryable_exceptions or (Exception,)

        last_error: Optional[Exception] = None
        total_time_start = time.time()

        for attempt in range(1, max_attempts + 1):
            try:
                # Execute with timeout
                result = await self.execute_with_timeout(
                    func(),
                    agent_name=agent_name,
                )

                if result.success:
                    result.attempts = attempt
                    return result

                # Check if we should retry
                if result.was_timeout or result.was_cancelled:
                    # Don't retry timeouts or cancellations
                    result.attempts = attempt
                    return result

                last_error = result.error

            except retryable as e:
                last_error = e
                logger.warning(
                    f"Attempt {attempt}/{max_attempts} failed for {agent_name}: {e}"
                )

            # Calculate backoff delay
            if attempt < max_attempts:
                delay = self._calculate_backoff(attempt)
                logger.info(f"Retrying {agent_name} in {delay:.2f}s...")
                await asyncio.sleep(delay)

        return ExecutionResult(
            success=False,
            error=last_error,
            attempts=max_attempts,
            total_time_ms=(time.time() - total_time_start) * 1000,
        )

    async def graceful_cancel(
        self,
        task: asyncio.Task,
        timeout: float = 5.0,
    ) -> bool:
        """
        Attempt graceful cancellation of a task.

        Args:
            task: The task to cancel
            timeout: Time to wait for graceful shutdown

        Returns:
            True if cancelled successfully, False if forced
        """
        if task.done():
            return True

        # Request cancellation
        task.cancel()

        try:
            # Wait for graceful shutdown
            await asyncio.wait_for(asyncio.shield(task), timeout=timeout)
            return True
        except (asyncio.TimeoutError, asyncio.CancelledError):
            # Force kill if graceful shutdown times out
            if not task.done():
                task.cancel()
            return False

    async def cancel_by_id(self, task_id: str) -> bool:
        """
        Cancel a running task by its ID.

        Args:
            task_id: The task identifier

        Returns:
            True if task was found and cancelled
        """
        task = self._active_tasks.get(task_id)
        if task and not task.done():
            return await self.graceful_cancel(task)
        return False

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate backoff delay for a given attempt number."""
        delay = self.retry_config.base_delay_seconds * (
            self.retry_config.exponential_base ** (attempt - 1)
        )
        delay = min(delay, self.retry_config.max_delay_seconds)

        if self.retry_config.jitter:
            # Add up to 25% jitter
            jitter = delay * 0.25 * random.random()
            delay += jitter

        return delay

    def get_all_circuit_stats(self) -> dict[str, dict[str, Any]]:
        """Get statistics for all circuit breakers."""
        return {
            name: breaker.get_stats()
            for name, breaker in self._circuit_breakers.items()
        }

    def reset_circuit_breaker(self, agent_name: str) -> None:
        """Reset circuit breaker for an agent."""
        if agent_name in self._circuit_breakers:
            self._circuit_breakers[agent_name].force_close()
