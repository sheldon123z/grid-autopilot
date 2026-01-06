"""
Phase Machine Builder for LangGraph

This module provides a simplified API for building phase-driven LangGraph
state machines. It is designed to support the common patterns found in
multi-phase agents like DiagnosisAgent, DecisionAgent, and SchedulingAgent.

Features:
- Declarative phase definition with automatic edge creation
- Support for linear flows, conditional branches, and loops
- Human-in-the-loop interrupt points
- Built-in error handling and phase transition logic
- Checkpointer integration for state persistence

Example:
    from enum import Enum
    from typing_extensions import TypedDict
    from langgraph.checkpoint.memory import InMemorySaver

    class DiagnosisPhase(str, Enum):
        INITIALIZATION = "initialization"
        ALARM_ANALYSIS = "alarm_analysis"
        COMPLETED = "completed"
        FAILED = "failed"

    class DiagnosisState(TypedDict):
        phase: DiagnosisPhase
        alarms: list
        result: dict

    async def init_handler(state):
        return {"phase": DiagnosisPhase.ALARM_ANALYSIS}

    async def analysis_handler(state):
        return {"result": {"analyzed": True}}

    builder = PhaseMachineBuilder(DiagnosisState, DiagnosisPhase)
    builder.set_entry_phase(DiagnosisPhase.INITIALIZATION)
    builder.add_phase(
        DiagnosisPhase.INITIALIZATION,
        init_handler,
        next_phase=DiagnosisPhase.ALARM_ANALYSIS
    )
    builder.add_phase(
        DiagnosisPhase.ALARM_ANALYSIS,
        analysis_handler,
        next_phase=DiagnosisPhase.COMPLETED
    )
    builder.add_terminal_phase(DiagnosisPhase.COMPLETED, completed_handler)
    builder.add_terminal_phase(DiagnosisPhase.FAILED, failed_handler)

    graph = builder.build(checkpointer=InMemorySaver())
"""

from __future__ import annotations

import logging
from datetime import datetime
from enum import Enum
from typing import (
    Any,
    Awaitable,
    Callable,
    Generic,
    Literal,
    Optional,
    Type,
    TypeVar,
    Union,
    cast,
)

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from typing_extensions import TypedDict

logger = logging.getLogger(__name__)

# Type variables for generic state and phase types
StateT = TypeVar("StateT", bound=TypedDict)
PhaseT = TypeVar("PhaseT", bound=Enum)

# Handler type aliases
PhaseHandler = Callable[[StateT], Union[dict[str, Any], Awaitable[dict[str, Any]]]]
ConditionFunc = Callable[[StateT], str]
LoopCondition = Callable[[StateT], bool]


class PhaseConfig(Generic[PhaseT]):
    """Configuration for a single phase in the state machine.

    Attributes:
        phase: The phase enum value.
        handler: The handler function for this phase.
        next_phase: The default next phase (for linear transitions).
        conditional: A function that returns the next phase based on state.
        is_terminal: Whether this is a terminal phase.
        is_interrupt: Whether this phase should interrupt for human input.
    """

    def __init__(
        self,
        phase: PhaseT,
        handler: PhaseHandler,
        next_phase: Optional[PhaseT] = None,
        conditional: Optional[ConditionFunc] = None,
        is_terminal: bool = False,
        is_interrupt: bool = False,
    ):
        self.phase = phase
        self.handler = handler
        self.next_phase = next_phase
        self.conditional = conditional
        self.is_terminal = is_terminal
        self.is_interrupt = is_interrupt


class LoopConfig(Generic[PhaseT]):
    """Configuration for a loop transition.

    Attributes:
        from_phase: The phase where the loop starts.
        to_phase: The phase to loop back to.
        condition: A function that returns True to continue looping.
        max_iterations: Maximum number of loop iterations (optional).
    """

    def __init__(
        self,
        from_phase: PhaseT,
        to_phase: PhaseT,
        condition: LoopCondition,
        max_iterations: Optional[int] = None,
    ):
        self.from_phase = from_phase
        self.to_phase = to_phase
        self.condition = condition
        self.max_iterations = max_iterations


