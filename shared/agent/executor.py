"""ReAct Executor for Grid AutoPilot agents.

This module provides the ReAct (Reasoning + Acting) execution loop
for agent tool calling and reasoning.
"""

import asyncio
import json
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Callable, Awaitable

from pydantic import BaseModel, Field

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult
from shared.agent.tools.base import Tool, ToolResult, ToolInput
from shared.agent.tools.registry import ToolRegistry
from shared.agent.memory.conversation import ConversationMemory, MessageRole


logger = logging.getLogger(__name__)


class ExecutionPhase(str, Enum):
    """Phase of the ReAct execution loop."""

    THINK = "think"
    ACT = "act"
    OBSERVE = "observe"
    REFLECT = "reflect"


class ExecutorConfig(BaseModel):
    """Configuration for the ReAct executor.

    Attributes:
        max_iterations: Maximum execution iterations.
        max_tool_calls_per_step: Maximum tool calls per step.
        timeout_seconds: Timeout for the entire execution.
        tool_timeout_seconds: Timeout for individual tool calls.
        retry_on_failure: Whether to retry failed tool calls.
        max_retries: Maximum retries for failed tools.
        require_final_answer: Whether to require explicit final answer.
        verbose: Whether to log verbose output.
    """

    max_iterations: int = Field(default=10, ge=1)
    max_tool_calls_per_step: int = Field(default=5, ge=1)
    timeout_seconds: float = Field(default=300.0, ge=1.0)
    tool_timeout_seconds: float = Field(default=30.0, ge=1.0)
    retry_on_failure: bool = Field(default=True)
    max_retries: int = Field(default=2, ge=0)
    require_final_answer: bool = Field(default=True)
    verbose: bool = Field(default=False)


class ToolCall(BaseModel):
    """A tool call made by the agent.

    Attributes:
        id: Unique call ID.
        name: Tool name.
        arguments: Tool arguments.
        result: Tool result (after execution).
        error: Error message (if failed).
        execution_time_ms: Execution time.
    """

    id: str = Field(description="Call ID")
    name: str = Field(description="Tool name")
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: Optional[Any] = Field(default=None)
    error: Optional[str] = Field(default=None)
    execution_time_ms: float = Field(default=0.0)

    @property
    def is_success(self) -> bool:
        """Check if the call was successful."""
        return self.error is None


class ExecutionResult(BaseModel):
    """Result of a ReAct execution.

    Attributes:
        success: Whether execution completed successfully.
        final_answer: The final answer from the agent.
        iterations: Number of iterations taken.
        tool_calls: All tool calls made.
        messages: Conversation history.
        total_time_ms: Total execution time.
        error: Error message if failed.
        metadata: Additional metadata.
    """

    success: bool = Field(description="Whether execution succeeded")
    final_answer: Optional[str] = Field(default=None)
    iterations: int = Field(default=0)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    messages: list[dict[str, Any]] = Field(default_factory=list)
    total_time_ms: float = Field(default=0.0)
    error: Optional[str] = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReActState(AgentState):
    """State for ReAct execution.

    Extends AgentState with ReAct-specific fields.
    """

    phase: ExecutionPhase = Field(
        default=ExecutionPhase.THINK,
        description="Current execution phase"
    )
    thought: Optional[str] = Field(
        default=None,
        description="Current thought/reasoning"
    )
    pending_tool_calls: list[ToolCall] = Field(
        default_factory=list,
        description="Pending tool calls"
    )
    completed_tool_calls: list[ToolCall] = Field(
        default_factory=list,
        description="Completed tool calls"
    )
    observations: list[str] = Field(
        default_factory=list,
        description="Observations from tool calls"
    )
    final_answer: Optional[str] = Field(
        default=None,
        description="Final answer"
    )


