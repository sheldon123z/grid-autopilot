"""
Unit tests for Agent Framework module.

Tests cover:
- AgentState management
- Tool base classes and registry
- ReAct executor
- Memory components
"""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult
from shared.agent.tools.base import (
    Tool,
    ToolResult,
    ToolInput,
    ToolStatus,
    FunctionTool,
)
from shared.agent.tools.registry import ToolRegistry
from shared.agent.tools.decorators import tool
from shared.agent.memory.conversation import ConversationMemory, MessageRole
from shared.agent.memory.working import WorkingMemory
from shared.agent.executor import (
    ExecutorConfig,
    ExecutionPhase,
    ExecutionResult,
    ReActExecutor,
    ReActState,
    SimpleReActAgent,
    ToolCall,
)


class TestAgentState:
    """Tests for AgentState class."""

    def test_create_state(self):
        """Test creating agent state."""
        state = AgentState()
        assert state.status == AgentStatus.IDLE
        assert state.iteration == 0
        assert state.max_iterations == 10
        assert len(state.messages) == 0
        assert len(state.errors) == 0

    def test_increment_iteration(self):
        """Test incrementing iteration."""
        state = AgentState()
        old_updated_at = state.updated_at
        state.increment_iteration()
        assert state.iteration == 1
        assert state.updated_at >= old_updated_at

    def test_add_message(self):
        """Test adding message to state."""
        state = AgentState()
        state.add_message("user", "Hello")
        assert len(state.messages) == 1
        assert state.messages[0]["role"] == "user"
        assert state.messages[0]["content"] == "Hello"

    def test_add_error(self):
        """Test adding error to state."""
        state = AgentState()
        state.add_error("Something went wrong")
        assert len(state.errors) == 1
        assert state.errors[0] == "Something went wrong"
        assert state.has_errors is True

    def test_set_status(self):
        """Test setting status."""
        state = AgentState()
        state.set_status(AgentStatus.RUNNING)
        assert state.status == AgentStatus.RUNNING

    def test_is_complete(self):
        """Test is_complete property."""
        state = AgentState()
        assert state.is_complete is False

        state.set_status(AgentStatus.COMPLETED)
        assert state.is_complete is True

        state.set_status(AgentStatus.FAILED)
        assert state.is_complete is True

    def test_should_continue(self):
        """Test should_continue property."""
        state = AgentState(max_iterations=5)
        state.set_status(AgentStatus.RUNNING)

        assert state.should_continue is True

        # Exceed max iterations
        for _ in range(6):
            state.increment_iteration()
        assert state.should_continue is False


class TestToolResult:
    """Tests for ToolResult class."""

    def test_success_result(self):
        """Test creating success result."""
        result = ToolResult.success(data="test data")
        assert result.status == ToolStatus.SUCCESS
        assert result.data == "test data"
        assert result.is_success is True
        assert result.is_failure is False

    def test_failure_result(self):
        """Test creating failure result."""
        result = ToolResult.failure(error="Something failed")
        assert result.status == ToolStatus.FAILURE
        assert result.error == "Something failed"
        assert result.is_success is False
        assert result.is_failure is True

    def test_result_with_metadata(self):
        """Test result with metadata."""
        result = ToolResult.success(
            data="result",
            metadata={"key": "value"}
        )
        assert result.metadata["key"] == "value"


class TestToolInput:
    """Tests for ToolInput class."""

    def test_create_input(self):
        """Test creating tool input."""
        input_data = ToolInput(context={"query": "test"})
        assert input_data.context["query"] == "test"

    def test_input_allows_extra(self):
        """Test that input allows extra fields."""
        input_data = ToolInput(context={}, extra_field="value")
        assert hasattr(input_data, "extra_field")


class MockTool(Tool[str]):
    """Mock tool for testing."""

    def __init__(self, name: str = "mock_tool", return_value: str = "result"):
        super().__init__(name=name, description="A mock tool")
        self._return_value = return_value

    async def execute(self, input_data: ToolInput) -> ToolResult[str]:
        return ToolResult.success(self._return_value)


