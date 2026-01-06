"""Base Agent classes for Grid AutoPilot.

This module provides the abstract base class for all agents with:
- Lifecycle management (run, step, reset)
- State management (AgentState)
- Tool integration interface
- LangGraph-style state graph support
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Generic, Optional, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    """Status of the agent execution."""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING_INPUT = "waiting_input"


class AgentState(BaseModel):
    """Base state class for agents.

    This is the core state object that flows through the agent's
    execution graph. Subclass this to add domain-specific state.

    Attributes:
        id: Unique state identifier.
        status: Current agent status.
        iteration: Current iteration number.
        max_iterations: Maximum allowed iterations.
        messages: Conversation/action history.
        context: Arbitrary context data.
        errors: List of errors encountered.
        metadata: Additional metadata.
        created_at: State creation timestamp.
        updated_at: Last update timestamp.
    """

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="Unique state identifier"
    )
    status: AgentStatus = Field(
        default=AgentStatus.IDLE,
        description="Current agent status"
    )
    iteration: int = Field(
        default=0,
        ge=0,
        description="Current iteration number"
    )
    max_iterations: int = Field(
        default=10,
        ge=1,
        description="Maximum allowed iterations"
    )
    messages: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Conversation/action history"
    )
    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Arbitrary context data"
    )
    errors: list[str] = Field(
        default_factory=list,
        description="List of errors encountered"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="State creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Last update timestamp"
    )

    def increment_iteration(self) -> None:
        """Increment the iteration counter and update timestamp."""
        self.iteration += 1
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

    def set_status(self, status: AgentStatus) -> None:
        """Set the agent status.

        Args:
            status: New agent status.
        """
        self.status = status
        self.updated_at = datetime.now()

    @property
    def is_complete(self) -> bool:
        """Check if execution is complete."""
        return self.status in [AgentStatus.COMPLETED, AgentStatus.FAILED]

    @property
    def has_errors(self) -> bool:
        """Check if there are errors."""
        return len(self.errors) > 0

    @property
    def should_continue(self) -> bool:
        """Check if the agent should continue iterating."""
        return (
            not self.is_complete and
            self.iteration < self.max_iterations and
            self.status == AgentStatus.RUNNING
        )


StateT = TypeVar("StateT", bound=AgentState)


class StepResult(BaseModel, Generic[StateT]):
    """Result of a single agent step.

    Attributes:
        state: Updated state after the step.
        action_taken: Description of action taken.
        observation: Observation from the action.
        should_stop: Whether the agent should stop.
        next_action: Optional hint for next action.
    """

    state: Any = Field(description="Updated state after the step")
    action_taken: Optional[str] = Field(
        default=None,
        description="Description of action taken"
    )
    observation: Optional[str] = Field(
        default=None,
        description="Observation from the action"
    )
    should_stop: bool = Field(
        default=False,
        description="Whether the agent should stop"
    )
    next_action: Optional[str] = Field(
        default=None,
        description="Optional hint for next action"
    )


class Agent(ABC, Generic[StateT]):
    """Abstract base class for all agents.

    An agent is a stateful entity that can:
    - Execute a series of steps to accomplish a goal
    - Use tools to interact with external systems
    - Maintain memory of past interactions
    - Make decisions based on observations

    Subclasses must implement:
    - step(): Execute a single step of agent logic
    - create_initial_state(): Create the initial state for a run

    Optionally override:
    - should_continue(): Custom continuation logic
    - on_step_complete(): Hook after each step
    - on_run_complete(): Hook after run completes
    - on_error(): Error handling hook

    Example:
        class MyAgent(Agent[MyState]):
            async def step(self, state: MyState) -> StepResult[MyState]:
                # Your agent logic here
                return StepResult(state=state)

            def create_initial_state(self, **kwargs) -> MyState:
                return MyState(**kwargs)

        agent = MyAgent(name="my_agent")
        result = await agent.run(goal="Do something")
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        max_iterations: int = 10,
        tools: Optional[list[Any]] = None,
        memory: Optional[Any] = None,
    ):
        """Initialize the agent.

        Args:
            name: Agent name.
            description: Agent description.
            max_iterations: Maximum iterations per run.
            tools: List of tools available to the agent.
            memory: Memory instance for the agent.
        """
        self.name = name
        self.description = description
        self.max_iterations = max_iterations
        self._tools = tools or []
        self._memory = memory
        self._current_state: Optional[StateT] = None
        self._run_id: Optional[str] = None

    @property
    def tools(self) -> list[Any]:
        """Get the list of available tools."""
        return self._tools

    @property
    def memory(self) -> Optional[Any]:
        """Get the memory instance."""
        return self._memory

    @property
    def current_state(self) -> Optional[StateT]:
        """Get the current state."""
        return self._current_state

    @abstractmethod
    async def step(self, state: StateT) -> StepResult[StateT]:
        """Execute a single step of agent logic.

        This is the core method that subclasses must implement.
        It should:
        1. Analyze the current state
        2. Decide on an action
        3. Execute the action (possibly using tools)
        4. Return the updated state and observations

        Args:
            state: Current agent state.

        Returns:
            StepResult containing the updated state and observations.
        """
        pass

    @abstractmethod
    def create_initial_state(self, **kwargs: Any) -> StateT:
        """Create the initial state for a run.

        Args:
            **kwargs: Arguments to initialize the state.

        Returns:
            Initial state instance.
        """
        pass

    async def run(
        self,
        initial_state: Optional[StateT] = None,
        **kwargs: Any
    ) -> StateT:
        """Run the agent until completion.

        This is the main entry point for agent execution.
        It will call step() repeatedly until:
        - should_continue() returns False
        - max_iterations is reached
        - An unrecoverable error occurs

        Args:
            initial_state: Optional initial state. If not provided,
                          create_initial_state() will be called.
            **kwargs: Arguments passed to create_initial_state().

        Returns:
            Final state after execution.
        """
        # Initialize state
        if initial_state is not None:
            state = initial_state
        else:
            state = self.create_initial_state(**kwargs)

        self._current_state = state
        self._run_id = str(uuid4())

        # Set status to running
        state.set_status(AgentStatus.RUNNING)
        state.max_iterations = self.max_iterations

        # Main execution loop
        while self.should_continue(state):
            state.increment_iteration()

            try:
                # Execute step
                result = await self.step(state)
                state = result.state
                self._current_state = state

                # Hook for step completion
                await self.on_step_complete(state, result)

                # Check if we should stop
                if result.should_stop:
                    if not state.has_errors:
                        state.set_status(AgentStatus.COMPLETED)
                    else:
                        state.set_status(AgentStatus.FAILED)
                    break

            except Exception as e:
                # Handle error
                error_handled = await self.on_error(state, e)
                if not error_handled:
                    state.add_error(f"Unhandled error: {str(e)}")
                    state.set_status(AgentStatus.FAILED)
                    break

        # Mark as complete if we exited due to iteration limit
        if state.status == AgentStatus.RUNNING:
            if state.iteration >= state.max_iterations:
                state.add_error("Maximum iterations reached")
                state.set_status(AgentStatus.FAILED)
            else:
                state.set_status(AgentStatus.COMPLETED)

        # Hook for run completion
        await self.on_run_complete(state)

        return state

    def should_continue(self, state: StateT) -> bool:
        """Determine if the agent should continue iterating.

        Override this method to customize continuation logic.

        Args:
            state: Current state.

        Returns:
            True if the agent should continue.
        """
        return state.should_continue

    async def on_step_complete(
        self,
        state: StateT,
        result: StepResult[StateT]
    ) -> None:
        """Hook called after each step completes.

        Override this to add logging, metrics, or other side effects.

        Args:
            state: Current state.
            result: Result of the step.
        """
        pass

    async def on_run_complete(self, state: StateT) -> None:
        """Hook called when the run completes.

        Override this to add cleanup, logging, or other side effects.

        Args:
            state: Final state.
        """
        pass

    async def on_error(self, state: StateT, error: Exception) -> bool:
        """Hook called when an error occurs.

        Override this to add custom error handling logic.

        Args:
            state: Current state.
            error: The exception that occurred.

        Returns:
            True if the error was handled and execution should continue,
            False to stop execution.
        """
        state.add_error(str(error))
        return False

    def reset(self) -> None:
        """Reset the agent state.

        Call this between runs to clear internal state.
        """
        self._current_state = None
        self._run_id = None

    def get_tool(self, name: str) -> Optional[Any]:
        """Get a tool by name.

        Args:
            name: Tool name.

        Returns:
            Tool instance if found, None otherwise.
        """
        for tool in self._tools:
            if hasattr(tool, "name") and tool.name == name:
                return tool
        return None

    def add_tool(self, tool: Any) -> None:
        """Add a tool to the agent.

        Args:
            tool: Tool instance to add.
        """
        self._tools.append(tool)

    def remove_tool(self, name: str) -> bool:
        """Remove a tool by name.

        Args:
            name: Tool name.

        Returns:
            True if tool was removed, False if not found.
        """
        for i, tool in enumerate(self._tools):
            if hasattr(tool, "name") and tool.name == name:
                del self._tools[i]
                return True
        return False

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Get schemas for all registered tools.

        Returns:
            List of tool schemas for LLM function calling.
        """
        schemas = []
        for tool in self._tools:
            if hasattr(tool, "get_schema"):
                schemas.append(tool.get_schema())
        return schemas
