"""State Graph definitions for the scheduling agent.

This module defines the state machine and transitions for the
LangGraph-style scheduling agent.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Awaitable, Callable, Optional

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Types of actions the agent can take."""

    # Information gathering actions
    QUERY_TOPOLOGY = "query_topology"
    QUERY_EQUIPMENT = "query_equipment"
    QUERY_RESOURCES = "query_resources"
    QUERY_HISTORY = "query_history"

    # Validation actions
    CHECK_CONSTRAINTS = "check_constraints"
    VALIDATE_SEQUENCE = "validate_sequence"
    CHECK_CONFLICTS = "check_conflicts"

    # Risk assessment actions
    ESTIMATE_RISK = "estimate_risk"
    ANALYZE_IMPACT = "analyze_impact"

    # Planning actions
    GENERATE_TASKS = "generate_tasks"
    OPTIMIZE_SCHEDULE = "optimize_schedule"
    ALLOCATE_RESOURCES = "allocate_resources"

    # Communication actions
    REQUEST_APPROVAL = "request_approval"
    NOTIFY_STAKEHOLDERS = "notify_stakeholders"

    # Terminal actions
    COMPLETE = "complete"
    ABORT = "abort"
    ESCALATE = "escalate"


class PlanningPhase(str, Enum):
    """Phases of the planning process."""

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


class TaskInfo(BaseModel):
    """Information about a scheduled task.

    Attributes:
        id: Unique task identifier.
        name: Task name.
        equipment_ids: Equipment involved.
        start_time: Scheduled start time.
        end_time: Scheduled end time.
        resources: Required resources.
        predecessors: Predecessor task IDs.
        status: Current task status.
    """

    id: str = Field(description="Task ID")
    name: str = Field(description="Task name")
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="Equipment IDs"
    )
    start_time: Optional[datetime] = Field(
        default=None,
        description="Scheduled start"
    )
    end_time: Optional[datetime] = Field(
        default=None,
        description="Scheduled end"
    )
    resources: list[str] = Field(
        default_factory=list,
        description="Required resources"
    )
    predecessors: list[str] = Field(
        default_factory=list,
        description="Predecessor tasks"
    )
    status: str = Field(
        default="pending",
        description="Task status"
    )


class PlanState(BaseModel):
    """State of the planning process.

    This is the main state object passed through the agent's
    state graph during plan generation.

    Attributes:
        session_id: Unique session identifier.
        phase: Current planning phase.
        iteration: Current iteration number.
        max_iterations: Maximum allowed iterations.
        request_id: Original request identifier.
        request_data: Original scheduling request data.
        topology_data: Retrieved topology information.
        constraint_results: Results of constraint checks.
        risk_assessment: Risk assessment results.
        tasks: Generated tasks.
        optimization_result: Optimization output.
        messages: Agent conversation history.
        errors: List of errors encountered.
        metadata: Additional state metadata.
        created_at: State creation timestamp.
        updated_at: Last update timestamp.
    """

    # Session information
    session_id: str = Field(description="Session ID")
    phase: PlanningPhase = Field(
        default=PlanningPhase.INITIALIZATION,
        description="Current phase"
    )
    iteration: int = Field(default=0, description="Current iteration")
    max_iterations: int = Field(default=10, description="Max iterations")

    # Request data
    request_id: str = Field(default="", description="Request ID")
    request_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Original request"
    )

    # Gathered information
    topology_data: Optional[dict[str, Any]] = Field(
        default=None,
        description="Topology data"
    )
    constraint_results: Optional[dict[str, Any]] = Field(
        default=None,
        description="Constraint check results"
    )
    risk_assessment: Optional[dict[str, Any]] = Field(
        default=None,
        description="Risk assessment"
    )

    # Generated plan
    tasks: list[TaskInfo] = Field(
        default_factory=list,
        description="Generated tasks"
    )
    optimization_result: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optimization result"
    )

    # Agent state
    messages: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Conversation history"
    )
    pending_actions: list[ActionType] = Field(
        default_factory=list,
        description="Pending actions"
    )
    completed_actions: list[ActionType] = Field(
        default_factory=list,
        description="Completed actions"
    )

    # Error tracking
    errors: list[str] = Field(
        default_factory=list,
        description="Errors encountered"
    )

    # Metadata
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Creation time"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Last update time"
    )

    def increment_iteration(self) -> None:
        """Increment the iteration counter."""
        self.iteration += 1
        self.updated_at = datetime.now()

    def set_phase(self, phase: PlanningPhase) -> None:
        """Set the current planning phase.

        Args:
            phase: New planning phase.
        """
        self.phase = phase
        self.updated_at = datetime.now()

    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[dict[str, Any]] = None
    ) -> None:
        """Add a message to the conversation history.

        Args:
            role: Message role (system, user, assistant, tool).
            content: Message content.
            metadata: Optional metadata.
        """
        self.messages.append({
            "role": role,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        })
        self.updated_at = datetime.now()

    def add_error(self, error: str) -> None:
        """Add an error to the error list.

        Args:
            error: Error message.
        """
        self.errors.append(error)
        self.updated_at = datetime.now()

    def mark_action_complete(self, action: ActionType) -> None:
        """Mark an action as completed.

        Args:
            action: Action to mark complete.
        """
        if action in self.pending_actions:
            self.pending_actions.remove(action)
        if action not in self.completed_actions:
            self.completed_actions.append(action)
        self.updated_at = datetime.now()

    def add_task(self, task: TaskInfo) -> None:
        """Add a task to the plan.

        Args:
            task: Task to add.
        """
        self.tasks.append(task)
        self.updated_at = datetime.now()

    @property
    def is_complete(self) -> bool:
        """Check if planning is complete."""
        return self.phase in [PlanningPhase.COMPLETED, PlanningPhase.FAILED]

    @property
    def has_errors(self) -> bool:
        """Check if there are errors."""
        return len(self.errors) > 0

    @property
    def should_continue(self) -> bool:
        """Check if the agent should continue iterating."""
        return (
            not self.is_complete and
            self.iteration < self.max_iterations
        )