class TestTool:
    """Tests for Tool base class."""

    def test_tool_creation(self):
        """Test creating a tool."""
        tool = MockTool("test_tool")
        assert tool.name == "test_tool"
        assert tool.description == "A mock tool"
        assert tool.is_async is True

    @pytest.mark.asyncio
    async def test_tool_execution(self):
        """Test executing a tool."""
        tool = MockTool("test_tool", return_value="success")
        result = await tool(query="test")
        assert result.is_success
        assert result.data == "success"

    @pytest.mark.asyncio
    async def test_tool_execution_time(self):
        """Test that execution time is tracked."""
        tool = MockTool("test_tool")
        result = await tool()
        assert result.execution_time_ms > 0

    def test_tool_schema(self):
        """Test getting tool schema."""
        tool = MockTool("test_tool")
        schema = tool.get_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "test_tool"
        assert schema["function"]["description"] == "A mock tool"


class FailingTool(Tool[str]):
    """A tool that always fails."""

    def __init__(self):
        super().__init__(name="failing_tool", description="Always fails")

    async def execute(self, input_data: ToolInput) -> ToolResult[str]:
        raise ValueError("This tool always fails")


class TestToolErrorHandling:
    """Tests for tool error handling."""

    @pytest.mark.asyncio
    async def test_tool_exception_handling(self):
        """Test that exceptions are caught and converted to failure."""
        tool = FailingTool()
        result = await tool()
        assert result.is_failure
        assert "This tool always fails" in result.error
        assert result.metadata["exception_type"] == "ValueError"


class TestToolRegistry:
    """Tests for ToolRegistry class."""

    def test_register_tool(self):
        """Test registering a tool."""
        registry = ToolRegistry()
        tool = MockTool("my_tool")
        registry.register(tool)
        assert registry.get("my_tool") == tool

    def test_register_with_namespace(self):
        """Test registering tool with namespace."""
        registry = ToolRegistry()
        tool = MockTool("search")
        registry.register(tool, namespace="web")
        assert registry.get("web.search") == tool

    def test_get_nonexistent_tool(self):
        """Test getting a tool that doesn't exist."""
        registry = ToolRegistry()
        assert registry.get("nonexistent") is None

    def test_list_tools(self):
        """Test listing all tools."""
        registry = ToolRegistry()
        registry.register(MockTool("tool1"))
        registry.register(MockTool("tool2"))
        tools = registry.list_tools()
        assert len(tools) == 2

    def test_unregister_tool(self):
        """Test unregistering a tool."""
        registry = ToolRegistry()
        tool = MockTool("my_tool")
        registry.register(tool)
        assert registry.unregister("my_tool") is True
        assert registry.get("my_tool") is None

    def test_get_schemas(self):
        """Test getting all tool schemas."""
        registry = ToolRegistry()
        registry.register(MockTool("tool1"))
        registry.register(MockTool("tool2"))
        schemas = registry.get_all_schemas()
        assert len(schemas) == 2


class TestToolDecorator:
    """Tests for @tool decorator."""

    def test_sync_function_tool(self):
        """Test creating tool from sync function."""
        @tool(name="add", description="Add two numbers")
        def add(a: int, b: int) -> int:
            return a + b

        assert add.name == "add"
        assert add.description == "Add two numbers"

    @pytest.mark.asyncio
    async def test_async_function_tool(self):
        """Test creating tool from async function."""
        @tool(name="async_search", description="Search async")
        async def search(query: str) -> str:
            return f"Results for: {query}"

        result = await search(query="test")
        assert result.is_success
        assert "Results for: test" in result.data

    def test_function_tool_schema(self):
        """Test that function tool generates correct schema."""
        @tool(name="greet", description="Greet someone")
        def greet(name: str, excited: bool = False) -> str:
            return f"Hello {name}{'!' if excited else ''}"

        schema = greet.get_schema()
        params = schema["function"]["parameters"]
        assert "name" in params["properties"]
        assert "name" in params["required"]
        assert "excited" not in params["required"]


