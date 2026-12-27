"""
Tests for metrics collector module.
"""

import sys
import time

import pytest

sys.path.insert(0, "/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot")

from metrics.collector import (CruiseMetrics, MetricsCollector, SessionMetrics,
                               ToolMetrics, collect_metrics)


class TestCruiseMetrics:
    """Tests for CruiseMetrics model."""

    def test_create_cruise_metrics(self):
        """Test creating cruise metrics."""
        metrics = CruiseMetrics(cruise_id="cruise-001")

        assert metrics.cruise_id == "cruise-001"
        assert metrics.coverage_rate == 0.0
        assert metrics.total_alarms_processed == 0

    def test_cruise_metrics_with_values(self):
        """Test cruise metrics with values."""
        metrics = CruiseMetrics(
            cruise_id="cruise-001",
            coverage_rate=0.95,
            alarm_noise_reduction_rate=0.60,
            avg_locate_time_seconds=45.0,
            total_alarms_processed=100,
        )

        assert metrics.coverage_rate == 0.95
        assert metrics.alarm_noise_reduction_rate == 0.60
        assert metrics.total_alarms_processed == 100


class TestSessionMetrics:
    """Tests for SessionMetrics model."""

    def test_create_session_metrics(self):
        """Test creating session metrics."""
        metrics = SessionMetrics(session_id="session-001")

        assert metrics.session_id == "session-001"
        assert metrics.total_steps == 0
        assert metrics.started_at is not None

    def test_session_metrics_with_values(self):
        """Test session metrics with values."""
        metrics = SessionMetrics(
            session_id="session-001",
            cruise_id="cruise-001",
            total_steps=10,
            successful_steps=8,
            failed_steps=2,
        )

        assert metrics.total_steps == 10
        assert metrics.successful_steps == 8


class TestToolMetrics:
    """Tests for ToolMetrics model."""

    def test_create_tool_metrics(self):
        """Test creating tool metrics."""
        metrics = ToolMetrics(tool_name="alarm_platform")

        assert metrics.tool_name == "alarm_platform"
        assert metrics.invocation_count == 0
        assert metrics.avg_duration_ms == 0.0

    def test_tool_metrics_with_values(self):
        """Test tool metrics with values."""
        metrics = ToolMetrics(
            tool_name="alarm_platform",
            invocation_count=100,
            success_count=95,
            failure_count=5,
            avg_duration_ms=150.5,
        )

        assert metrics.invocation_count == 100
        assert metrics.success_count == 95


class TestMetricsCollector:
    """Tests for MetricsCollector service."""

    @pytest.fixture
    def collector(self):
        """Create a metrics collector."""
        return MetricsCollector()

    def test_create_collector(self, collector):
        """Test creating a collector."""
        assert collector is not None

    def test_start_session(self, collector):
        """Test starting a session."""
        metrics = collector.start_session("session-001")

        assert metrics.session_id == "session-001"
        assert metrics.started_at is not None

    def test_start_session_with_cruise(self, collector):
        """Test starting session with cruise ID."""
        metrics = collector.start_session(
            session_id="session-001",
            cruise_id="cruise-001",
        )

        assert metrics.cruise_id == "cruise-001"

    def test_end_session(self, collector):
        """Test ending a session."""
        collector.start_session("session-001")
        metrics = collector.end_session("session-001")

        assert metrics.completed_at is not None
        assert metrics.total_duration_seconds >= 0

    def test_record_step(self, collector):
        """Test recording a step."""
        collector.start_session("session-001")

        collector.record_step("session-001", success=True)
        collector.record_step("session-001", success=True)
        collector.record_step("session-001", success=False)

        metrics = collector.get_session_metrics("session-001")

        assert metrics.total_steps == 3
        assert metrics.successful_steps == 2
        assert metrics.failed_steps == 1


class TestMetricsCollectorToolTracking:
    """Tests for tool invocation tracking."""

    @pytest.fixture
    def collector(self):
        """Create a metrics collector."""
        return MetricsCollector()

    def test_record_tool_invocation(self, collector):
        """Test recording tool invocation."""
        collector.record_tool_invocation(
            tool_name="alarm_platform",
            success=True,
            duration_ms=150.0,
        )

        metrics = collector.get_tool_metrics("alarm_platform")

        assert metrics.invocation_count == 1
        assert metrics.success_count == 1
        assert metrics.avg_duration_ms == 150.0

    def test_record_multiple_invocations(self, collector):
        """Test recording multiple tool invocations."""
        collector.record_tool_invocation(
            tool_name="alarm_platform", success=True, duration_ms=100.0
        )
        collector.record_tool_invocation(
            tool_name="alarm_platform", success=True, duration_ms=200.0
        )
        collector.record_tool_invocation(
            tool_name="alarm_platform", success=False, duration_ms=50.0
        )

        metrics = collector.get_tool_metrics("alarm_platform")

        assert metrics.invocation_count == 3
        assert metrics.success_count == 2
        assert metrics.failure_count == 1
        assert metrics.min_duration_ms == 50.0
        assert metrics.max_duration_ms == 200.0

    def test_record_tool_with_session(self, collector):
        """Test recording tool with session tracking."""
        collector.start_session("session-001")

        collector.record_tool_invocation(
            tool_name="alarm_platform",
            session_id="session-001",
            success=True,
            duration_ms=100.0,
        )

        session = collector.get_session_metrics("session-001")
        assert session.tool_call_count == 1

    def test_get_all_tool_metrics(self, collector):
        """Test getting all tool metrics."""
        collector.record_tool_invocation("tool_a", True, 100.0)
        collector.record_tool_invocation("tool_b", True, 200.0)

        all_metrics = collector.get_all_tool_metrics()

        assert "tool_a" in all_metrics
        assert "tool_b" in all_metrics


