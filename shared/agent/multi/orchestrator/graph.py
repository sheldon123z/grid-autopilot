"""
Multi-Agent Orchestrator using LangGraph StateGraph.

Coordinates the flow between Planner, Executor, Critic, and Reviewer roles
using a state machine approach.
"""

import copy
import logging
import uuid
from datetime import datetime
from typing import Any, Callable, Optional, TypedDict

from pydantic import BaseModel, Field

from ..consensus.mechanism import ConsensusMechanism
from ..decomposition.strategy import TaskDecomposer
from ..roles.base import BaseRole, RoleContext, RoleOutput, RoleType
from ..roles.critic import CriticRole
from ..roles.executor import ExecutorRole
from ..roles.planner import PlannerRole
from ..roles.reviewer import ReviewerRole

logger = logging.getLogger(__name__)


class OrchestrationState(TypedDict, total=False):
    """State maintained throughout orchestration."""

    session_id: str
    task_id: str
    user_intent: str
    current_role: str
    previous_actions: list[dict[str, Any]]
    previous_results: list[dict[str, Any]]
    accumulated_context: dict[str, Any]
    remaining_goals: list[str]
    confidence_assessments: dict[str, float]
    iteration_count: int
    max_iterations: int
    should_terminate: bool
    final_output: Optional[dict[str, Any]]
    error: Optional[str]
    last_checkpoint_id: Optional[str]


class OrchestrationConfig(BaseModel):
    """Configuration for the multi-agent orchestrator."""

    max_iterations: int = Field(10, description="Maximum role transitions")
    timeout_seconds: float = Field(300.0, description="Total timeout for orchestration")
    enable_consensus: bool = Field(True, description="Enable consensus mechanism")
    enable_decomposition: bool = Field(True, description="Enable task decomposition")
    retry_on_failure: bool = Field(True, description="Retry failed roles")
    max_retries: int = Field(2, description="Maximum retries per role")
    enable_checkpoints: bool = Field(True, description="Enable state checkpointing")
    max_checkpoints: int = Field(50, description="Maximum checkpoints to retain")