class TestConversationMemory:
    """Tests for ConversationMemory class."""

    def test_create_memory(self):
        """Test creating conversation memory."""
        memory = ConversationMemory()
        assert memory.size() == 0

    def test_add_messages(self):
        """Test adding messages."""
        memory = ConversationMemory()
        memory.add_system_message("You are a helpful assistant")
        memory.add_user_message("Hello")
        memory.add_assistant_message("Hi there!")

        messages = memory.get_messages()
        assert len(messages) == 3
        assert messages[0].role == MessageRole.SYSTEM
        assert messages[1].role == MessageRole.USER
        assert messages[2].role == MessageRole.ASSISTANT

    def test_add_tool_message(self):
        """Test adding tool message."""
        memory = ConversationMemory()
        memory.add_tool_message("search", "Found 10 results")
        messages = memory.get_messages()
        assert len(messages) == 1
        assert messages[0].role == MessageRole.TOOL

    def test_format_openai(self):
        """Test formatting for OpenAI."""
        memory = ConversationMemory()
        memory.add_user_message("Hello")
        memory.add_assistant_message("Hi!")

        formatted = memory.to_openai_messages()
        assert len(formatted) == 2
        assert formatted[0]["role"] == "user"
        assert formatted[1]["role"] == "assistant"

    def test_format_anthropic(self):
        """Test formatting for Anthropic."""
        memory = ConversationMemory()
        memory.add_system_message("Be helpful")
        memory.add_user_message("Hello")
        memory.add_assistant_message("Hi!")

        system_msg, formatted = memory.to_anthropic_messages()
        # Anthropic format should only include user/assistant
        assert len(formatted) == 2

    def test_clear_memory(self):
        """Test clearing memory."""
        memory = ConversationMemory()
        memory.add_user_message("Hello")
        memory.clear()
        assert memory.size() == 0

    def test_truncate_memory(self):
        """Test truncating memory to max messages."""
        memory = ConversationMemory(max_messages=5)
        for i in range(10):
            memory.add_user_message(f"Message {i}")

        assert memory.size() <= 5


class TestWorkingMemory:
    """Tests for WorkingMemory class."""

    def test_create_working_memory(self):
        """Test creating working memory."""
        memory = WorkingMemory()
        assert len(memory) == 0

    def test_store_and_retrieve(self):
        """Test storing and retrieving items."""
        memory = WorkingMemory()
        memory.store("key1", "value1")
        assert memory.retrieve("key1") == "value1"

    def test_retrieve_nonexistent(self):
        """Test retrieving nonexistent key."""
        memory = WorkingMemory()
        assert memory.retrieve("nonexistent") is None

    def test_store_with_priority(self):
        """Test storing with priority."""
        memory = WorkingMemory()
        memory.store("high", "high priority", priority=10)
        memory.store("low", "low priority", priority=1)
        # High priority items should be accessible
        assert memory.retrieve("high") == "high priority"

    def test_store_with_tags(self):
        """Test storing with tags."""
        memory = WorkingMemory()
        memory.store("item", "value", tags=["tag1", "tag2"])
        items = memory.get_by_tag("tag1")
        assert len(items) == 1

    def test_remove_item(self):
        """Test removing item."""
        memory = WorkingMemory()
        memory.store("key", "value")
        memory.delete("key")
        assert memory.retrieve("key") is None

    def test_clear_all(self):
        """Test clearing all items."""
        memory = WorkingMemory()
        memory.store("key1", "value1")
        memory.store("key2", "value2")
        memory.clear()
        assert len(memory) == 0


class TestExecutorConfig:
    """Tests for ExecutorConfig class."""

    def test_default_config(self):
        """Test default executor configuration."""
        config = ExecutorConfig()
        assert config.max_iterations == 10
        assert config.max_tool_calls_per_step == 5
        assert config.timeout_seconds == 300.0
        assert config.retry_on_failure is True

    def test_custom_config(self):
        """Test custom executor configuration."""
        config = ExecutorConfig(
            max_iterations=5,
            max_tool_calls_per_step=3,
            timeout_seconds=60.0,
        )
        assert config.max_iterations == 5
        assert config.max_tool_calls_per_step == 3
        assert config.timeout_seconds == 60.0