class TestMetricsCollectorCruiseTracking:
    """Tests for cruise metrics tracking."""

    @pytest.fixture
    def collector(self):
        """Create a metrics collector."""
        return MetricsCollector()

    def test_start_cruise(self, collector):
        """Test starting cruise metrics."""
        metrics = collector.start_cruise("cruise-001")

        assert metrics.cruise_id == "cruise-001"
        assert metrics.total_alarms_processed == 0

    def test_update_cruise_metrics(self, collector):
        """Test updating cruise metrics."""
        collector.start_cruise("cruise-001")

        metrics = collector.update_cruise_metrics(
            cruise_id="cruise-001",
            coverage_rate=0.95,
            alarm_noise_reduction_rate=0.60,
        )

        assert metrics.coverage_rate == 0.95
        assert metrics.alarm_noise_reduction_rate == 0.60

    def test_record_alarm_processed(self, collector):
        """Test recording processed alarms."""
        collector.start_cruise("cruise-001")

        collector.record_alarm_processed("cruise-001")
        collector.record_alarm_processed("cruise-001")

        metrics = collector.get_cruise_metrics("cruise-001")
        assert metrics.total_alarms_processed == 2

    def test_record_fault_diagnosed(self, collector):
        """Test recording fault diagnoses."""
        collector.start_cruise("cruise-001")

        collector.record_fault_diagnosed("cruise-001", 30.0)
        collector.record_fault_diagnosed("cruise-001", 60.0)

        metrics = collector.get_cruise_metrics("cruise-001")
        assert metrics.total_faults_diagnosed == 2
        assert metrics.avg_locate_time_seconds == 45.0

    def test_record_ticket_generated(self, collector):
        """Test recording ticket generation."""
        collector.start_cruise("cruise-001")

        collector.record_ticket_generated("cruise-001")

        metrics = collector.get_cruise_metrics("cruise-001")
        assert metrics.total_tickets_generated == 1

    def test_record_disposal_executed(self, collector):
        """Test recording disposal execution."""
        collector.start_cruise("cruise-001")

        collector.record_disposal_executed("cruise-001")

        metrics = collector.get_cruise_metrics("cruise-001")
        assert metrics.total_disposals_executed == 1


class TestMetricsCollectorTimers:
    """Tests for timer functionality."""

    @pytest.fixture
    def collector(self):
        """Create a metrics collector."""
        return MetricsCollector()

    def test_start_and_stop_timer(self, collector):
        """Test starting and stopping a timer."""
        collector.start_timer("test_timer")
        time.sleep(0.01)  # Sleep 10ms
        elapsed = collector.stop_timer("test_timer")

        assert elapsed > 0
        assert elapsed < 1.0  # Should be less than 1 second

    def test_stop_nonexistent_timer(self, collector):
        """Test stopping a timer that doesn't exist."""
        elapsed = collector.stop_timer("nonexistent")
        assert elapsed == 0.0


class TestCollectMetricsDecorator:
    """Tests for collect_metrics decorator."""

    def test_sync_function_decorator(self):
        """Test decorator on sync function."""

        @collect_metrics("test.function")
        def test_func():
            return "result"

        result = test_func()

        assert result == "result"

    @pytest.mark.asyncio
    async def test_async_function_decorator(self):
        """Test decorator on async function."""

        @collect_metrics("test.async_function")
        async def test_func():
            return "async_result"

        result = await test_func()

        assert result == "async_result"

    @pytest.mark.asyncio
    async def test_decorator_records_metrics(self):
        """Test that decorator records metrics."""
        collector = MetricsCollector()

        # Import and set the global collector
        from metrics import collector as collector_module

        original = collector_module._global_collector
        collector_module._global_collector = collector

        try:

            @collect_metrics("test.recorded")
            async def test_func():
                return "result"

            await test_func()

            metrics = collector.get_tool_metrics("test.recorded")
            assert metrics is not None
            assert metrics.invocation_count == 1
        finally:
            collector_module._global_collector = original


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
