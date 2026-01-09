"""
Tests for tool executor module.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import sys
sys.path.insert(0, '/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot')

from core.tool_executor import (
    ToolExecutor,
    ToolAdapter,
    AlarmPlatformTool,
    TicketSystemTool,
    TimeSeriesDBTool,
    AssetRegistryTool,
    TopologyServiceTool,
    LogServiceTool,
    KnowledgeBaseTool,
    AnalyzeAlarmsTool,
    DiagnoseFaultTool,
    AssessRiskTool,
    GenerateTicketTool,
    GenerateReportTool,
)
from core.models import (
    ExecutionStatus,
    ExecutionTrace,
    PlanStep,
    PlanStepPhase,
    PlanStepStatus,
    ExecutionPlan,
)


class TestToolAdapter:
    """Tests for ToolAdapter base class."""

    def test_tool_adapter_interface(self):
        """Test that ToolAdapter defines required interface."""
        adapter = ToolAdapter(name="test_tool", description="A test tool")

        assert adapter.name == "test_tool"
        assert adapter.description == "A test tool"
        assert adapter.timeout_seconds == 60  # Default

    def test_tool_adapter_custom_timeout(self):
        """Test tool adapter with custom timeout."""
        adapter = ToolAdapter(name="slow_tool", description="Slow tool", timeout_seconds=120)

        assert adapter.timeout_seconds == 120

    @pytest.mark.asyncio
    async def test_tool_adapter_execute_not_implemented(self):
        """Test that base execute method raises NotImplementedError."""
        adapter = ToolAdapter(name="test_tool", description="Test")

        with pytest.raises(NotImplementedError):
            await adapter.execute({})


class TestAlarmPlatformTool:
    """Tests for AlarmPlatformTool."""

    @pytest.fixture
    def tool(self):
        """Create an AlarmPlatformTool instance."""
        return AlarmPlatformTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "query_alarm_platform"
        assert len(tool.description) > 0

    @pytest.mark.asyncio
    async def test_execute_query_alarms(self, tool):
        """Test querying alarms."""
        result = await tool.execute(
            {"region": "region-A", "time_range_hours": 24}
        )

        assert result is not None
        assert "alarms" in result
        assert "total_count" in result
        assert isinstance(result["alarms"], list)


class TestTimeSeriesDBTool:
    """Tests for TimeSeriesDBTool."""

    @pytest.fixture
    def tool(self):
        """Create a TimeSeriesDBTool instance."""
        return TimeSeriesDBTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "query_timeseries_db"

    @pytest.mark.asyncio
    async def test_query_measurements(self, tool):
        """Test querying time series measurements."""
        result = await tool.execute(
            {"equipment_id": "TX-001", "metric": "temperature"}
        )

        assert result is not None
        assert "metrics" in result


class TestAssetRegistryTool:
    """Tests for AssetRegistryTool."""

    @pytest.fixture
    def tool(self):
        """Create an AssetRegistryTool instance."""
        return AssetRegistryTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "query_asset_registry"

    @pytest.mark.asyncio
    async def test_query_equipment(self, tool):
        """Test querying equipment."""
        result = await tool.execute(
            {"equipment_ids": ["TX-001", "TX-002"]}
        )

        assert result is not None
        assert "equipment" in result
        assert len(result["equipment"]) == 2


class TestToolExecutor:
    """Tests for ToolExecutor class."""

    @pytest.fixture
    def executor(self):
        """Create a ToolExecutor instance."""
        return ToolExecutor()

    def test_create_executor(self, executor):
        """Test creating a tool executor."""
        assert executor is not None
        assert len(executor.tools) > 0

    def test_get_available_tools(self, executor):
        """Test getting available tools."""
        tools = executor.tools

        assert len(tools) > 0
        assert "query_alarm_platform" in tools
        assert "query_timeseries_db" in tools
        assert "diagnose_fault" in tools
        assert "generate_report" in tools

    def test_register_custom_tool(self, executor):
        """Test registering a custom tool."""
        custom_tool = ToolAdapter(name="custom_tool", description="Custom")
        executor.register_tool(custom_tool)

        assert "custom_tool" in executor.tools

    @pytest.mark.asyncio
    async def test_execute_tool(self, executor):
        """Test executing a tool."""
        trace = await executor.execute_tool(
            tool_name="query_alarm_platform",
            input_data={"region": "region-A"},
            step_id=1,
        )

        assert trace is not None
        assert isinstance(trace, ExecutionTrace)
        assert trace.tool_name == "query_alarm_platform"
        assert trace.status == ExecutionStatus.SUCCESS

    @pytest.mark.asyncio
    async def test_execute_nonexistent_tool(self, executor):
        """Test executing a tool that doesn't exist."""
        trace = await executor.execute_tool(
            tool_name="nonexistent_tool",
            input_data={},
            step_id=1,
        )

        assert trace is not None
        assert trace.status == ExecutionStatus.FAILURE
        assert "not found" in trace.error_message.lower()

    @pytest.mark.asyncio
    async def test_execution_trace_timing(self, executor):
        """Test that execution trace captures timing."""
        trace = await executor.execute_tool(
            tool_name="query_alarm_platform",
            input_data={},
            step_id=1,
        )

        assert trace.duration_ms > 0
        assert trace.started_at is not None
        assert trace.completed_at is not None

    @pytest.mark.asyncio
    async def test_execute_step(self, executor):
        """Test executing a plan step."""
        step = PlanStep(
            step_id=1,
            phase=PlanStepPhase.DATA_FETCH,
            title="Fetch alarm data",
            tools=["query_alarm_platform"],
        )

        updated_step, traces = await executor.execute_step(step)

        assert updated_step.status == PlanStepStatus.COMPLETED
        assert len(traces) == 1
        assert traces[0].status == ExecutionStatus.SUCCESS

    @pytest.mark.asyncio
    async def test_execute_step_multiple_tools(self, executor):
        """Test executing a step with multiple tools."""
        step = PlanStep(
            step_id=1,
            phase=PlanStepPhase.DATA_FETCH,
            title="Gather data",
            tools=["query_alarm_platform", "query_asset_registry"],
        )

        updated_step, traces = await executor.execute_step(step)

        assert updated_step.status == PlanStepStatus.COMPLETED
        assert len(traces) == 2

    @pytest.mark.asyncio
    async def test_execute_step_with_failed_tool(self, executor):
        """Test executing a step with a failing tool."""
        step = PlanStep(
            step_id=1,
            phase=PlanStepPhase.DATA_FETCH,
            title="Fetch data",
            tools=["nonexistent_tool"],
        )

        updated_step, traces = await executor.execute_step(step)

        assert updated_step.status == PlanStepStatus.FAILED