class TestToolCall:
    """Tests for ToolCall class."""

    def test_create_tool_call(self):
        """Test creating tool call."""
        call = ToolCall(id="call_1", name="search", arguments={"query": "test"})
        assert call.id == "call_1"
        assert call.name == "search"
        assert call.arguments["query"] == "test"

    def test_tool_call_success(self):
        """Test tool call success check."""
        call = ToolCall(id="call_1", name="test", result="success")
        assert call.is_success is True

        call_with_error = ToolCall(id="call_2", name="test", error="failed")
        assert call_with_error.is_success is False


class TestReActState:
    """Tests for ReActState class."""

    def test_create_react_state(self):
        """Test creating ReAct state."""
        state = ReActState()
        assert state.phase == ExecutionPhase.THINK
        assert state.thought is None
        assert len(state.pending_tool_calls) == 0
        assert len(state.completed_tool_calls) == 0

    def test_react_state_with_tool_calls(self):
        """Test ReAct state with tool calls."""
        state = ReActState()
        call = ToolCall(id="call_1", name="search")
        state.pending_tool_calls.append(call)
        assert len(state.pending_tool_calls) == 1


class TestReActExecutor:
    """Tests for ReActExecutor class."""

    def test_create_executor(self):
        """Test creating executor."""
        executor = ReActExecutor()
        assert executor.registry is not None
        assert executor.config is not None
        assert executor.memory is not None

    def test_parse_tool_calls_json(self):
        """Test parsing tool calls from JSON."""
        executor = ReActExecutor()

        # Single tool call
        response = '{"name": "search", "arguments": {"query": "test"}}'
        calls = executor.parse_tool_calls(response, format="json")
        assert len(calls) == 1
        assert calls[0].name == "search"

        # Multiple tool calls
        response = '[{"name": "tool1"}, {"name": "tool2"}]'
        calls = executor.parse_tool_calls(response, format="json")
        assert len(calls) == 2

    def test_format_tool_result(self):
        """Test formatting tool result."""
        executor = ReActExecutor()

        # Success result
        call = ToolCall(id="1", name="search", result="Found 10 items")
        formatted = executor.format_tool_result(call)
        assert "search" in formatted
        assert "Found 10 items" in formatted

        # Error result
        error_call = ToolCall(id="2", name="search", error="Network error")
        formatted = executor.format_tool_result(error_call)
        assert "Error" in formatted

    @pytest.mark.asyncio
    async def test_executor_with_mock_think(self):
        """Test executor with mock think function."""
        registry = ToolRegistry()
        registry.register(MockTool("test_tool", return_value="tool result"))

        executor = ReActExecutor(
            registry=registry,
            config=ExecutorConfig(max_iterations=2)
        )

        call_count = 0

        async def mock_think(state: ReActState):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return "Thinking...", [ToolCall(id="1", name="test_tool")]
            return "Done", []

        async def mock_reflect(state: ReActState):
            if call_count >= 2:
                return True, "Final answer"
            return False, None

        result = await executor.execute(
            goal="Test goal",
            think_fn=mock_think,
            reflect_fn=mock_reflect,
        )

        assert result.success is True
        assert result.final_answer == "Final answer"
        assert len(result.tool_calls) >= 1


class TestSimpleReActAgent:
    """Tests for SimpleReActAgent class."""

    def test_create_agent(self):
        """Test creating agent."""
        agent = SimpleReActAgent(
            name="test_agent",
            tools=[MockTool("tool1")],
        )
        assert agent.name == "test_agent"
        assert len(agent.tools) == 1

    def test_create_initial_state(self):
        """Test creating initial state."""
        agent = SimpleReActAgent(name="test")
        state = agent.create_initial_state(key="value")
        assert state.context["key"] == "value"

    @pytest.mark.asyncio
    async def test_agent_step(self):
        """Test agent step."""
        agent = SimpleReActAgent(name="test")
        state = agent.create_initial_state()
        result = await agent.step(state)
        assert result.state is not None