class StateTransition(BaseModel):
    """Defines a state transition in the graph.

    Attributes:
        from_phase: Source phase.
        to_phase: Target phase.
        action: Action that triggers this transition.
        condition: Optional condition for the transition.
        description: Human-readable description.
    """

    from_phase: PlanningPhase = Field(description="Source phase")
    to_phase: PlanningPhase = Field(description="Target phase")
    action: ActionType = Field(description="Triggering action")
    condition: Optional[str] = Field(
        default=None,
        description="Transition condition"
    )
    description: str = Field(default="", description="Description")


# Define standard state transitions
STANDARD_TRANSITIONS: list[StateTransition] = [
    StateTransition(
        from_phase=PlanningPhase.INITIALIZATION,
        to_phase=PlanningPhase.INFORMATION_GATHERING,
        action=ActionType.QUERY_TOPOLOGY,
        description="Start information gathering"
    ),
    StateTransition(
        from_phase=PlanningPhase.INFORMATION_GATHERING,
        to_phase=PlanningPhase.CONSTRAINT_CHECKING,
        action=ActionType.CHECK_CONSTRAINTS,
        description="Check scheduling constraints"
    ),
    StateTransition(
        from_phase=PlanningPhase.CONSTRAINT_CHECKING,
        to_phase=PlanningPhase.RISK_ASSESSMENT,
        action=ActionType.ESTIMATE_RISK,
        condition="constraints_satisfied",
        description="Assess operational risks"
    ),
    StateTransition(
        from_phase=PlanningPhase.CONSTRAINT_CHECKING,
        to_phase=PlanningPhase.FAILED,
        action=ActionType.ABORT,
        condition="constraints_violated",
        description="Abort due to constraint violations"
    ),
    StateTransition(
        from_phase=PlanningPhase.RISK_ASSESSMENT,
        to_phase=PlanningPhase.PLAN_GENERATION,
        action=ActionType.GENERATE_TASKS,
        condition="risk_acceptable",
        description="Generate scheduling tasks"
    ),
    StateTransition(
        from_phase=PlanningPhase.RISK_ASSESSMENT,
        to_phase=PlanningPhase.APPROVAL,
        action=ActionType.REQUEST_APPROVAL,
        condition="risk_high",
        description="Request approval for high-risk plan"
    ),
    StateTransition(
        from_phase=PlanningPhase.PLAN_GENERATION,
        to_phase=PlanningPhase.OPTIMIZATION,
        action=ActionType.OPTIMIZE_SCHEDULE,
        description="Optimize the generated schedule"
    ),
    StateTransition(
        from_phase=PlanningPhase.OPTIMIZATION,
        to_phase=PlanningPhase.VALIDATION,
        action=ActionType.VALIDATE_SEQUENCE,
        description="Validate the optimized plan"
    ),
    StateTransition(
        from_phase=PlanningPhase.VALIDATION,
        to_phase=PlanningPhase.COMPLETED,
        action=ActionType.COMPLETE,
        condition="validation_passed",
        description="Complete planning process"
    ),
    StateTransition(
        from_phase=PlanningPhase.VALIDATION,
        to_phase=PlanningPhase.PLAN_GENERATION,
        action=ActionType.GENERATE_TASKS,
        condition="validation_failed",
        description="Regenerate tasks after validation failure"
    ),
    StateTransition(
        from_phase=PlanningPhase.APPROVAL,
        to_phase=PlanningPhase.PLAN_GENERATION,
        action=ActionType.GENERATE_TASKS,
        condition="approved",
        description="Proceed with plan generation after approval"
    ),
    StateTransition(
        from_phase=PlanningPhase.APPROVAL,
        to_phase=PlanningPhase.FAILED,
        action=ActionType.ABORT,
        condition="rejected",
        description="Abort due to rejection"
    ),
]