class PhaseMachineBuilder(Generic[StateT, PhaseT]):
    """Builder for creating phase-driven LangGraph state machines.

    This class provides a fluent API for defining multi-phase agents
    with support for:
    - Linear phase transitions
    - Conditional branching
    - Loops with conditions
    - Human-in-the-loop interrupts
    - Terminal states
    - Checkpointing

    Type Parameters:
        StateT: The TypedDict state class for the graph.
        PhaseT: The Enum class defining valid phases.

    Example:
        builder = PhaseMachineBuilder(MyState, MyPhase)
        builder.set_entry_phase(MyPhase.INIT)
        builder.add_phase(MyPhase.INIT, init_handler, next_phase=MyPhase.PROCESS)
        builder.add_phase(
            MyPhase.PROCESS,
            process_handler,
            conditional=lambda s: MyPhase.SUCCESS if s["valid"] else MyPhase.RETRY
        )
        builder.add_loop(MyPhase.RETRY, MyPhase.PROCESS, lambda s: s["retries"] < 3)
        builder.add_terminal_phase(MyPhase.SUCCESS, success_handler)
        builder.add_interrupt(MyPhase.APPROVAL)

        graph = builder.build(checkpointer=PostgresSaver(...))
    """

    def __init__(
        self,
        state_class: Type[StateT],
        phase_enum: Type[PhaseT],
        phase_field: str = "phase",
    ):
        """Initialize the phase machine builder.

        Args:
            state_class: The TypedDict class defining the graph state.
            phase_enum: The Enum class defining valid phases.
            phase_field: The name of the state field that holds the current phase.
                        Defaults to "phase".
        """
        self._state_class = state_class
        self._phase_enum = phase_enum
        self._phase_field = phase_field
        self._phases: dict[PhaseT, PhaseConfig[PhaseT]] = {}
        self._loops: list[LoopConfig[PhaseT]] = []
        self._interrupts: set[PhaseT] = set()
        self._entry_phase: Optional[PhaseT] = None
        self._error_handler: Optional[PhaseHandler] = None
        self._error_phase: Optional[PhaseT] = None

    def set_entry_phase(self, phase: PhaseT) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Set the entry phase of the state machine.

        This is the phase that will be transitioned to from START.

        Args:
            phase: The initial phase.

        Returns:
            Self for method chaining.
        """
        self._entry_phase = phase
        return self

    def add_phase(
        self,
        phase: PhaseT,
        handler: PhaseHandler,
        next_phase: Optional[PhaseT] = None,
        conditional: Optional[ConditionFunc] = None,
    ) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Add a phase to the state machine.

        Args:
            phase: The phase enum value.
            handler: The handler function for this phase. Should accept state
                    and return a dict of state updates.
            next_phase: The default next phase for linear transitions.
                       Ignored if conditional is provided.
            conditional: A function that takes state and returns the next phase.
                        Takes precedence over next_phase.

        Returns:
            Self for method chaining.

        Raises:
            ValueError: If the phase is already registered.
        """
        if phase in self._phases:
            raise ValueError(f"Phase {phase} is already registered")

        self._phases[phase] = PhaseConfig(
            phase=phase,
            handler=handler,
            next_phase=next_phase,
            conditional=conditional,
        )
        return self

    def add_terminal_phase(
        self,
        phase: PhaseT,
        handler: PhaseHandler,
    ) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Add a terminal phase to the state machine.

        Terminal phases transition to END and complete the graph execution.

        Args:
            phase: The terminal phase enum value.
            handler: The handler function for this phase.

        Returns:
            Self for method chaining.
        """
        if phase in self._phases:
            raise ValueError(f"Phase {phase} is already registered")

        self._phases[phase] = PhaseConfig(
            phase=phase,
            handler=handler,
            is_terminal=True,
        )
        return self

    def add_loop(
        self,
        from_phase: PhaseT,
        to_phase: PhaseT,
        condition: LoopCondition,
        max_iterations: Optional[int] = None,
    ) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Add a loop transition between phases.

        Creates a conditional edge that loops back when the condition is True.

        Args:
            from_phase: The phase where the loop evaluation occurs.
            to_phase: The phase to loop back to.
            condition: A function that returns True to continue looping.
            max_iterations: Optional maximum number of loop iterations.

        Returns:
            Self for method chaining.
        """
        self._loops.append(
            LoopConfig(
                from_phase=from_phase,
                to_phase=to_phase,
                condition=condition,
                max_iterations=max_iterations,
            )
        )
        return self

    def add_interrupt(
        self,
        phase: PhaseT,
    ) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Mark a phase as an interrupt point for human-in-the-loop.

        When execution reaches this phase, it will pause and wait for
        human input before continuing. Requires a checkpointer to be
        configured when building the graph.

        Args:
            phase: The phase that should interrupt for human input.

        Returns:
            Self for method chaining.
        """
        self._interrupts.add(phase)
        return self

    def set_error_handler(
        self,
        handler: PhaseHandler,
        error_phase: Optional[PhaseT] = None,
    ) -> "PhaseMachineBuilder[StateT, PhaseT]":
        """Set a global error handler for the state machine.

        Args:
            handler: The error handler function.
            error_phase: Optional phase to transition to on error.

        Returns:
            Self for method chaining.
        """
        self._error_handler = handler
        self._error_phase = error_phase
        return self

    def _create_node_function(
        self,
        config: PhaseConfig[PhaseT],
    ) -> Callable[[StateT], dict[str, Any]]:
        """Create a wrapped node function for a phase.

        This wraps the user's handler with:
        - Timestamp updates
        - Error handling
        - Interrupt support
        - Phase transition logic

        Args:
            config: The phase configuration.

        Returns:
            A wrapped async function suitable for LangGraph nodes.
        """
        handler = config.handler
        phase = config.phase
        is_interrupt = phase in self._interrupts

        async def node_fn(state: StateT) -> dict[str, Any]:
            """Wrapped node function for phase execution."""
            try:
                # Handle interrupt if configured
                if is_interrupt:
                    # Pause execution for human input
                    human_input = interrupt(
                        f"Phase {phase.value if hasattr(phase, 'value') else phase} "
                        "requires human input"
                    )
                    # Store human input in state if provided
                    if human_input is not None:
                        state = cast(StateT, {**state, "_human_input": human_input})

                # Call the user's handler
                import asyncio

                if asyncio.iscoroutinefunction(handler):
                    result = await handler(state)
                else:
                    result = handler(state)

                # Add timestamp to result
                if isinstance(result, dict):
                    result["updated_at"] = datetime.now().isoformat()

                return result

            except Exception as e:
                logger.error(f"Error in phase {phase}: {e}")
                error_result: dict[str, Any] = {
                    "errors": [f"Error in phase {phase}: {str(e)}"],
                    "updated_at": datetime.now().isoformat(),
                }
                if self._error_phase:
                    error_result[self._phase_field] = self._error_phase
                return error_result

        # Set function name for debugging
        node_fn.__name__ = f"phase_{phase.value if hasattr(phase, 'value') else phase}"
        return node_fn

    def _get_phase_name(self, phase: PhaseT) -> str:
        """Get the string name for a phase.

        Args:
            phase: The phase enum value.

        Returns:
            The string name of the phase.
        """
        if hasattr(phase, "value"):
            return str(phase.value)
        return str(phase)

    def _create_routing_function(
        self,
        config: PhaseConfig[PhaseT],
        loops: list[LoopConfig[PhaseT]],
    ) -> Callable[[StateT], str]:
        """Create a routing function for conditional edges.

        Args:
            config: The phase configuration.
            loops: List of loop configurations that might apply.

        Returns:
            A function that returns the next node name based on state.
        """
        phase = config.phase
        next_phase = config.next_phase
        conditional = config.conditional
        is_terminal = config.is_terminal

        # Find any loops that start from this phase
        applicable_loops = [lp for lp in loops if lp.from_phase == phase]

        def router(state: StateT) -> str:
            """Route to the next phase based on state."""
            # Check for errors first
            errors = state.get("errors", [])
            if errors and self._error_phase:
                return self._get_phase_name(self._error_phase)

            # Check loop conditions
            for loop in applicable_loops:
                # Check max iterations if configured
                if loop.max_iterations is not None:
                    iteration = state.get("_loop_iteration", 0)
                    if iteration >= loop.max_iterations:
                        continue

                # Check loop condition
                if loop.condition(state):
                    return self._get_phase_name(loop.to_phase)

            # Check conditional routing
            if conditional:
                next_p = conditional(state)
                if isinstance(next_p, Enum):
                    return self._get_phase_name(next_p)
                return str(next_p)

            # Use default next phase
            if next_phase:
                return self._get_phase_name(next_phase)

            # Terminal phases go to END
            if is_terminal:
                return END

            # Fallback: stay in current phase (should not happen)
            logger.warning(f"No transition defined for phase {phase}")
            return END

        return router

    def build(
        self,
        checkpointer: Optional[Any] = None,
        interrupt_before: Optional[list[str]] = None,
        interrupt_after: Optional[list[str]] = None,
    ) -> Any:
        """Build and compile the LangGraph state machine.

        Args:
            checkpointer: Optional checkpointer for state persistence.
                         Required for interrupt/human-in-the-loop support.
            interrupt_before: Optional list of node names to interrupt before.
            interrupt_after: Optional list of node names to interrupt after.

        Returns:
            The compiled LangGraph StateGraph.

        Raises:
            ValueError: If no entry phase is set or no phases are defined.
        """
        if not self._phases:
            raise ValueError("No phases defined. Use add_phase() to add phases.")

        if not self._entry_phase:
            raise ValueError("No entry phase set. Use set_entry_phase() to set one.")

        # Create the state graph
        graph = StateGraph(self._state_class)

        # Add nodes for each phase
        for phase, config in self._phases.items():
            node_name = self._get_phase_name(phase)
            node_fn = self._create_node_function(config)
            graph.add_node(node_name, node_fn)

        # Add edge from START to entry phase
        entry_name = self._get_phase_name(self._entry_phase)
        graph.add_edge(START, entry_name)

        # Add edges based on phase configurations
        for phase, config in self._phases.items():
            phase_name = self._get_phase_name(phase)

            # Terminal phases go directly to END
            if config.is_terminal:
                graph.add_edge(phase_name, END)
                continue

            # Check if this phase has conditional routing or loops
            applicable_loops = [lp for lp in self._loops if lp.from_phase == phase]
            has_conditional = config.conditional is not None
            has_loops = len(applicable_loops) > 0

            if has_conditional or has_loops:
                # Use conditional edges
                router = self._create_routing_function(config, applicable_loops)

                # Build the path map for conditional edges
                path_map: dict[str, str] = {}

                # Add loop targets
                for loop in applicable_loops:
                    target_name = self._get_phase_name(loop.to_phase)
                    path_map[target_name] = target_name

                # Add next phase
                if config.next_phase:
                    next_name = self._get_phase_name(config.next_phase)
                    path_map[next_name] = next_name

                # If conditional, add all possible phase targets
                if has_conditional:
                    for p in self._phases:
                        p_name = self._get_phase_name(p)
                        path_map[p_name] = p_name
                    path_map[END] = END

                # Add error phase if configured
                if self._error_phase:
                    error_name = self._get_phase_name(self._error_phase)
                    path_map[error_name] = error_name

                graph.add_conditional_edges(phase_name, router, path_map)

            elif config.next_phase:
                # Simple linear transition
                next_name = self._get_phase_name(config.next_phase)
                graph.add_edge(phase_name, next_name)

            else:
                # No transition defined - go to END
                graph.add_edge(phase_name, END)

        # Build interrupt lists for human-in-the-loop
        interrupt_before_nodes = interrupt_before or []
        interrupt_after_nodes = interrupt_after or []

        # Add configured interrupt phases
        for phase in self._interrupts:
            phase_name = self._get_phase_name(phase)
            if phase_name not in interrupt_before_nodes:
                interrupt_before_nodes.append(phase_name)

        # Compile the graph
        compile_kwargs: dict[str, Any] = {}
        if checkpointer:
            compile_kwargs["checkpointer"] = checkpointer
        if interrupt_before_nodes:
            compile_kwargs["interrupt_before"] = interrupt_before_nodes
        if interrupt_after_nodes:
            compile_kwargs["interrupt_after"] = interrupt_after_nodes

        return graph.compile(**compile_kwargs)


# ============================================================================
# Helper Functions
# ============================================================================


def create_phase_condition(
    field: str,
    mapping: dict[Any, PhaseT],
    default: Optional[PhaseT] = None,
) -> ConditionFunc:
    """Create a condition function based on a state field value.

    This is a convenience function for creating routing based on
    a specific field in the state.

    Args:
        field: The state field to check.
        mapping: A dictionary mapping field values to phases.
        default: The default phase if no mapping matches.

    Returns:
        A condition function for use with add_phase().

    Example:
        condition = create_phase_condition(
            "risk_level",
            {
                "low": Phase.CONTINUE,
                "medium": Phase.REVIEW,
                "high": Phase.APPROVAL,
            },
            default=Phase.ERROR,
        )
        builder.add_phase(Phase.ASSESS, handler, conditional=condition)
    """

    def condition(state: StateT) -> PhaseT:
        value = state.get(field)
        if value in mapping:
            return mapping[value]
        if default is not None:
            return default
        raise ValueError(f"No mapping for {field}={value} and no default set")

    return condition


def create_error_condition(
    error_phase: PhaseT,
    success_phase: PhaseT,
    error_field: str = "errors",
) -> ConditionFunc:
    """Create a condition function that checks for errors.

    Args:
        error_phase: The phase to transition to if errors exist.
        success_phase: The phase to transition to if no errors.
        error_field: The state field that contains errors.

    Returns:
        A condition function for use with add_phase().

    Example:
        condition = create_error_condition(
            Phase.FAILED,
            Phase.NEXT_STEP,
        )
        builder.add_phase(Phase.VALIDATE, handler, conditional=condition)
    """

    def condition(state: StateT) -> PhaseT:
        errors = state.get(error_field, [])
        if errors:
            return error_phase
        return success_phase

    return condition


def create_retry_condition(
    retry_phase: PhaseT,
    success_phase: PhaseT,
    failure_phase: PhaseT,
    success_field: str,
    max_retries: int = 3,
    retry_count_field: str = "_retry_count",
) -> ConditionFunc:
    """Create a condition function for retry logic.

    Args:
        retry_phase: The phase to retry from.
        success_phase: The phase to go to on success.
        failure_phase: The phase to go to when max retries exceeded.
        success_field: The state field that indicates success.
        max_retries: Maximum number of retry attempts.
        retry_count_field: The state field for tracking retry count.

    Returns:
        A condition function for use with add_phase().
    """

    def condition(state: StateT) -> PhaseT:
        if state.get(success_field):
            return success_phase

        retry_count = state.get(retry_count_field, 0)
        if retry_count >= max_retries:
            return failure_phase

        return retry_phase

    return condition


def create_validation_condition(
    valid_phase: PhaseT,
    invalid_phase: PhaseT,
    validation_field: str = "is_valid",
) -> ConditionFunc:
    """Create a condition function for validation results.

    Args:
        valid_phase: The phase to go to if valid.
        invalid_phase: The phase to go to if invalid.
        validation_field: The state field containing validation result.

    Returns:
        A condition function for use with add_phase().
    """

    def condition(state: StateT) -> PhaseT:
        is_valid = state.get(validation_field, False)
        return valid_phase if is_valid else invalid_phase

    return condition


def create_approval_condition(
    approved_phase: PhaseT,
    rejected_phase: PhaseT,
    pending_phase: Optional[PhaseT] = None,
    approval_field: str = "approval_status",
) -> ConditionFunc:
    """Create a condition function for approval workflows.

    Args:
        approved_phase: The phase to go to if approved.
        rejected_phase: The phase to go to if rejected.
        pending_phase: Optional phase for pending status.
        approval_field: The state field containing approval status.

    Returns:
        A condition function for use with add_phase().
    """

    def condition(state: StateT) -> PhaseT:
        status = state.get(approval_field, "pending")
        if status == "approved":
            return approved_phase
        elif status == "rejected":
            return rejected_phase
        elif pending_phase and status == "pending":
            return pending_phase
        return rejected_phase

    return condition


# Type alias for commonly used configurations
PhaseMapping = dict[PhaseT, tuple[PhaseHandler, Optional[PhaseT]]]


def build_linear_graph(
    state_class: Type[StateT],
    phase_enum: Type[PhaseT],
    phases: list[tuple[PhaseT, PhaseHandler]],
    terminal_phases: Optional[list[tuple[PhaseT, PhaseHandler]]] = None,
    checkpointer: Optional[Any] = None,
) -> Any:
    """Build a simple linear phase graph.

    Convenience function for creating graphs with purely linear flow.

    Args:
        state_class: The TypedDict state class.
        phase_enum: The phase enum class.
        phases: List of (phase, handler) tuples in execution order.
        terminal_phases: Optional list of terminal (phase, handler) tuples.
        checkpointer: Optional checkpointer for persistence.

    Returns:
        The compiled LangGraph.

    Example:
        graph = build_linear_graph(
            MyState,
            MyPhase,
            phases=[
                (MyPhase.INIT, init_handler),
                (MyPhase.PROCESS, process_handler),
                (MyPhase.FINALIZE, finalize_handler),
            ],
            terminal_phases=[
                (MyPhase.COMPLETED, completed_handler),
            ],
        )
    """
    builder = PhaseMachineBuilder(state_class, phase_enum)

    # Set entry phase to first phase
    if phases:
        builder.set_entry_phase(phases[0][0])

    # Add phases with linear transitions
    for i, (phase, handler) in enumerate(phases):
        if i < len(phases) - 1:
            # Link to next phase
            next_phase = phases[i + 1][0]
            builder.add_phase(phase, handler, next_phase=next_phase)
        elif terminal_phases:
            # Last phase links to first terminal phase
            next_phase = terminal_phases[0][0]
            builder.add_phase(phase, handler, next_phase=next_phase)
        else:
            # No terminal phases, this becomes terminal
            builder.add_terminal_phase(phase, handler)

    # Add terminal phases
    if terminal_phases:
        for phase, handler in terminal_phases:
            builder.add_terminal_phase(phase, handler)

    return builder.build(checkpointer=checkpointer)
