"""Grid Scheduling Agent for autonomous plan generation.

This module implements an intelligent scheduling agent that can:
- Analyze maintenance and operation requests
- Query topology and equipment information
- Check constraints and conflicts
- Assess operational risks
- Generate optimized schedules
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Callable, Awaitable
from pydantic import BaseModel, Field

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult
from shared.agent.tools import Tool, ToolRegistry, tool
from shared.agent.memory import ConversationMemory, WorkingMemory
from shared.agent.executor import ReActExecutor, ExecutorConfig, ToolCall


logger = logging.getLogger(__name__)


class SchedulingPhase(str, Enum):
    """Phases of the scheduling process."""

    INITIALIZATION = "initialization"
    INFORMATION_GATHERING = "information_gathering"
    CONSTRAINT_CHECKING = "constraint_checking"
    RISK_ASSESSMENT = "risk_assessment"
    PLAN_GENERATION = "plan_generation"
    OPTIMIZATION = "optimization"
    VALIDATION = "validation"
    APPROVAL = "approval"
    COMPLETED = "completed"
    FAILED = "failed"


class SchedulingTask(BaseModel):
    """A task in the schedule.

    Attributes:
        id: Task identifier.
        name: Task name.
        description: Task description.
        equipment_ids: Equipment involved.
        start_time: Scheduled start time.
        end_time: Scheduled end time.
        duration_minutes: Task duration.
        resources: Required resources.
        predecessors: Predecessor task IDs.
        status: Task status.
        priority: Task priority (1-10).
        metadata: Additional metadata.
    """

    id: str = Field(description="Task ID")
    name: str = Field(description="Task name")
    description: str = Field(default="", description="Task description")
    equipment_ids: list[str] = Field(default_factory=list)
    start_time: Optional[datetime] = Field(default=None)
    end_time: Optional[datetime] = Field(default=None)
    duration_minutes: int = Field(default=60)
    resources: list[str] = Field(default_factory=list)
    predecessors: list[str] = Field(default_factory=list)
    status: str = Field(default="pending")
    priority: int = Field(default=5, ge=1, le=10)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SchedulingState(AgentState):
    """State for scheduling agent.

    Extends AgentState with scheduling-specific fields.
    """

    phase: SchedulingPhase = Field(
        default=SchedulingPhase.INITIALIZATION,
        description="Current scheduling phase"
    )
    request_id: str = Field(default="", description="Request ID")
    request_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Original request"
    )
    topology_data: Optional[dict[str, Any]] = Field(
        default=None,
        description="Topology information"
    )
    constraint_results: Optional[dict[str, Any]] = Field(
        default=None,
        description="Constraint check results"
    )
    risk_assessment: Optional[dict[str, Any]] = Field(
        default=None,
        description="Risk assessment"
    )
    tasks: list[SchedulingTask] = Field(
        default_factory=list,
        description="Generated tasks"
    )
    optimization_result: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optimization result"
    )
    requires_approval: bool = Field(
        default=False,
        description="Whether approval is required"
    )

    def add_task(self, task: SchedulingTask) -> None:
        """Add a task to the schedule."""
        self.tasks.append(task)
        self.updated_at = datetime.now()

    def set_phase(self, phase: SchedulingPhase) -> None:
        """Set the scheduling phase."""
        self.phase = phase
        self.updated_at = datetime.now()


class GridSchedulingAgent(Agent[SchedulingState]):
    """Intelligent scheduling agent for power grid operations.

    This agent orchestrates the plan generation process using a
    state graph to manage transitions and tool calling for
    information gathering and validation.

    Example:
        agent = GridSchedulingAgent(
            name="scheduler",
            llm_fn=my_llm_function,
        )

        state = await agent.run(
            request_id="req-001",
            equipment_ids=["T1", "T2"],
            operation_type="maintenance",
            start_time=datetime.now(),
        )

        for task in state.tasks:
            print(f"{task.name}: {task.start_time}")
    """

    def __init__(
        self,
        name: str = "grid_scheduler",
        llm_fn: Optional[Callable[[list[dict]], Awaitable[str]]] = None,
        topology_service_url: str = "http://topology-service:8080",
        risk_service_url: str = "http://risk-service:8080",
        max_iterations: int = 15,
        **kwargs: Any
    ):
        """Initialize the scheduling agent.

        Args:
            name: Agent name.
            llm_fn: LLM function for reasoning.
            topology_service_url: Topology service URL.
            risk_service_url: Risk service URL.
            max_iterations: Maximum iterations.
            **kwargs: Additional arguments.
        """
        super().__init__(
            name=name,
            max_iterations=max_iterations,
            **kwargs
        )

        self._llm_fn = llm_fn
        self._topology_url = topology_service_url
        self._risk_url = risk_service_url

        # Initialize tools
        self._setup_tools()

        # Initialize executor
        self.registry = ToolRegistry()
        for tool in self._tools:
            self.registry.register(tool)

        self.executor = ReActExecutor(
            registry=self.registry,
            config=ExecutorConfig(
                max_iterations=max_iterations,
                tool_timeout_seconds=30.0,
            )
        )

        # Memory
        self.conversation_memory = ConversationMemory(max_messages=50)
        self.working_memory = WorkingMemory()

    def _setup_tools(self) -> None:
        """Set up available tools."""
        self._tools = [
            self._create_topology_tool(),
            self._create_constraint_tool(),
            self._create_risk_tool(),
            self._create_resource_tool(),
        ]

    def _create_topology_tool(self) -> Tool:
        """Create topology query tool."""
        @tool(
            name="query_topology",
            description="Query equipment topology and connections"
        )
        async def query_topology(
            equipment_ids: list[str],
            include_neighbors: bool = True,
        ) -> dict[str, Any]:
            """Query topology for given equipment."""
            # In production, this would call the topology service
            return {
                "equipment": equipment_ids,
                "connections": [],
                "voltage_levels": [],
            }

        return query_topology

    def _create_constraint_tool(self) -> Tool:
        """Create constraint checking tool."""
        @tool(
            name="check_constraints",
            description="Check scheduling constraints and conflicts"
        )
        async def check_constraints(
            task_ids: list[str],
            start_time: Optional[str] = None,
            end_time: Optional[str] = None,
        ) -> dict[str, Any]:
            """Check constraints for tasks."""
            return {
                "is_valid": True,
                "violations": [],
                "warnings": [],
            }

        return check_constraints

    def _create_risk_tool(self) -> Tool:
        """Create risk assessment tool."""
        @tool(
            name="assess_risk",
            description="Assess operational risk for maintenance work"
        )
        async def assess_risk(
            equipment_ids: list[str],
            operation_type: str,
            duration_hours: float = 2.0,
        ) -> dict[str, Any]:
            """Assess risk for operation."""
            return {
                "risk_level": "low",
                "risk_score": 0.2,
                "factors": [],
                "mitigations": [],
            }

        return assess_risk

    def _create_resource_tool(self) -> Tool:
        """Create resource query tool."""
        @tool(
            name="query_resources",
            description="Query available resources and personnel"
        )
        async def query_resources(
            resource_types: list[str],
            date: Optional[str] = None,
        ) -> dict[str, Any]:
            """Query available resources."""
            return {
                "available": True,
                "resources": [],
                "conflicts": [],
            }

        return query_resources

    def create_initial_state(self, **kwargs: Any) -> SchedulingState:
        """Create initial state for scheduling.

        Args:
            **kwargs: State initialization arguments.

        Returns:
            Initial SchedulingState.
        """
        return SchedulingState(
            request_id=kwargs.get("request_id", ""),
            request_data=kwargs,
            max_iterations=self.max_iterations,
        )

    async def step(self, state: SchedulingState) -> StepResult[SchedulingState]:
        """Execute a single step of the scheduling process.

        Args:
            state: Current state.

        Returns:
            Step result.
        """
        phase = state.phase

        if phase == SchedulingPhase.INITIALIZATION:
            # Move to information gathering
            state.set_phase(SchedulingPhase.INFORMATION_GATHERING)
            state.add_message("system", "Starting information gathering")

        elif phase == SchedulingPhase.INFORMATION_GATHERING:
            # Query topology
            await self._gather_information(state)
            state.set_phase(SchedulingPhase.CONSTRAINT_CHECKING)

        elif phase == SchedulingPhase.CONSTRAINT_CHECKING:
            # Check constraints
            await self._check_constraints(state)
            if state.constraint_results and state.constraint_results.get("is_valid"):
                state.set_phase(SchedulingPhase.RISK_ASSESSMENT)
            else:
                state.add_error("Constraint violations found")
                state.set_phase(SchedulingPhase.FAILED)

        elif phase == SchedulingPhase.RISK_ASSESSMENT:
            # Assess risks
            await self._assess_risks(state)
            risk_level = (
                state.risk_assessment.get("risk_level", "low")
                if state.risk_assessment else "low"
            )
            if risk_level in ["critical", "high"]:
                state.requires_approval = True
                state.set_phase(SchedulingPhase.APPROVAL)
            else:
                state.set_phase(SchedulingPhase.PLAN_GENERATION)

        elif phase == SchedulingPhase.PLAN_GENERATION:
            # Generate tasks
            await self._generate_tasks(state)
            state.set_phase(SchedulingPhase.OPTIMIZATION)

        elif phase == SchedulingPhase.OPTIMIZATION:
            # Optimize schedule
            await self._optimize_schedule(state)
            state.set_phase(SchedulingPhase.VALIDATION)

        elif phase == SchedulingPhase.VALIDATION:
            # Validate final schedule
            is_valid = await self._validate_schedule(state)
            if is_valid:
                state.set_phase(SchedulingPhase.COMPLETED)
            else:
                state.set_phase(SchedulingPhase.PLAN_GENERATION)

        elif phase == SchedulingPhase.APPROVAL:
            # Wait for approval (in practice, this would be async)
            state.add_message("system", "Awaiting management approval")
            # For now, auto-approve
            state.set_phase(SchedulingPhase.PLAN_GENERATION)

        elif phase in [SchedulingPhase.COMPLETED, SchedulingPhase.FAILED]:
            # Terminal states
            pass

        should_stop = state.phase in [
            SchedulingPhase.COMPLETED,
            SchedulingPhase.FAILED
        ]

        return StepResult(
            state=state,
            action_taken=f"Phase: {phase.value}",
            should_stop=should_stop,
        )

    async def _gather_information(self, state: SchedulingState) -> None:
        """Gather topology and equipment information."""
        equipment_ids = state.request_data.get("equipment_ids", [])

        result = await self.registry.execute(
            "query_topology",
            equipment_ids=equipment_ids,
            include_neighbors=True,
        )

        if result.is_success:
            state.topology_data = result.data
            state.add_message(
                "tool",
                f"Retrieved topology for {len(equipment_ids)} equipment"
            )
        else:
            state.add_error(f"Failed to query topology: {result.error}")

    async def _check_constraints(self, state: SchedulingState) -> None:
        """Check scheduling constraints."""
        result = await self.registry.execute(
            "check_constraints",
            task_ids=[state.request_id],
            start_time=state.request_data.get("start_time"),
            end_time=state.request_data.get("end_time"),
        )

        if result.is_success:
            state.constraint_results = result.data
            is_valid = result.data.get("is_valid", False)
            state.add_message(
                "tool",
                f"Constraint check: valid={is_valid}"
            )
        else:
            state.add_error(f"Constraint check failed: {result.error}")

    async def _assess_risks(self, state: SchedulingState) -> None:
        """Assess operational risks."""
        result = await self.registry.execute(
            "assess_risk",
            equipment_ids=state.request_data.get("equipment_ids", []),
            operation_type=state.request_data.get("operation_type", "maintenance"),
        )

        if result.is_success:
            state.risk_assessment = result.data
            risk_level = result.data.get("risk_level", "unknown")
            state.add_message(
                "tool",
                f"Risk assessment: level={risk_level}"
            )
        else:
            state.add_error(f"Risk assessment failed: {result.error}")

    async def _generate_tasks(self, state: SchedulingState) -> None:
        """Generate scheduling tasks."""
        request = state.request_data
        equipment_ids = request.get("equipment_ids", [])
        start_time = request.get("start_time", datetime.now())

        # Generate standard task sequence
        prep_task = SchedulingTask(
            id=f"{state.request_id}-prep",
            name="Preparation and Safety Check",
            description="Prepare equipment and conduct safety briefing",
            equipment_ids=equipment_ids,
            start_time=start_time,
            duration_minutes=30,
            resources=["safety_equipment", "tools"],
            priority=8,
        )
        state.add_task(prep_task)

        work_task = SchedulingTask(
            id=f"{state.request_id}-work",
            name=request.get("operation_type", "Maintenance").title(),
            description="Main operation task",
            equipment_ids=equipment_ids,
            start_time=start_time,
            duration_minutes=request.get("duration_minutes", 120),
            resources=request.get("resources", []),
            predecessors=[prep_task.id],
            priority=9,
        )
        state.add_task(work_task)

        verify_task = SchedulingTask(
            id=f"{state.request_id}-verify",
            name="Verification and Restoration",
            description="Verify work completion and restore normal operation",
            equipment_ids=equipment_ids,
            start_time=start_time,
            duration_minutes=30,
            resources=["test_equipment"],
            predecessors=[work_task.id],
            priority=8,
        )
        state.add_task(verify_task)

        state.add_message(
            "assistant",
            f"Generated {len(state.tasks)} tasks"
        )

    async def _optimize_schedule(self, state: SchedulingState) -> None:
        """Optimize the generated schedule."""
        # In production, this would call an optimization service
        state.optimization_result = {
            "status": "optimal",
            "objective_value": 0.85,
            "improvements": [
                "Reduced total duration by 10%",
                "Optimized resource allocation"
            ]
        }
        state.add_message("assistant", "Schedule optimized")

    async def _validate_schedule(self, state: SchedulingState) -> bool:
        """Validate the final schedule."""
        # Check task dependencies
        task_ids = {t.id for t in state.tasks}

        for task in state.tasks:
            for pred in task.predecessors:
                if pred not in task_ids:
                    state.add_error(f"Invalid predecessor: {pred}")
                    return False

        state.add_message("assistant", "Schedule validated successfully")
        return True

    def should_continue(self, state: SchedulingState) -> bool:
        """Check if agent should continue."""
        return (
            state.phase not in [SchedulingPhase.COMPLETED, SchedulingPhase.FAILED]
            and state.iteration < state.max_iterations
        )
