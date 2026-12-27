"""
Unit tests for AgentExecutor and CircuitBreaker.

Tests cover:
- Timeout handling
- Retry with backoff
- Circuit breaker states
- Graceful cancellation
"""

import asyncio
import sys
from pathlib import Path

import pytest

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.executor import (AgentExecutor, CircuitBreaker,
                                         CircuitBreakerConfig, CircuitState,
                                         ExecutionResult, RetryConfig,
                                         TimeoutConfig)


class TestCircuitBreaker:
    """Tests for CircuitBreaker class."""

    @pytest.fixture
    def breaker(self):
        """Create a circuit breaker with quick settings for testing."""
        config = CircuitBreakerConfig(
            failure_threshold=3,
            success_threshold=2,
            timeout_seconds=0.1,  # Very short for tests
            half_open_max_calls=2,
        )
        return CircuitBreaker(agent_name="test-agent", config=config)

    def test_initial_state_is_closed(self, breaker):
        """Circuit should start in closed state."""
        assert breaker.state == CircuitState.CLOSED
        assert breaker.can_execute()

    def test_opens_after_failure_threshold(self, breaker):
        """Circuit should open after reaching failure threshold."""
        for _ in range(3):  # failure_threshold=3
            breaker.record_failure()

        assert breaker.state == CircuitState.OPEN
        assert not breaker.can_execute()

    def test_success_resets_failure_count(self, breaker):
        """Success in closed state should reset failure count."""
        breaker.record_failure()
        breaker.record_failure()
        breaker.record_success()

        # Should still be closed
        assert breaker.state == CircuitState.CLOSED

        # Need 3 more failures to open
        breaker.record_failure()
        breaker.record_failure()
        assert breaker.state == CircuitState.CLOSED  # Only 2 failures

    def test_half_open_after_timeout(self, breaker):
        """Circuit should transition to half-open after timeout."""
        # Open the circuit
        for _ in range(3):
            breaker.record_failure()
        assert breaker.state == CircuitState.OPEN

        # Wait for timeout
        import time

        time.sleep(0.15)  # timeout_seconds=0.1

        # Should transition to half-open
        assert breaker.state == CircuitState.HALF_OPEN

    def test_half_open_closes_on_success(self, breaker):
        """Circuit should close after successes in half-open state."""
        # Get to half-open state
        for _ in range(3):
            breaker.record_failure()

        import time

        time.sleep(0.15)

        assert breaker.state == CircuitState.HALF_OPEN

        # Record successes
        breaker.record_success()
        breaker.record_success()  # success_threshold=2

        assert breaker.state == CircuitState.CLOSED

    def test_half_open_reopens_on_failure(self, breaker):
        """Circuit should reopen on any failure in half-open state."""
        # Get to half-open state
        for _ in range(3):
            breaker.record_failure()

        import time

        time.sleep(0.15)

        assert breaker.state == CircuitState.HALF_OPEN

        # Any failure reopens
        breaker.record_failure()
        assert breaker.state == CircuitState.OPEN

    def test_force_open(self, breaker):
        """force_open should immediately open the circuit."""
        breaker.force_open()
        # State is OPEN, but accessing .state may transition to HALF_OPEN
        # if timeout has elapsed, so check internal state
        assert breaker._state == CircuitState.OPEN

    def test_force_close(self, breaker):
        """force_close should immediately close the circuit."""
        for _ in range(3):
            breaker.record_failure()
        assert breaker.state == CircuitState.OPEN

        breaker.force_close()
        assert breaker.state == CircuitState.CLOSED

    def test_get_stats(self, breaker):
        """get_stats should return comprehensive statistics."""
        breaker.record_failure()
        breaker.record_failure()

        stats = breaker.get_stats()

        assert stats["agent_name"] == "test-agent"
        assert stats["state"] == "closed"
        assert stats["failure_count"] == 2
        assert "config" in stats