class TestExecutionResult:
    """Tests for ExecutionResult class."""

    def test_success_result(self):
        """Test successful execution result."""
        result = ExecutionResult(
            success=True,
            final_answer="The answer is 42",
            iterations=3,
        )
        assert result.success is True
        assert result.final_answer == "The answer is 42"
        assert result.iterations == 3

    def test_failure_result(self):
        """Test failed execution result."""
        result = ExecutionResult(
            success=False,
            error="Timeout occurred",
            iterations=10,
        )
        assert result.success is False
        assert result.error == "Timeout occurred"


class MockAgent(Agent[AgentState]):
    """Mock agent for testing."""

    def __init__(self, steps_to_complete: int = 3, **kwargs):
        super().__init__(**kwargs)
        self._steps_to_complete = steps_to_complete
        self._step_count = 0

    def create_initial_state(self, **kwargs) -> AgentState:
        return AgentState(**kwargs)

    async def step(self, state: AgentState) -> StepResult[AgentState]:
        self._step_count += 1
        should_stop = self._step_count >= self._steps_to_complete
        return StepResult(
            state=state,
            action_taken=f"Step {self._step_count}",
            should_stop=should_stop,
        )


class TestAgentBase:
    """Tests for Agent base class."""

    @pytest.mark.asyncio
    async def test_agent_run(self):
        """Test running an agent."""
        agent = MockAgent(name="test", steps_to_complete=3, max_iterations=10)
        state = await agent.run()
        assert state.status == AgentStatus.COMPLETED
        assert agent._step_count == 3

    @pytest.mark.asyncio
    async def test_agent_max_iterations(self):
        """Test agent max iterations limit."""
        agent = MockAgent(name="test", steps_to_complete=100, max_iterations=5)
        state = await agent.run()
        assert state.status == AgentStatus.FAILED
        assert "Maximum iterations reached" in state.errors[-1]

    def test_agent_reset(self):
        """Test agent reset."""
        agent = MockAgent(name="test")
        agent._current_state = AgentState()
        agent._run_id = "test_run"
        agent.reset()
        assert agent._current_state is None
        assert agent._run_id is None

    def test_agent_tools(self):
        """Test agent tool management."""
        tool1 = MockTool("tool1")
        tool2 = MockTool("tool2")
        agent = MockAgent(name="test", tools=[tool1])

        assert len(agent.tools) == 1

        agent.add_tool(tool2)
        assert len(agent.tools) == 2

        agent.remove_tool("tool1")
        assert len(agent.tools) == 1

    def test_get_tool_schemas(self):
        """Test getting tool schemas from agent."""
        tool = MockTool("test_tool")
        agent = MockAgent(name="test", tools=[tool])
        schemas = agent.get_tool_schemas()
        assert len(schemas) == 1
        assert schemas[0]["function"]["name"] == "test_tool"


class TestIntegration:
    """Integration tests for the agent framework."""

    @pytest.mark.asyncio
    async def test_full_react_cycle(self):
        """Test a full ReAct cycle with tools."""
        # Create tools
        @tool(name="calculator", description="Do math")
        async def calculator(expression: str) -> str:
            # Simple eval for testing only
            try:
                result = eval(expression)
                return str(result)
            except Exception as e:
                return f"Error: {e}"

        # Create registry
        registry = ToolRegistry()
        registry.register(calculator)

        # Create executor
        executor = ReActExecutor(
            registry=registry,
            config=ExecutorConfig(max_iterations=5)
        )

        # Track state to ensure proper execution flow
        call_count = 0

        # Mock think function that uses calculator
        async def think(state: ReActState):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return "I need to calculate 2+2", [
                    ToolCall(id="1", name="calculator", arguments={"expression": "2+2"})
                ]
            return "I have the answer", []

        async def reflect(state: ReActState):
            if state.completed_tool_calls:
                # Get result from the completed tool call
                for call in state.completed_tool_calls:
                    if call.is_success:
                        return True, str(call.result)
            return False, None

        result = await executor.execute(
            goal="What is 2+2?",
            think_fn=think,
            reflect_fn=reflect,
        )

        assert result.success is True
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0].result == "4"