class ReActExecutor:
    """ReAct (Reasoning + Acting) execution engine.

    Implements the ReAct loop:
    1. THINK: Analyze the current state and decide what to do
    2. ACT: Execute tool calls
    3. OBSERVE: Process tool results
    4. REFLECT: Determine if goal is achieved or continue

    The executor manages:
    - Tool execution with timeouts and retries
    - Conversation history
    - Error handling and recovery
    - Execution limits and safety

    Example:
        executor = ReActExecutor(
            registry=tool_registry,
            config=ExecutorConfig(max_iterations=10)
        )

        result = await executor.execute(
            goal="Find information about X",
            think_fn=my_think_function,
            reflect_fn=my_reflect_function,
        )
    """

    def __init__(
        self,
        registry: Optional[ToolRegistry] = None,
        config: Optional[ExecutorConfig] = None,
        memory: Optional[ConversationMemory] = None,
    ):
        """Initialize the executor.

        Args:
            registry: Tool registry.
            config: Executor configuration.
            memory: Conversation memory.
        """
        self.registry = registry or ToolRegistry()
        self.config = config or ExecutorConfig()
        self.memory = memory or ConversationMemory()

    async def execute(
        self,
        goal: str,
        think_fn: Callable[[ReActState], Awaitable[tuple[str, list[ToolCall]]]],
        reflect_fn: Optional[Callable[[ReActState], Awaitable[tuple[bool, Optional[str]]]]] = None,
        initial_context: Optional[dict[str, Any]] = None,
    ) -> ExecutionResult:
        """Execute the ReAct loop.

        Args:
            goal: The goal to achieve.
            think_fn: Function that returns (thought, tool_calls) given state.
            reflect_fn: Optional function that returns (is_done, final_answer).
            initial_context: Optional initial context.

        Returns:
            ExecutionResult with the outcome.
        """
        start_time = datetime.now()

        # Initialize state
        state = ReActState(
            context=initial_context or {},
            max_iterations=self.config.max_iterations,
        )
        state.set_status(AgentStatus.RUNNING)

        # Add goal to memory
        self.memory.add_user_message(goal)
        state.add_message("user", goal)

        try:
            # Main ReAct loop
            while state.should_continue:
                state.increment_iteration()

                if self.config.verbose:
                    logger.info(f"Iteration {state.iteration}: Phase {state.phase}")

                # THINK phase
                state.phase = ExecutionPhase.THINK
                thought, tool_calls = await self._think(state, think_fn)
                state.thought = thought

                if thought:
                    state.add_message("assistant", f"Thought: {thought}")

                # Check if no tools to call (might be done)
                if not tool_calls:
                    # Try to get final answer
                    if reflect_fn:
                        is_done, answer = await reflect_fn(state)
                        if is_done:
                            state.final_answer = answer
                            state.set_status(AgentStatus.COMPLETED)
                            break
                    else:
                        # No reflect function, assume done if no tools
                        state.set_status(AgentStatus.COMPLETED)
                        break

                # ACT phase
                state.phase = ExecutionPhase.ACT
                state.pending_tool_calls = tool_calls[:self.config.max_tool_calls_per_step]

                # Execute tools
                results = await self._execute_tools(state.pending_tool_calls)

                # OBSERVE phase
                state.phase = ExecutionPhase.OBSERVE
                for call in results:
                    state.completed_tool_calls.append(call)
                    if call.is_success:
                        observation = f"Tool {call.name} returned: {call.result}"
                    else:
                        observation = f"Tool {call.name} failed: {call.error}"
                    state.observations.append(observation)
                    state.add_message("tool", observation, metadata={"tool": call.name})
                    self.memory.add_tool_message(call.name, observation)

                state.pending_tool_calls = []

                # REFLECT phase
                state.phase = ExecutionPhase.REFLECT
                if reflect_fn:
                    is_done, answer = await reflect_fn(state)
                    if is_done:
                        state.final_answer = answer
                        state.set_status(AgentStatus.COMPLETED)
                        break

        except asyncio.TimeoutError:
            state.add_error("Execution timed out")
            state.set_status(AgentStatus.FAILED)
        except Exception as e:
            state.add_error(f"Execution error: {str(e)}")
            state.set_status(AgentStatus.FAILED)
            logger.exception("ReAct execution failed")

        # Calculate total time
        total_time = (datetime.now() - start_time).total_seconds() * 1000

        # Build result
        return ExecutionResult(
            success=state.status == AgentStatus.COMPLETED,
            final_answer=state.final_answer,
            iterations=state.iteration,
            tool_calls=state.completed_tool_calls,
            messages=state.messages,
            total_time_ms=total_time,
            error=state.errors[-1] if state.errors else None,
            metadata={
                "status": state.status.value,
                "context": state.context,
            }
        )

    async def _think(
        self,
        state: ReActState,
        think_fn: Callable[[ReActState], Awaitable[tuple[str, list[ToolCall]]]]
    ) -> tuple[str, list[ToolCall]]:
        """Execute the think phase.

        Args:
            state: Current state.
            think_fn: Function to generate thought and tool calls.

        Returns:
            Tuple of (thought, tool_calls).
        """
        try:
            return await think_fn(state)
        except Exception as e:
            logger.error(f"Think phase failed: {e}")
            state.add_error(f"Think phase error: {str(e)}")
            return "", []

    async def _execute_tools(
        self,
        tool_calls: list[ToolCall]
    ) -> list[ToolCall]:
        """Execute a list of tool calls.

        Args:
            tool_calls: List of tool calls to execute.

        Returns:
            List of tool calls with results.
        """
        results = []

        for call in tool_calls:
            tool = self.registry.get(call.name)
            if tool is None:
                call.error = f"Tool '{call.name}' not found"
                results.append(call)
                continue

            # Execute with timeout and retries
            result = await self._execute_single_tool(tool, call)
            results.append(result)

        return results

    async def _execute_single_tool(
        self,
        tool: Tool,
        call: ToolCall
    ) -> ToolCall:
        """Execute a single tool call with retries.

        Args:
            tool: Tool to execute.
            call: Tool call.

        Returns:
            Tool call with result.
        """
        retries = 0
        last_error = None

        while retries <= self.config.max_retries:
            try:
                # Create input
                input_data = ToolInput(context=call.arguments)

                # Execute with timeout
                result = await asyncio.wait_for(
                    tool(input_data),
                    timeout=self.config.tool_timeout_seconds
                )

                if result.is_success:
                    call.result = result.data
                    call.execution_time_ms = result.execution_time_ms
                    return call
                else:
                    last_error = result.error

            except asyncio.TimeoutError:
                last_error = f"Tool timed out after {self.config.tool_timeout_seconds}s"
            except Exception as e:
                last_error = str(e)

            retries += 1
            if retries <= self.config.max_retries and self.config.retry_on_failure:
                logger.warning(
                    f"Tool {call.name} failed, retry {retries}/{self.config.max_retries}"
                )
                await asyncio.sleep(0.5 * retries)  # Simple backoff

        call.error = last_error
        return call

    def parse_tool_calls(
        self,
        response: str,
        format: str = "json"
    ) -> list[ToolCall]:
        """Parse tool calls from LLM response.

        Args:
            response: LLM response text.
            format: Response format ("json" or "text").

        Returns:
            List of parsed tool calls.
        """
        tool_calls = []

        if format == "json":
            try:
                # Try to parse as JSON
                data = json.loads(response)
                if isinstance(data, list):
                    for item in data:
                        if "name" in item:
                            tool_calls.append(ToolCall(
                                id=item.get("id", f"call_{len(tool_calls)}"),
                                name=item["name"],
                                arguments=item.get("arguments", {})
                            ))
                elif isinstance(data, dict) and "name" in data:
                    tool_calls.append(ToolCall(
                        id=data.get("id", "call_0"),
                        name=data["name"],
                        arguments=data.get("arguments", {})
                    ))
            except json.JSONDecodeError:
                pass

        return tool_calls

    def format_tool_result(
        self,
        call: ToolCall,
        format: str = "text"
    ) -> str:
        """Format a tool result for the LLM.

        Args:
            call: Tool call with result.
            format: Output format.

        Returns:
            Formatted result string.
        """
        if call.is_success:
            if format == "json":
                return json.dumps({
                    "tool": call.name,
                    "result": call.result
                })
            return f"[{call.name}] Result: {call.result}"
        else:
            if format == "json":
                return json.dumps({
                    "tool": call.name,
                    "error": call.error
                })
            return f"[{call.name}] Error: {call.error}"