class TestAnalyzeAlarmsTool:
    """Tests for AnalyzeAlarmsTool."""

    @pytest.fixture
    def tool(self):
        """Create an AnalyzeAlarmsTool instance."""
        return AnalyzeAlarmsTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "analyze_alarms"
        assert "analyze" in tool.description.lower() or "alarm" in tool.description.lower()

    @pytest.mark.asyncio
    async def test_analyze_alarms(self, tool):
        """Test alarm analysis."""
        result = await tool.execute(
            {"alarm_ids": ["A001", "A002", "A003"]}
        )

        assert result is not None
        assert "analysis" in result


class TestDiagnoseFaultTool:
    """Tests for DiagnoseFaultTool."""

    @pytest.fixture
    def tool(self):
        """Create a DiagnoseFaultTool instance."""
        return DiagnoseFaultTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "diagnose_fault"

    @pytest.mark.asyncio
    async def test_diagnose_fault(self, tool):
        """Test fault diagnosis."""
        result = await tool.execute(
            {"alarm_cluster_id": "C001"}
        )

        assert result is not None
        assert "diagnosis" in result


class TestAssessRiskTool:
    """Tests for AssessRiskTool."""

    @pytest.fixture
    def tool(self):
        """Create an AssessRiskTool instance."""
        return AssessRiskTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "assess_risk"

    @pytest.mark.asyncio
    async def test_assess_risk(self, tool):
        """Test risk assessment."""
        result = await tool.execute(
            {"diagnosis_id": "D001"}
        )

        assert result is not None
        assert "risk_assessment" in result


