"""Scheduling Agent implementation.

This module implements a LangGraph-style agent for intelligent
scheduling and plan generation.
"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any, Optional

from config import AgentConfig, get_config
from agent.state_graph import (
    PlanState,
    PlanningPhase,
    ActionType,
    StateGraph,
    TaskInfo,
)
from agent.tools import (
    ToolRegistry,
    QueryTopologyTool,
    CheckConstraintsTool,
    EstimateRiskTool,
    TopologyQueryInput,
    ConstraintCheckInput,
    RiskEstimateInput,
)


logger = logging.getLogger(__name__)


class SchedulingAgent:
    """LangGraph-style scheduling agent.

    This agent orchestrates the plan generation process using a
    state graph to manage transitions and tool calling for
    information gathering and validation.

    Attributes:
        config: Agent configuration.
        state_graph: State transition graph.
        tool_registry: Registry of available tools.
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        tool_registry: Optional[ToolRegistry] = None
    ):
        """Initialize the scheduling agent.

        Args:
            config: Agent configuration. Uses global config if not provided.
            tool_registry: Tool registry. Creates default registry if not provided.
        """
        self.config = config or get_config().agent
        self.state_graph = StateGraph()
        self.tool_registry = tool_registry or self._create_default_registry()

        # Register action handlers
        self._register_handlers()

        logger.info(
            "SchedulingAgent initialized with max_iterations=%d",
            self.config.max_iterations
        )

    def _create_default_registry(self) -> ToolRegistry:
        """Create the default tool registry.

        Returns:
            ToolRegistry with standard tools registered.
        """
        config = get_config()
        registry = ToolRegistry()

        # Register tools
        registry.register(QueryTopologyTool(config.topology_service_url))
        registry.register(CheckConstraintsTool())
        registry.register(EstimateRiskTool(config.risk_check_service_url))

        return registry

    def _register_handlers(self) -> None:
        """Register action handlers with the state graph."""
        self.state_graph.register_handler(
            ActionType.QUERY_TOPOLOGY,
            self._handle_query_topology
        )
        self.state_graph.register_handler(
            ActionType.CHECK_CONSTRAINTS,
            self._handle_check_constraints
        )
        self.state_graph.register_handler(
            ActionType.ESTIMATE_RISK,
            self._handle_estimate_risk
        )
        self.state_graph.register_handler(
            ActionType.GENERATE_TASKS,
            self._handle_generate_tasks
        )
        self.state_graph.register_handler(
            ActionType.OPTIMIZE_SCHEDULE,
            self._handle_optimize_schedule
        )
        self.state_graph.register_handler(
            ActionType.VALIDATE_SEQUENCE,
            self._handle_validate_sequence
        )
        self.state_graph.register_handler(
            ActionType.COMPLETE,
            self._handle_complete
        )
        self.state_graph.register_handler(
            ActionType.ABORT,
            self._handle_abort
        )
        self.state_graph.register_handler(
            ActionType.REQUEST_APPROVAL,
            self._handle_request_approval
        )

    async def run(
        self,
        request_id: str,
        request_data: dict[str, Any]
    ) -> PlanState:
        """Run the scheduling agent to generate a plan.

        This is the main entry point for plan generation. The agent
        will iterate through the state graph until completion or
        max iterations is reached.

        Args:
            request_id: Unique identifier for this request.
            request_data: Scheduling request parameters.

        Returns:
            Final planning state with generated plan or errors.
        """
        # Initialize state
        state = PlanState(
            session_id=str(uuid.uuid4()),
            request_id=request_id,
            request_data=request_data,
            max_iterations=self.config.max_iterations
        )

        state.add_message(
            role="system",
            content="Starting scheduling plan generation",
            metadata={"request_id": request_id}
        )

        logger.info(
            "Starting scheduling agent for request %s, session %s",
            request_id,
            state.session_id
        )

        # Main agent loop
        while state.should_continue:
            state.increment_iteration()

            try:
                # Get next action based on current phase
                action = await self._select_next_action(state)

                if action is None:
                    state.add_error("No valid action found for current state")
                    state.set_phase(PlanningPhase.FAILED)
                    break

                logger.debug(
                    "Iteration %d: executing action %s in phase %s",
                    state.iteration,
                    action.value,
                    state.phase.value
                )

                # Execute the action
                state = await self.state_graph.execute_action(state, action)

                # Determine next phase
                condition = self._evaluate_condition(state)
                next_phase = self.state_graph.get_next_phase(
                    state, action, condition
                )

                if next_phase:
                    state.set_phase(next_phase)

            except Exception as e:
                logger.exception("Error in agent iteration %d", state.iteration)
                state.add_error(f"Iteration {state.iteration} error: {str(e)}")

                # Don't fail immediately on first error
                if state.iteration >= 3 and len(state.errors) >= 3:
                    state.set_phase(PlanningPhase.FAILED)
                    break

        logger.info(
            "Agent completed for request %s: phase=%s, tasks=%d, errors=%d",
            request_id,
            state.phase.value,
            len(state.tasks),
            len(state.errors)
        )

        return state

    async def _select_next_action(self, state: PlanState) -> Optional[ActionType]:
        """Select the next action based on current state.

        Args:
            state: Current planning state.

        Returns:
            Next action to execute, or None if no valid action.
        """
        # Evaluate current condition to help select appropriate action
        condition = self._evaluate_condition(state)

        # Get valid actions considering conditions
        valid_actions = self.state_graph.get_valid_actions_with_condition(
            state, condition
        )

        if not valid_actions:
            return None

        # Simple heuristic: prefer information gathering, then validation,
        # then generation actions
        priority_order = [
            ActionType.QUERY_TOPOLOGY,
            ActionType.CHECK_CONSTRAINTS,
            ActionType.ESTIMATE_RISK,
            ActionType.GENERATE_TASKS,
            ActionType.OPTIMIZE_SCHEDULE,
            ActionType.VALIDATE_SEQUENCE,
            ActionType.COMPLETE,
            ActionType.REQUEST_APPROVAL,
            ActionType.ABORT,
        ]

        for action in priority_order:
            if action in valid_actions:
                return action

        return valid_actions[0] if valid_actions else None

    def _evaluate_condition(self, state: PlanState) -> Optional[str]:
        """Evaluate conditions for state transitions.

        Args:
            state: Current planning state.

        Returns:
            Condition string if applicable, None otherwise.
        """
        # Evaluate based on current phase
        if state.phase == PlanningPhase.CONSTRAINT_CHECKING:
            # Check constraint satisfaction
            if state.constraint_results:
                is_valid = state.constraint_results.get("is_valid", True)
                if not is_valid:
                    return "constraints_violated"
                return "constraints_satisfied"

        elif state.phase == PlanningPhase.RISK_ASSESSMENT:
            # Check risk level
            if state.risk_assessment:
                level = state.risk_assessment.get("overall_risk_level", "low")
                if level in ["critical", "high"]:
                    return "risk_high"
                return "risk_acceptable"

        elif state.phase == PlanningPhase.VALIDATION:
            # Check validation results
            if len(state.tasks) > 0 and not state.has_errors:
                return "validation_passed"
            return "validation_failed"

        elif state.phase == PlanningPhase.APPROVAL:
            # Check approval status
            approval_status = state.metadata.get("approval_status", "pending")
            if approval_status == "approved":
                return "approved"
            elif approval_status == "rejected":
                return "rejected"

        return None

    async def _handle_query_topology(self, state: PlanState) -> PlanState:
        """Handle topology query action.

        Args:
            state: Current state.

        Returns:
            Updated state with topology data.
        """
        tool = self.tool_registry.get("query_topology")
        if not tool:
            state.add_error("Topology query tool not available")
            return state

        # Build query input from request data
        request = state.request_data
        input_data = TopologyQueryInput(
            equipment_ids=request.get("equipment_ids"),
            node_types=request.get("node_types"),
            region=request.get("region"),
            include_edges=True
        )

        result = await tool(input_data)

        if result.is_success and result.data:
            state.topology_data = result.data.model_dump()
            state.add_message(
                role="tool",
                content=f"Retrieved topology: {result.data.total_nodes} nodes, "
                       f"{result.data.total_edges} edges",
                metadata={"tool": "query_topology"}
            )
        else:
            state.add_error(f"Topology query failed: {result.error}")

        return state

    async def _handle_check_constraints(self, state: PlanState) -> PlanState:
        """Handle constraint checking action.

        Args:
            state: Current state.

        Returns:
            Updated state with constraint results.
        """
        tool = self.tool_registry.get("check_constraints")
        if not tool:
            state.add_error("Constraint check tool not available")
            return state

        request = state.request_data
        input_data = ConstraintCheckInput(
            task_ids=request.get("task_ids", [f"task-{state.request_id}"]),
            equipment_ids=request.get("equipment_ids", []),
            start_time=request.get("start_time"),
            end_time=request.get("end_time"),
            required_resources=request.get("resources", []),
            predecessor_tasks=request.get("predecessors", [])
        )

        result = await tool(input_data)

        if result.is_success and result.data:
            state.constraint_results = result.data.model_dump()
            state.add_message(
                role="tool",
                content=f"Constraint check: valid={result.data.is_valid}, "
                       f"violations={len(result.data.violations)}",
                metadata={"tool": "check_constraints"}
            )
        else:
            state.add_error(f"Constraint check failed: {result.error}")

        return state

    async def _handle_estimate_risk(self, state: PlanState) -> PlanState:
        """Handle risk estimation action.

        Args:
            state: Current state.

        Returns:
            Updated state with risk assessment.
        """
        tool = self.tool_registry.get("estimate_risk")
        if not tool:
            state.add_error("Risk estimation tool not available")
            return state

        request = state.request_data
        input_data = RiskEstimateInput(
            task_ids=request.get("task_ids", [f"task-{state.request_id}"]),
            equipment_ids=request.get("equipment_ids", []),
            operation_type=request.get("operation_type", "maintenance"),
            scheduled_time=request.get("start_time"),
            duration_hours=request.get("duration_hours", 2.0),
            weather_conditions=request.get("weather"),
            load_percentage=request.get("load_percentage", 50.0),
            crew_experience_level=request.get("crew_level", "intermediate")
        )

        result = await tool(input_data)

        if result.is_success and result.data:
            state.risk_assessment = result.data.model_dump()
            state.add_message(
                role="tool",
                content=f"Risk assessment: score={result.data.overall_risk_score}, "
                       f"level={result.data.overall_risk_level.value}",
                metadata={"tool": "estimate_risk"}
            )
        else:
            state.add_error(f"Risk estimation failed: {result.error}")

        return state

    async def _handle_generate_tasks(self, state: PlanState) -> PlanState:
        """Handle task generation action.

        Args:
            state: Current state.

        Returns:
            Updated state with generated tasks.
        """
        request = state.request_data

        # Generate tasks based on request
        # In production, this would use the LLM for intelligent task breakdown
        equipment_ids = request.get("equipment_ids", [])
        start_time = request.get("start_time", datetime.now())
        duration_hours = request.get("duration_hours", 2.0)

        # Create preparation task
        prep_task = TaskInfo(
            id=f"task-{state.request_id}-prep",
            name="Preparation and Safety Check",
            equipment_ids=equipment_ids,
            start_time=start_time,
            resources=["safety_equipment", "tools"],
            status="scheduled"
        )
        state.add_task(prep_task)

        # Create main work task
        work_task = TaskInfo(
            id=f"task-{state.request_id}-work",
            name=request.get("operation_type", "Maintenance").title(),
            equipment_ids=equipment_ids,
            start_time=start_time,
            resources=request.get("resources", []),
            predecessors=[prep_task.id],
            status="scheduled"
        )
        state.add_task(work_task)

        # Create verification task
        verify_task = TaskInfo(
            id=f"task-{state.request_id}-verify",
            name="Verification and Restoration",
            equipment_ids=equipment_ids,
            start_time=start_time,
            resources=["test_equipment"],
            predecessors=[work_task.id],
            status="scheduled"
        )
        state.add_task(verify_task)

        state.add_message(
            role="assistant",
            content=f"Generated {len(state.tasks)} tasks for the schedule",
            metadata={"task_count": len(state.tasks)}
        )

        return state

    async def _handle_optimize_schedule(self, state: PlanState) -> PlanState:
        """Handle schedule optimization action.

        Args:
            state: Current state.

        Returns:
            Updated state with optimization results.
        """
        # In production, this would call the optimizer
        # For now, mock optimization results
        state.optimization_result = {
            "status": "optimal",
            "objective_value": 0.85,
            "iterations": 5,
            "improvements": [
                "Reduced total duration by 15%",
                "Optimized resource allocation"
            ]
        }

        state.add_message(
            role="assistant",
            content="Schedule optimized successfully",
            metadata={"optimization_status": "optimal"}
        )

        return state

    async def _handle_validate_sequence(self, state: PlanState) -> PlanState:
        """Handle sequence validation action.

        Args:
            state: Current state.

        Returns:
            Updated state after validation.
        """
        # Validate task sequence
        task_ids = {t.id for t in state.tasks}
        validation_errors = []

        for task in state.tasks:
            for pred in task.predecessors:
                if pred not in task_ids:
                    validation_errors.append(
                        f"Task {task.id} has invalid predecessor: {pred}"
                    )

        if validation_errors:
            for error in validation_errors:
                state.add_error(error)
        else:
            state.add_message(
                role="assistant",
                content="Task sequence validated successfully"
            )

        return state

    async def _handle_complete(self, state: PlanState) -> PlanState:
        """Handle planning completion action.

        Args:
            state: Current state.

        Returns:
            Updated state marked as complete.
        """
        state.set_phase(PlanningPhase.COMPLETED)
        state.add_message(
            role="assistant",
            content=f"Planning completed with {len(state.tasks)} tasks"
        )
        return state

    async def _handle_abort(self, state: PlanState) -> PlanState:
        """Handle planning abort action.

        Args:
            state: Current state.

        Returns:
            Updated state marked as failed.
        """
        state.set_phase(PlanningPhase.FAILED)
        state.add_message(
            role="assistant",
            content="Planning aborted due to errors or violations"
        )
        return state

    async def _handle_request_approval(self, state: PlanState) -> PlanState:
        """Handle approval request action.

        Args:
            state: Current state.

        Returns:
            Updated state with approval request.
        """
        # In production, this would integrate with approval workflow
        state.metadata["requires_approval"] = True
        state.metadata["approval_status"] = "pending"
        state.add_message(
            role="assistant",
            content="High-risk plan requires management approval",
            metadata={"approval_required": True}
        )
        return state

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Get schemas for all registered tools.

        Returns:
            List of tool schemas for LLM function calling.
        """
        return self.tool_registry.get_all_schemas()