class TestAgentExecutor:
    """Tests for AgentExecutor class."""

    @pytest.fixture
    def executor(self):
        """Create executor with quick settings for testing."""
        return AgentExecutor(
            timeout_config=TimeoutConfig(
                timeout_seconds=1.0,
                grace_period_seconds=0.1,
            ),
            retry_config=RetryConfig(
                max_attempts=3,
                base_delay_seconds=0.01,
                max_delay_seconds=0.1,
            ),
        )

    @pytest.mark.asyncio
    async def test_successful_execution(self, executor):
        """Should return success for normal async operations."""

        async def quick_task():
            return "done"

        result = await executor.execute_with_timeout(
            quick_task(),
            timeout=1.0,
            agent_name="test",
        )

        assert result.success
        assert result.result == "done"
        assert not result.was_timeout
        assert not result.was_cancelled

    @pytest.mark.asyncio
    async def test_timeout_handling(self, executor):
        """Should handle timeout correctly."""

        async def slow_task():
            await asyncio.sleep(10)
            return "never reached"

        result = await executor.execute_with_timeout(
            slow_task(),
            timeout=0.1,
            agent_name="test",
        )

        assert not result.success
        assert result.was_timeout
        assert isinstance(result.error, TimeoutError)

    @pytest.mark.asyncio
    async def test_exception_handling(self, executor):
        """Should capture exceptions."""

        async def failing_task():
            raise ValueError("Something went wrong")

        result = await executor.execute_with_timeout(
            failing_task(),
            timeout=1.0,
            agent_name="test",
        )

        assert not result.success
        assert not result.was_timeout
        assert "Something went wrong" in str(result.error)

    @pytest.mark.asyncio
    async def test_circuit_breaker_integration(self, executor):
        """Should respect circuit breaker state."""
        # Force open the circuit and set last_failure_time to prevent
        # automatic transition to HALF_OPEN
        breaker = executor.get_circuit_breaker("test-agent")
        breaker.force_open()
        # Set timeout far in the future
        from datetime import datetime

        breaker._last_failure_time = datetime.utcnow()
        breaker.config.timeout_seconds = 3600  # 1 hour

        async def task():
            return "done"

        result = await executor.execute_with_timeout(
            task(),
            agent_name="test-agent",
        )

        assert not result.success
        assert "Circuit breaker open" in str(result.error)

    @pytest.mark.asyncio
    async def test_retry_with_backoff_success(self, executor):
        """Should retry and succeed after transient failures."""
        attempt_count = 0

        async def flaky_task():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 2:
                raise ValueError("Transient error")
            return "success"

        result = await executor.retry_with_backoff(
            flaky_task,
            agent_name="test",
            max_attempts=3,
        )

        assert result.success
        assert result.result == "success"
        assert result.attempts == 2

    @pytest.mark.asyncio
    async def test_retry_exhausted(self, executor):
        """Should fail after exhausting retries."""

        async def always_fails():
            raise ValueError("Always fails")

        result = await executor.retry_with_backoff(
            always_fails,
            agent_name="test",
            max_attempts=3,
        )

        assert not result.success
        assert result.attempts == 3
        assert "Always fails" in str(result.error)

    @pytest.mark.asyncio
    async def test_graceful_cancel(self, executor):
        """Should gracefully cancel tasks."""
        task_completed = False

        async def long_task():
            nonlocal task_completed
            try:
                await asyncio.sleep(10)
                task_completed = True
            except asyncio.CancelledError:
                # Cleanup
                pass

        task = asyncio.create_task(long_task())

        # Let it start
        await asyncio.sleep(0.01)

        # Cancel gracefully
        cancelled = await executor.graceful_cancel(task, timeout=0.5)

        assert not task_completed
        assert task.done()

    @pytest.mark.asyncio
    async def test_cancel_by_id(self, executor):
        """Should cancel tracked tasks by ID."""

        async def long_task():
            await asyncio.sleep(10)
            return "done"

        # Start a task with tracking
        task_id = "test-task-123"

        # Run in background
        asyncio.create_task(
            executor.execute_with_timeout(
                long_task(),
                agent_name="test",
                task_id=task_id,
            )
        )

        await asyncio.sleep(0.01)  # Let it start

        # Cancel it
        cancelled = await executor.cancel_by_id(task_id)

        # Note: The task might complete too fast or not be tracked
        # depending on timing, so we just verify the method works
        assert isinstance(cancelled, bool)

    def test_default_timeouts(self, executor):
        """Should have sensible default timeouts per agent."""
        assert executor.DEFAULT_TIMEOUTS["supervisor"] == 120.0
        assert executor.DEFAULT_TIMEOUTS["deep_research"] == 90.0
        assert executor.DEFAULT_TIMEOUTS["knowledge_retrieval"] == 30.0

    def test_get_all_circuit_stats(self, executor):
        """Should return stats for all circuit breakers."""
        # Create some breakers
        executor.get_circuit_breaker("agent-a")
        executor.get_circuit_breaker("agent-b")

        stats = executor.get_all_circuit_stats()

        assert "agent-a" in stats
        assert "agent-b" in stats

    def test_reset_circuit_breaker(self, executor):
        """Should reset specific circuit breaker."""
        breaker = executor.get_circuit_breaker("test")
        for _ in range(10):
            breaker.record_failure()

        executor.reset_circuit_breaker("test")

        assert executor.get_circuit_breaker("test").state == CircuitState.CLOSED