class StateGraph:
    """State graph for managing agent transitions.

    This class manages the state machine that controls the
    scheduling agent's planning process.
    """

    def __init__(self, transitions: Optional[list[StateTransition]] = None):
        """Initialize the state graph.

        Args:
            transitions: List of valid transitions. Uses STANDARD_TRANSITIONS
                        if not provided.
        """
        self.transitions = transitions or STANDARD_TRANSITIONS
        self._transition_map = self._build_transition_map()
        self._handlers: dict[
            ActionType,
            Callable[[PlanState], Awaitable[PlanState]]
        ] = {}

    def _build_transition_map(
        self
    ) -> dict[PlanningPhase, list[StateTransition]]:
        """Build a map of transitions by source phase.

        Returns:
            Dictionary mapping phases to possible transitions.
        """
        transition_map: dict[PlanningPhase, list[StateTransition]] = {}
        for transition in self.transitions:
            if transition.from_phase not in transition_map:
                transition_map[transition.from_phase] = []
            transition_map[transition.from_phase].append(transition)
        return transition_map

    def get_valid_actions(self, state: PlanState) -> list[ActionType]:
        """Get valid actions for the current state.

        Args:
            state: Current planning state.

        Returns:
            List of valid action types.
        """
        transitions = self._transition_map.get(state.phase, [])
        return [t.action for t in transitions]

    def get_valid_actions_with_condition(
        self,
        state: PlanState,
        condition: Optional[str] = None
    ) -> list[ActionType]:
        """Get valid actions for the current state considering conditions.

        Only returns actions whose transitions either have no condition
        requirement or match the provided condition.

        Args:
            state: Current planning state.
            condition: Evaluated condition string.

        Returns:
            List of valid action types that match the condition.
        """
        transitions = self._transition_map.get(state.phase, [])
        valid_actions = []

        for transition in transitions:
            # Include actions with no condition requirement
            if transition.condition is None:
                valid_actions.append(transition.action)
            # Include actions whose condition matches
            elif transition.condition == condition:
                valid_actions.append(transition.action)

        return valid_actions

    def get_next_phase(
        self,
        state: PlanState,
        action: ActionType,
        condition: Optional[str] = None
    ) -> Optional[PlanningPhase]:
        """Get the next phase after an action.

        Args:
            state: Current state.
            action: Action being taken.
            condition: Optional condition to match.

        Returns:
            Next phase if transition is valid, None otherwise.
        """
        transitions = self._transition_map.get(state.phase, [])
        for transition in transitions:
            if transition.action == action:
                if transition.condition is None or \
                   transition.condition == condition:
                    return transition.to_phase
        return None

    def register_handler(
        self,
        action: ActionType,
        handler: Callable[[PlanState], Awaitable[PlanState]]
    ) -> None:
        """Register a handler for an action type.

        Args:
            action: Action type to handle.
            handler: Async function to handle the action.
        """
        self._handlers[action] = handler

    async def execute_action(
        self,
        state: PlanState,
        action: ActionType
    ) -> PlanState:
        """Execute an action and update state.

        Args:
            state: Current state.
            action: Action to execute.

        Returns:
            Updated state.

        Raises:
            ValueError: If no handler registered for action.
        """
        handler = self._handlers.get(action)
        if handler is None:
            raise ValueError(f"No handler registered for action: {action}")

        # Execute the handler
        new_state = await handler(state)

        # Mark action as complete
        new_state.mark_action_complete(action)

        return new_state

    def can_transition(
        self,
        state: PlanState,
        action: ActionType
    ) -> bool:
        """Check if a transition is valid.

        Args:
            state: Current state.
            action: Proposed action.

        Returns:
            True if transition is valid.
        """
        valid_actions = self.get_valid_actions(state)
        return action in valid_actions