class SimpleReActAgent(Agent[ReActState]):
    """A simple agent using the ReAct executor.

    This provides a ready-to-use agent that combines the
    Agent base class with the ReAct executor.

    Example:
        agent = SimpleReActAgent(
            name="assistant",
            tools=[search_tool, calculator_tool],
            llm_fn=my_llm_function,
        )
        result = await agent.run(goal="Answer user question")
    """

    def __init__(
        self,
        name: str,
        tools: Optional[list[Tool]] = None,
        llm_fn: Optional[Callable[[list[dict]], Awaitable[str]]] = None,
        config: Optional[ExecutorConfig] = None,
        **kwargs: Any
    ):
        """Initialize the agent.

        Args:
            name: Agent name.
            tools: List of tools.
            llm_fn: LLM function for generating responses.
            config: Executor configuration.
            **kwargs: Additional arguments for Agent base.
        """
        super().__init__(name=name, tools=tools or [], **kwargs)

        self.registry = ToolRegistry()
        for tool in self._tools:
            self.registry.register(tool)

        self.executor = ReActExecutor(
            registry=self.registry,
            config=config or ExecutorConfig(),
        )
        self._llm_fn = llm_fn

    def create_initial_state(self, **kwargs: Any) -> ReActState:
        """Create initial state for execution.

        Args:
            **kwargs: State initialization arguments.

        Returns:
            Initial ReActState.
        """
        return ReActState(
            context=kwargs,
            max_iterations=self.max_iterations,
        )

    async def step(self, state: ReActState) -> StepResult[ReActState]:
        """Execute a single step.

        For ReAct agent, this delegates to the executor.

        Args:
            state: Current state.

        Returns:
            Step result.
        """
        # This is a simplified step - full execution uses run()
        return StepResult(
            state=state,
            should_stop=state.is_complete,
        )

    async def run(
        self,
        initial_state: Optional[ReActState] = None,
        goal: Optional[str] = None,
        **kwargs: Any
    ) -> ReActState:
        """Run the ReAct agent.

        Args:
            initial_state: Optional initial state.
            goal: Goal for the agent.
            **kwargs: Additional arguments.

        Returns:
            Final state.
        """
        if goal is None:
            goal = kwargs.get("goal", "Complete the task")

        # Create state
        if initial_state is not None:
            state = initial_state
        else:
            state = self.create_initial_state(**kwargs)

        # Define think function using LLM
        async def think(s: ReActState) -> tuple[str, list[ToolCall]]:
            if self._llm_fn is None:
                return "", []

            # Build messages for LLM
            messages = [{"role": "user", "content": goal}]
            for msg in s.messages:
                messages.append({
                    "role": msg.get("role", "assistant"),
                    "content": msg.get("content", "")
                })

            # Get LLM response
            response = await self._llm_fn(messages)

            # Parse response for tool calls
            tool_calls = self.executor.parse_tool_calls(response)

            return response, tool_calls

        # Define reflect function
        async def reflect(s: ReActState) -> tuple[bool, Optional[str]]:
            # Check if we have a final answer
            if s.final_answer:
                return True, s.final_answer

            # Check if no pending actions
            if not s.pending_tool_calls and len(s.completed_tool_calls) > 0:
                # Use last observation as answer
                if s.observations:
                    return True, s.observations[-1]

            return False, None

        # Execute
        result = await self.executor.execute(
            goal=goal,
            think_fn=think,
            reflect_fn=reflect,
            initial_context=state.context,
        )

        # Update state from result
        state.final_answer = result.final_answer
        state.completed_tool_calls = result.tool_calls
        state.messages = result.messages
        if result.success:
            state.set_status(AgentStatus.COMPLETED)
        else:
            state.set_status(AgentStatus.FAILED)
            if result.error:
                state.add_error(result.error)

        return state