class MultiAgentOrchestrator:
    """Orchestrates multi-agent collaboration using a state graph.

    This class coordinates the flow between different agent roles:
    1. Planner - Creates execution plans
    2. Executor - Executes the plan using tools
    3. Critic - Validates execution results
    4. Reviewer - Synthesizes final output

    The orchestration follows a state machine pattern where each role
    transitions to the next based on its output.
    """

    def __init__(
        self,
        config: Optional[OrchestrationConfig] = None,
        planner: Optional[PlannerRole] = None,
        executor: Optional[ExecutorRole] = None,
        critic: Optional[CriticRole] = None,
        reviewer: Optional[ReviewerRole] = None,
        consensus: Optional[ConsensusMechanism] = None,
        decomposer: Optional[TaskDecomposer] = None,
        tool_registry: Optional[dict[str, Callable]] = None,
    ):
        """Initialize the orchestrator.

        Args:
            config: Orchestration configuration
            planner: Custom planner role
            executor: Custom executor role
            critic: Custom critic role
            reviewer: Custom reviewer role
            consensus: Custom consensus mechanism
            decomposer: Custom task decomposer
            tool_registry: Dictionary of tools for execution
        """
        self.config = config or OrchestrationConfig()

        # Initialize roles
        self.roles: dict[RoleType, BaseRole] = {
            RoleType.PLANNER: planner or PlannerRole(),
            RoleType.EXECUTOR: executor or ExecutorRole(tool_registry=tool_registry),
            RoleType.CRITIC: critic or CriticRole(),
            RoleType.REVIEWER: reviewer or ReviewerRole(),
        }

        # Initialize support components
        self.consensus = consensus or (
            ConsensusMechanism() if self.config.enable_consensus else None
        )
        self.decomposer = decomposer or (
            TaskDecomposer() if self.config.enable_decomposition else None
        )

        # Build state graph
        self._graph = self._build_graph()
        self._checkpoints: dict[str, OrchestrationState] = {}
        self._checkpoint_order: list[str] = []

    def _build_graph(self) -> dict[RoleType, Callable]:
        """Build the state transition graph."""
        return {
            RoleType.PLANNER: self._execute_planner,
            RoleType.EXECUTOR: self._execute_executor,
            RoleType.CRITIC: self._execute_critic,
            RoleType.REVIEWER: self._execute_reviewer,
        }

    async def run(
        self,
        user_intent: str,
        context: Optional[dict[str, Any]] = None,
        session_id: Optional[str] = None,
    ) -> OrchestrationState:
        """Run the multi-agent orchestration.

        Args:
            user_intent: The user's request or task
            context: Optional initial context
            session_id: Optional session identifier

        Returns:
            Final orchestration state with results
        """
        # Initialize state
        state = self._initialize_state(user_intent, context, session_id)

        # Optionally decompose the task first
        if self.decomposer and self.config.enable_decomposition:
            decomposition = await self.decomposer.decompose(
                user_intent,
                context=context,
            )
            state["accumulated_context"]["decomposition"] = decomposition.model_dump()
            state["remaining_goals"] = [st.description for st in decomposition.subtasks]
        return await self._run_from_state(state)

    async def _run_from_state(self, state: OrchestrationState) -> OrchestrationState:
        """Run orchestration starting from a given state."""
        logger.info(f"Starting orchestration for task: {state['task_id']}")

        try:
            # Execute the state machine
            while not state.get("should_terminate", False):
                # Check iteration limit
                if state["iteration_count"] >= state["max_iterations"]:
                    logger.warning("Max iterations reached")
                    state["should_terminate"] = True
                    state["error"] = "Max iterations exceeded"
                    break

                # Get current role
                current_role_type = RoleType(state["current_role"])
                role_func = self._graph.get(current_role_type)

                if not role_func:
                    logger.error(f"Unknown role: {state['current_role']}")
                    state["should_terminate"] = True
                    state["error"] = f"Unknown role: {state['current_role']}"
                    break

                # Execute role
                state = await role_func(state)
                state["iteration_count"] += 1
                self._save_checkpoint(state)

            logger.info(f"Orchestration completed for task: {state['task_id']}")

        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
            state["should_terminate"] = True
            state["error"] = str(e)

        return state

    def _initialize_state(
        self,
        user_intent: str,
        context: Optional[dict[str, Any]],
        session_id: Optional[str],
    ) -> OrchestrationState:
        """Initialize orchestration state."""
        return OrchestrationState(
            session_id=session_id or f"session_{uuid.uuid4().hex[:8]}",
            task_id=f"task_{uuid.uuid4().hex[:8]}",
            user_intent=user_intent,
            current_role=RoleType.PLANNER.value,
            previous_actions=[],
            previous_results=[],
            accumulated_context=context or {},
            remaining_goals=[user_intent],
            confidence_assessments={},
            iteration_count=0,
            max_iterations=self.config.max_iterations,
            should_terminate=False,
            final_output=None,
            error=None,
        )

    def _state_to_context(self, state: OrchestrationState) -> RoleContext:
        """Convert orchestration state to role context."""
        return RoleContext(
            session_id=state["session_id"],
            task_id=state["task_id"],
            user_intent=state["user_intent"],
            previous_actions=state["previous_actions"],
            previous_results=state["previous_results"],
            accumulated_context=state["accumulated_context"],
            remaining_goals=state["remaining_goals"],
            confidence_assessments=state["confidence_assessments"],
        )

    def _update_state(
        self,
        state: OrchestrationState,
        output: RoleOutput,
    ) -> OrchestrationState:
        """Update state based on role output."""
        # Add actions and results
        for action in output.actions:
            state["previous_actions"].append(
                {
                    **action,
                    "role": output.role.value,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        for result in output.results:
            state["previous_results"].append(
                {
                    **result,
                    "role": output.role.value,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # Update accumulated context
        state["accumulated_context"].update(output.context_updates)

        # Update confidence
        state["confidence_assessments"][output.role.value] = output.confidence

        # Determine next role
        if output.should_terminate:
            state["should_terminate"] = True
            if output.results:
                state["final_output"] = output.results[-1] if output.results else None
        elif output.next_role:
            state["current_role"] = output.next_role.value
        else:
            # Default progression
            next_roles = {
                RoleType.PLANNER: RoleType.EXECUTOR,
                RoleType.EXECUTOR: RoleType.CRITIC,
                RoleType.CRITIC: RoleType.REVIEWER,
                RoleType.REVIEWER: None,  # Terminal
            }
            next_role = next_roles.get(output.role)
            if next_role:
                state["current_role"] = next_role.value
            else:
                state["should_terminate"] = True

        return state

    async def _execute_planner(self, state: OrchestrationState) -> OrchestrationState:
        """Execute the planner role."""
        planner = self.roles[RoleType.PLANNER]
        context = self._state_to_context(state)

        # Validate prerequisites
        valid, missing = await planner.validate_prerequisites(context)
        if not valid:
            logger.warning(f"Planner prerequisites not met: {missing}")

        # Execute planner
        output = await planner.execute(context)
        logger.info(f"Planner completed with confidence: {output.confidence}")

        return self._update_state(state, output)

    async def _execute_executor(self, state: OrchestrationState) -> OrchestrationState:
        """Execute the executor role."""
        executor = self.roles[RoleType.EXECUTOR]
        context = self._state_to_context(state)

        # Validate prerequisites
        valid, missing = await executor.validate_prerequisites(context)
        if not valid:
            logger.warning(f"Executor prerequisites not met: {missing}")
            # Could loop back to planner if plan is missing
            if "execution_plan" not in state["accumulated_context"]:
                state["current_role"] = RoleType.PLANNER.value
                return state

        # Execute executor
        output = await executor.execute(context)
        logger.info(f"Executor completed with confidence: {output.confidence}")

        return self._update_state(state, output)

    async def _execute_critic(self, state: OrchestrationState) -> OrchestrationState:
        """Execute the critic role."""
        critic = self.roles[RoleType.CRITIC]
        context = self._state_to_context(state)

        # Validate prerequisites
        valid, missing = await critic.validate_prerequisites(context)
        if not valid:
            logger.warning(f"Critic prerequisites not met: {missing}")

        # Execute critic
        output = await critic.execute(context)
        logger.info(f"Critic completed with confidence: {output.confidence}")

        # Check if retry is needed
        if state["accumulated_context"].get("requires_retry", False):
            retry_count = state["accumulated_context"].get("retry_count", 0)
            if retry_count < self.config.max_retries:
                state["accumulated_context"]["retry_count"] = retry_count + 1
                # Note: The critic output already sets next_role to PLANNER for retries

        return self._update_state(state, output)

    async def _execute_reviewer(self, state: OrchestrationState) -> OrchestrationState:
        """Execute the reviewer role."""
        reviewer = self.roles[RoleType.REVIEWER]
        context = self._state_to_context(state)

        # Validate prerequisites
        valid, missing = await reviewer.validate_prerequisites(context)
        if not valid:
            logger.warning(f"Reviewer prerequisites not met: {missing}")

        # Execute reviewer
        output = await reviewer.execute(context)
        logger.info(f"Reviewer completed with confidence: {output.confidence}")

        # Reviewer always terminates
        state = self._update_state(state, output)
        state["should_terminate"] = True
        state["final_output"] = state["accumulated_context"].get("final_output")

        return state

    def register_tool(self, name: str, func: Callable) -> None:
        """Register a tool with the executor.

        Args:
            name: Tool name
            func: Async callable function
        """
        executor = self.roles[RoleType.EXECUTOR]
        if isinstance(executor, ExecutorRole):
            executor.register_tool(name, func)

    def get_role(self, role_type: RoleType) -> BaseRole:
        """Get a specific role instance.

        Args:
            role_type: Type of role to get

        Returns:
            The role instance
        """
        return self.roles[role_type]

    async def get_execution_trace(
        self,
        state: OrchestrationState,
    ) -> list[dict[str, Any]]:
        """Get the execution trace from state.

        Args:
            state: Orchestration state

        Returns:
            List of trace entries
        """
        trace = []
        for action in state["previous_actions"]:
            trace.append(
                {
                    "type": "action",
                    "role": action.get("role"),
                    "action": action.get("type"),
                    "timestamp": action.get("timestamp"),
                }
            )
        return trace

    def _save_checkpoint(self, state: OrchestrationState) -> Optional[str]:
        """Save a checkpoint of the orchestration state."""
        if not self.config.enable_checkpoints:
            return None
        checkpoint_id = f"ckpt_{state['task_id']}_{state['iteration_count']}"
        self._checkpoints[checkpoint_id] = copy.deepcopy(state)
        self._checkpoint_order.append(checkpoint_id)

        if len(self._checkpoint_order) > self.config.max_checkpoints:
            oldest = self._checkpoint_order.pop(0)
            self._checkpoints.pop(oldest, None)

        state["last_checkpoint_id"] = checkpoint_id
        return checkpoint_id

    def list_checkpoints(self) -> list[str]:
        """List stored checkpoint IDs."""
        return list(self._checkpoint_order)

    def get_checkpoint(self, checkpoint_id: str) -> Optional[OrchestrationState]:
        """Retrieve a checkpoint by ID."""
        state = self._checkpoints.get(checkpoint_id)
        return copy.deepcopy(state) if state else None

    async def resume_from_checkpoint(self, checkpoint_id: str) -> OrchestrationState:
        """Resume orchestration from a saved checkpoint."""
        state = self.get_checkpoint(checkpoint_id)
        if not state:
            raise ValueError(f"Checkpoint not found: {checkpoint_id}")
        state["should_terminate"] = False
        return await self._run_from_state(state)

    def get_decision_replay(self, state: OrchestrationState) -> dict[str, Any]:
        """Construct a decision replay timeline from orchestration state."""
        timeline = []
        for action in state.get("previous_actions", []):
            timeline.append(
                {
                    "type": "action",
                    "role": action.get("role"),
                    "detail": action,
                    "timestamp": action.get("timestamp"),
                }
            )
        for result in state.get("previous_results", []):
            timeline.append(
                {
                    "type": "result",
                    "role": result.get("role"),
                    "detail": result,
                    "timestamp": result.get("timestamp"),
                }
            )

        timeline.sort(key=lambda item: item.get("timestamp") or "")

        return {
            "session_id": state.get("session_id"),
            "task_id": state.get("task_id"),
            "final_output": state.get("final_output"),
            "confidence_assessments": state.get("confidence_assessments", {}),
            "timeline": timeline,
            "context": state.get("accumulated_context", {}),
        }