class TestGenerateTicketTool:
    """Tests for GenerateTicketTool."""

    @pytest.fixture
    def tool(self):
        """Create a GenerateTicketTool instance."""
        return GenerateTicketTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "generate_ticket"

    @pytest.mark.asyncio
    async def test_generate_ticket(self, tool):
        """Test ticket generation."""
        result = await tool.execute({
            "title": "Maintenance Work",
            "description": "Scheduled maintenance",
            "priority": "medium",
        })

        assert result is not None
        assert "ticket" in result
        assert "ticket_id" in result["ticket"]


class TestGenerateReportTool:
    """Tests for GenerateReportTool."""

    @pytest.fixture
    def tool(self):
        """Create a GenerateReportTool instance."""
        return GenerateReportTool()

    def test_tool_metadata(self, tool):
        """Test tool metadata."""
        assert tool.name == "generate_report"

    @pytest.mark.asyncio
    async def test_generate_report(self, tool):
        """Test report generation."""
        result = await tool.execute(
            {"title": "Cruise Report"}
        )

        assert result is not None
        assert "report" in result
        assert "report_id" in result["report"]


class TestExecutionStatus:
    """Tests for ExecutionStatus enum."""

    def test_execution_status_values(self):
        """Test execution status enum values."""
        assert ExecutionStatus.PENDING.value == "pending"
        assert ExecutionStatus.RUNNING.value == "running"
        assert ExecutionStatus.SUCCESS.value == "success"
        assert ExecutionStatus.FAILURE.value == "failure"
        assert ExecutionStatus.TIMEOUT.value == "timeout"
        assert ExecutionStatus.CANCELLED.value == "cancelled"


class TestToolExecutorCallbacks:
    """Tests for ToolExecutor callback functionality."""

    @pytest.fixture
    def executor(self):
        """Create a ToolExecutor instance."""
        return ToolExecutor()

    @pytest.mark.asyncio
    async def test_status_callback(self, executor):
        """Test that status callbacks are called."""
        callback_traces = []

        def callback(trace):
            callback_traces.append(trace)

        executor.add_status_callback(callback)

        await executor.execute_tool(
            tool_name="query_alarm_platform",
            input_data={},
            step_id=1,
        )

        # Callback should have been called at least twice (running, then success)
        assert len(callback_traces) >= 2

    def test_get_traces(self, executor):
        """Test getting execution traces."""
        traces = executor.get_traces()
        assert isinstance(traces, list)

    def test_clear_traces(self, executor):
        """Test clearing execution traces."""
        executor._traces = [MagicMock()]
        executor.clear_traces()
        assert len(executor._traces) == 0


class TestExecutionCardCreation:
    """Tests for execution card creation."""

    @pytest.fixture
    def executor(self):
        """Create a ToolExecutor instance."""
        return ToolExecutor()

    def test_create_execution_card(self, executor):
        """Test creating an execution card."""
        traces = [
            ExecutionTrace(
                trace_id="trace-001",
                step_id=1,
                tool_name="query_alarm_platform",
                status=ExecutionStatus.SUCCESS,
                duration_ms=150.0,
                started_at=datetime.utcnow(),
            )
        ]

        card = executor.create_execution_card(traces)

        assert card is not None
        assert card.card_id.startswith("card-exec-")
        assert "logs" in card.content
        assert card.content["total_tools"] == 1
        assert card.content["successful"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
