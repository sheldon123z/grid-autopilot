"""Tool Executor for observable tool execution.

This module implements the ToolExecutor service that wraps tool invocations
with execution tracking, retry logic, and observability features.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, AsyncGenerator, Callable, Optional
from uuid import uuid4

from .models import (
    CardAction,
    CardData,
    CardType,
    ExecutionPlan,
    ExecutionStatus,
    ExecutionTrace,
    PlanStep,
    PlanStepStatus,
)

logger = logging.getLogger(__name__)


class ToolAdapter:
    """Base adapter for external tools.

    Provides a consistent interface for invoking different external tools.

    Attributes:
        name: Tool name.
        description: Tool description.
        timeout_seconds: Execution timeout.
    """

    def __init__(
        self,
        name: str,
        description: str,
        timeout_seconds: int = 60,
    ) -> None:
        """Initialize the tool adapter.

        Args:
            name: Tool name.
            description: Tool description.
            timeout_seconds: Execution timeout.
        """
        self.name = name
        self.description = description
        self.timeout_seconds = timeout_seconds

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute the tool.

        Args:
            input_data: Input parameters.

        Returns:
            Execution result.
        """
        raise NotImplementedError


class AlarmPlatformTool(ToolAdapter):
    """Tool adapter for alarm platform queries."""

    def __init__(self) -> None:
        super().__init__(
            name="query_alarm_platform",
            description="Query alarm platform for alarms",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query alarm platform."""
        # Simulated response - in production, call actual service
        await asyncio.sleep(0.5)  # Simulate network latency
        return {
            "alarms": [
                {
                    "alarm_id": f"ALM-{uuid4().hex[:6].upper()}",
                    "level": "warning",
                    "source": input_data.get("region", "Unknown"),
                    "message": "Voltage fluctuation detected",
                    "timestamp": datetime.utcnow().isoformat(),
                },
                {
                    "alarm_id": f"ALM-{uuid4().hex[:6].upper()}",
                    "level": "info",
                    "source": input_data.get("region", "Unknown"),
                    "message": "Routine maintenance reminder",
                    "timestamp": datetime.utcnow().isoformat(),
                },
            ],
            "total_count": 2,
            "query_time": datetime.utcnow().isoformat(),
        }


class TicketSystemTool(ToolAdapter):
    """Tool adapter for ticket system operations."""

    def __init__(self) -> None:
        super().__init__(
            name="query_ticket_system",
            description="Query or create tickets in ticket system",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query ticket system."""
        await asyncio.sleep(0.3)
        return {
            "tickets": [
                {
                    "ticket_id": f"TKT-{uuid4().hex[:6].upper()}",
                    "status": "open",
                    "priority": "medium",
                    "title": "Scheduled maintenance",
                    "created_at": datetime.utcnow().isoformat(),
                },
            ],
            "total_count": 1,
            "query_time": datetime.utcnow().isoformat(),
        }


class TimeSeriesDBTool(ToolAdapter):
    """Tool adapter for time series database queries."""

    def __init__(self) -> None:
        super().__init__(
            name="query_timeseries_db",
            description="Query time series database for metrics",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query time series database."""
        await asyncio.sleep(0.4)
        return {
            "metrics": [
                {
                    "metric": "voltage",
                    "unit": "kV",
                    "values": [110.2, 110.5, 110.1, 110.3],
                    "timestamps": [datetime.utcnow().isoformat() for _ in range(4)],
                },
            ],
            "query_time": datetime.utcnow().isoformat(),
        }


class AssetRegistryTool(ToolAdapter):
    """Tool adapter for asset registry queries."""

    def __init__(self) -> None:
        super().__init__(
            name="query_asset_registry",
            description="Query asset registry for equipment information",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query asset registry."""
        await asyncio.sleep(0.3)
        equipment_ids = input_data.get("equipment_ids", [])
        return {
            "equipment": [
                {
                    "id": eq_id if eq_id else f"EQ-{uuid4().hex[:6].upper()}",
                    "type": "transformer",
                    "status": "operational",
                    "location": "Substation A",
                    "last_maintenance": datetime.utcnow().isoformat(),
                }
                for eq_id in (equipment_ids or ["default"])
            ],
            "query_time": datetime.utcnow().isoformat(),
        }


class TopologyServiceTool(ToolAdapter):
    """Tool adapter for topology service queries."""

    def __init__(self) -> None:
        super().__init__(
            name="query_topology",
            description="Query topology service for network structure",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query topology service."""
        await asyncio.sleep(0.3)
        return {
            "nodes": [
                {"id": "BUS-001", "type": "busbar", "voltage": "110kV"},
                {"id": "T-001", "type": "transformer", "voltage": "110/35kV"},
            ],
            "edges": [
                {"from": "BUS-001", "to": "T-001", "type": "connection"},
            ],
            "query_time": datetime.utcnow().isoformat(),
        }


class LogServiceTool(ToolAdapter):
    """Tool adapter for log retrieval."""

    def __init__(self) -> None:
        super().__init__(
            name="query_logs",
            description="Query log service for system logs",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Query log service."""
        await asyncio.sleep(0.3)
        return {
            "logs": [
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": "INFO",
                    "message": "System normal operation",
                    "source": "scada",
                },
            ],
            "total_count": 1,
            "query_time": datetime.utcnow().isoformat(),
        }


class KnowledgeBaseTool(ToolAdapter):
    """Tool adapter for knowledge base Q&A."""

    def __init__(self) -> None:
        super().__init__(
            name="search_knowledge_base",
            description="Search knowledge base for relevant information",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Search knowledge base."""
        await asyncio.sleep(0.5)
        query = input_data.get("query", "")
        return {
            "results": [
                {
                    "title": "Transformer Maintenance Guide",
                    "content": "Regular maintenance includes oil testing...",
                    "relevance_score": 0.85,
                    "source": "maintenance_docs",
                },
            ],
            "query": query,
            "query_time": datetime.utcnow().isoformat(),
        }


class AnalyzeAlarmsTool(ToolAdapter):
    """Tool adapter for alarm analysis."""

    def __init__(self) -> None:
        super().__init__(
            name="analyze_alarms",
            description="Analyze alarm patterns and correlations",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Analyze alarms."""
        await asyncio.sleep(0.8)
        return {
            "analysis": {
                "total_alarms": 15,
                "critical": 2,
                "warning": 8,
                "info": 5,
                "clusters": [
                    {
                        "cluster_id": "C001",
                        "root_cause": "Voltage instability",
                        "alarm_count": 5,
                        "confidence": 0.82,
                    },
                ],
                "noise_rate": 0.15,
            },
            "analysis_time": datetime.utcnow().isoformat(),
        }


class DiagnoseFaultTool(ToolAdapter):
    """Tool adapter for fault diagnosis."""

    def __init__(self) -> None:
        super().__init__(
            name="diagnose_fault",
            description="Diagnose faults based on evidence",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Diagnose fault."""
        await asyncio.sleep(1.0)
        return {
            "diagnosis": {
                "fault_type": "overcurrent",
                "severity": "medium",
                "root_cause": "Load imbalance",
                "affected_equipment": ["T-001", "BUS-001"],
                "confidence": 0.78,
                "recommendations": [
                    "Check load distribution",
                    "Verify protection settings",
                ],
            },
            "diagnosis_time": datetime.utcnow().isoformat(),
        }


class AssessRiskTool(ToolAdapter):
    """Tool adapter for risk assessment."""

    def __init__(self) -> None:
        super().__init__(
            name="assess_risk",
            description="Assess operational risk",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Assess risk."""
        await asyncio.sleep(0.6)
        return {
            "risk_assessment": {
                "risk_level": "medium",
                "risk_score": 0.45,
                "factors": [
                    "Equipment age",
                    "Weather conditions",
                ],
                "mitigations": [
                    "Schedule during low-load period",
                    "Ensure backup paths available",
                ],
            },
            "assessment_time": datetime.utcnow().isoformat(),
        }


class GenerateTicketTool(ToolAdapter):
    """Tool adapter for ticket generation."""

    def __init__(self) -> None:
        super().__init__(
            name="generate_ticket",
            description="Generate work ticket",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Generate ticket."""
        await asyncio.sleep(0.5)
        return {
            "ticket": {
                "ticket_id": f"TKT-{uuid4().hex[:8].upper()}",
                "title": input_data.get("title", "Work Order"),
                "description": input_data.get("description", ""),
                "priority": input_data.get("priority", "medium"),
                "status": "draft",
                "equipment_ids": input_data.get("equipment_ids", []),
                "created_at": datetime.utcnow().isoformat(),
            },
            "generation_time": datetime.utcnow().isoformat(),
        }


class GenerateReportTool(ToolAdapter):
    """Tool adapter for report generation."""

    def __init__(self) -> None:
        super().__init__(
            name="generate_report",
            description="Generate comprehensive report",
        )

    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Generate report."""
        await asyncio.sleep(0.8)
        return {
            "report": {
                "report_id": f"RPT-{uuid4().hex[:8].upper()}",
                "title": input_data.get("title", "Cruise Report"),
                "summary": "System operating normally with minor issues identified.",
                "sections": [
                    {"title": "Overview", "content": "..."},
                    {"title": "Findings", "content": "..."},
                    {"title": "Recommendations", "content": "..."},
                ],
                "generated_at": datetime.utcnow().isoformat(),
            },
            "generation_time": datetime.utcnow().isoformat(),
        }


# Default tool registry
DEFAULT_TOOLS: dict[str, ToolAdapter] = {
    "query_alarm_platform": AlarmPlatformTool(),
    "query_ticket_system": TicketSystemTool(),
    "query_timeseries_db": TimeSeriesDBTool(),
    "query_asset_registry": AssetRegistryTool(),
    "query_topology": TopologyServiceTool(),
    "query_logs": LogServiceTool(),
    "search_knowledge_base": KnowledgeBaseTool(),
    "analyze_alarms": AnalyzeAlarmsTool(),
    "diagnose_fault": DiagnoseFaultTool(),
    "assess_risk": AssessRiskTool(),
    "generate_ticket": GenerateTicketTool(),
    "generate_report": GenerateReportTool(),
}


class ToolExecutor:
    """Executor for observable tool invocation.

    Wraps tool calls with execution tracking, retry logic,
    and real-time status updates via SSE.

    Attributes:
        tools: Registry of available tools.
        max_retries: Maximum retry attempts.
        retry_delay_seconds: Delay between retries.
    """

    def __init__(
        self,
        tools: Optional[dict[str, ToolAdapter]] = None,
        max_retries: int = 2,
        retry_delay_seconds: float = 1.0,
    ) -> None:
        """Initialize the ToolExecutor.

        Args:
            tools: Tool registry. Uses default if not provided.
            max_retries: Maximum retry attempts.
            retry_delay_seconds: Delay between retries.
        """
        self.tools = tools or DEFAULT_TOOLS
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._traces: list[ExecutionTrace] = []
        self._max_traces: int = 1000  # Prevent unbounded memory growth
        self._status_callbacks: list[Callable[[ExecutionTrace], None]] = []

    def register_tool(self, tool: ToolAdapter) -> None:
        """Register a tool.

        Args:
            tool: Tool adapter to register.
        """
        self.tools[tool.name] = tool

    def add_status_callback(
        self,
        callback: Callable[[ExecutionTrace], None],
    ) -> None:
        """Add a callback for status updates.

        Args:
            callback: Callback function.
        """
        self._status_callbacks.append(callback)

    async def execute_tool(
        self,
        tool_name: str,
        input_data: dict[str, Any],
        step_id: int = 0,
    ) -> ExecutionTrace:
        """Execute a single tool with tracking.

        Args:
            tool_name: Name of the tool to execute.
            input_data: Input parameters.
            step_id: Associated plan step ID.

        Returns:
            ExecutionTrace with result.
        """
        trace = ExecutionTrace(
            trace_id=f"TRACE-{uuid4().hex[:8].upper()}",
            step_id=step_id,
            tool_name=tool_name,
            input_data=input_data,
            status=ExecutionStatus.PENDING,
        )

        tool = self.tools.get(tool_name)
        if not tool:
            trace.status = ExecutionStatus.FAILURE
            trace.error_message = f"Tool not found: {tool_name}"
            trace.completed_at = datetime.utcnow()
            self._traces.append(trace)
            self._notify_status(trace)
            return trace

        # Execute with retries
        for attempt in range(self.max_retries + 1):
            trace.status = ExecutionStatus.RUNNING
            trace.started_at = datetime.utcnow()
            trace.retry_count = attempt
            self._notify_status(trace)

            try:
                result = await asyncio.wait_for(
                    tool.execute(input_data),
                    timeout=tool.timeout_seconds,
                )
                trace.status = ExecutionStatus.SUCCESS
                trace.output_data = result
                trace.completed_at = datetime.utcnow()
                trace.duration_ms = (trace.completed_at - trace.started_at).total_seconds() * 1000
                break

            except asyncio.TimeoutError:
                trace.status = ExecutionStatus.TIMEOUT
                trace.error_message = f"Execution timed out after {tool.timeout_seconds}s"
                if attempt < self.max_retries:
                    # Exponential backoff: 1s, 2s, 4s, ... (capped at 30s)
                    backoff = min(self.retry_delay_seconds * (2 ** attempt), 30.0)
                    logger.warning(
                        f"Tool {tool_name} timed out, retry {attempt + 1}/{self.max_retries} in {backoff}s"
                    )
                    await asyncio.sleep(backoff)
                else:
                    trace.completed_at = datetime.utcnow()

            except Exception as e:
                trace.status = ExecutionStatus.FAILURE
                trace.error_message = str(e)
                if attempt < self.max_retries:
                    # Exponential backoff: 1s, 2s, 4s, ... (capped at 30s)
                    backoff = min(self.retry_delay_seconds * (2 ** attempt), 30.0)
                    logger.warning(
                        f"Tool {tool_name} failed: {e}, retry {attempt + 1}/{self.max_retries} in {backoff}s"
                    )
                    await asyncio.sleep(backoff)
                else:
                    trace.completed_at = datetime.utcnow()

        self._traces.append(trace)
        # Prevent unbounded memory growth: evict oldest traces
        if len(self._traces) > self._max_traces:
            self._traces = self._traces[-self._max_traces:]
        self._notify_status(trace)
        return trace

    async def execute_step(
        self,
        step: PlanStep,
        context: Optional[dict[str, Any]] = None,
    ) -> tuple[PlanStep, list[ExecutionTrace]]:
        """Execute all tools for a plan step.

        Args:
            step: The plan step to execute.
            context: Optional execution context.

        Returns:
            Tuple of (updated step, execution traces).
        """
        logger.info(f"Executing step {step.step_id}: {step.title}")

        step.status = PlanStepStatus.IN_PROGRESS
        step.started_at = datetime.utcnow()
        traces = []

        input_data = context or {}

        all_success = True
        for tool_name in step.tools:
            trace = await self.execute_tool(
                tool_name,
                input_data,
                step.step_id,
            )
            traces.append(trace)

            # Add tool output to context for next tool
            if trace.output_data:
                input_data[tool_name] = trace.output_data

            if trace.status != ExecutionStatus.SUCCESS:
                all_success = False

        step.completed_at = datetime.utcnow()
        step.status = PlanStepStatus.COMPLETED if all_success else PlanStepStatus.FAILED
        step.result = {
            "traces": [t.trace_id for t in traces],
            "success": all_success,
            "data": input_data,
        }

        return step, traces

    async def execute_plan(
        self,
        plan: ExecutionPlan,
        context: Optional[dict[str, Any]] = None,
        pause_on_confirmation: bool = True,
    ) -> AsyncGenerator[tuple[PlanStep, list[ExecutionTrace]], None]:
        """Execute an entire plan, yielding after each step.

        Args:
            plan: The execution plan.
            context: Optional execution context.
            pause_on_confirmation: Whether to pause for confirmation steps.

        Yields:
            Tuple of (completed step, traces) after each step.
        """
        logger.info(f"Executing plan {plan.plan_id}")
        plan.status = "running"
        execution_context = dict(context or {})

        for step in plan.steps:
            plan.current_step = step.step_id

            # Check dependencies (d must be 1-indexed and within bounds)
            deps_met = all(
                plan.steps[d - 1].status == PlanStepStatus.COMPLETED
                for d in step.dependencies
                if 1 <= d <= len(plan.steps)
            )

            if not deps_met:
                logger.warning(f"Step {step.step_id} dependencies not met, marking failed")
                step.status = PlanStepStatus.FAILED
                continue

            # Handle confirmation steps
            if step.requires_confirmation and pause_on_confirmation:
                step.status = PlanStepStatus.WAITING_CONFIRMATION
                yield step, []
                # Caller should update step.status before continuing
                if step.status == PlanStepStatus.WAITING_CONFIRMATION:
                    continue

            # Skip if marked for skip
            if step.status == PlanStepStatus.SKIPPED:
                yield step, []
                continue

            # Execute the step
            updated_step, traces = await self.execute_step(step, execution_context)

            # Update context with results
            if updated_step.result:
                execution_context.update(updated_step.result.get("data", {}))

            yield updated_step, traces

            # Stop on failure
            if updated_step.status == PlanStepStatus.FAILED:
                logger.error(f"Step {step.step_id} failed, stopping plan execution")
                plan.status = "failed"
                break

        # Mark plan as complete if all steps done
        if all(s.status in [PlanStepStatus.COMPLETED, PlanStepStatus.SKIPPED] for s in plan.steps):
            plan.status = "completed"
        plan.updated_at = datetime.utcnow()

    def _notify_status(self, trace: ExecutionTrace) -> None:
        """Notify callbacks of status update.

        Args:
            trace: The execution trace.
        """
        for callback in self._status_callbacks:
            try:
                callback(trace)
            except Exception as e:
                logger.error(f"Status callback error: {e}")

    def get_traces(self) -> list[ExecutionTrace]:
        """Get all execution traces.

        Returns:
            List of all traces.
        """
        return self._traces

    def clear_traces(self) -> None:
        """Clear all execution traces."""
        self._traces = []

    def create_execution_card(
        self,
        traces: list[ExecutionTrace],
        step: Optional[PlanStep] = None,
    ) -> CardData:
        """Create a card for displaying execution status.

        Args:
            traces: List of execution traces.
            step: Optional associated plan step.

        Returns:
            CardData for rendering.
        """
        log_entries = []
        for trace in traces:
            entry = {
                "trace_id": trace.trace_id,
                "tool_name": trace.tool_name,
                "status": trace.status.value,
                "duration_ms": trace.duration_ms,
                "started_at": trace.started_at.isoformat() if trace.started_at else None,
            }
            if trace.error_message:
                entry["error"] = trace.error_message
            if trace.output_data:
                # Summarize output
                entry["output_summary"] = str(trace.output_data)[:200]
            log_entries.append(entry)

        content = {
            "logs": log_entries,
            "total_tools": len(traces),
            "successful": sum(1 for t in traces if t.status == ExecutionStatus.SUCCESS),
            "failed": sum(1 for t in traces if t.status == ExecutionStatus.FAILURE),
        }

        if step:
            content["step_id"] = step.step_id
            content["step_title"] = step.title

        return CardData(
            card_id=f"card-exec-{uuid4().hex[:8]}",
            card_type=CardType.EXECUTION_LOG,
            title="Execution Log",
            content=content,
            actions=[
                CardAction(
                    action_id="view_details",
                    label="View Details",
                    action_type="expand",
                ),
            ],
            expandable=True,
            expanded=False,
        )
