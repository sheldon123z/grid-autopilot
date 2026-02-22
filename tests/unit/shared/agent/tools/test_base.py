"""
Tests for Tool Base Classes

Tests include:
- ToolStatus enum
- ToolResult class
- ToolInput class
- Tool abstract class
- FunctionTool wrapper
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from shared.agent.tools.base import (FunctionTool, Tool, ToolInput, ToolResult,
                                     ToolStatus)


class TestToolStatus:
    """Tests for ToolStatus enum"""

    def test_all_statuses_defined(self):
        """Test all expected statuses are defined"""
        assert hasattr(ToolStatus, "SUCCESS")
        assert hasattr(ToolStatus, "FAILURE")
        assert hasattr(ToolStatus, "PARTIAL")
        assert hasattr(ToolStatus, "TIMEOUT")
        assert hasattr(ToolStatus, "RATE_LIMITED")

    def test_status_values(self):
        """Test status string values"""
        assert ToolStatus.SUCCESS.value == "success"
        assert ToolStatus.FAILURE.value == "failure"
        assert ToolStatus.PARTIAL.value == "partial"
        assert ToolStatus.TIMEOUT.value == "timeout"
        assert ToolStatus.RATE_LIMITED.value == "rate_limited"


class TestToolResult:
    """Tests for ToolResult class"""

    def test_create_success_result(self):
        """Test creating successful result"""
        result = ToolResult(status=ToolStatus.SUCCESS, data="test data")

        assert result.status == ToolStatus.SUCCESS
        assert result.data == "test data"
        assert result.error is None

    def test_create_failure_result(self):
        """Test creating failure result"""
        result = ToolResult(status=ToolStatus.FAILURE, error="Test error")

        assert result.status == ToolStatus.FAILURE
        assert result.error == "Test error"
        assert result.data is None

    def test_is_success_property(self):
        """Test is_success property"""
        success = ToolResult(status=ToolStatus.SUCCESS)
        failure = ToolResult(status=ToolStatus.FAILURE)

        assert success.is_success is True
        assert failure.is_success is False

    def test_is_failure_property(self):
        """Test is_failure property"""
        success = ToolResult(status=ToolStatus.SUCCESS)
        failure = ToolResult(status=ToolStatus.FAILURE)

        assert success.is_failure is False
        assert failure.is_failure is True

    def test_success_factory_method(self):
        """Test ToolResult.success() factory"""
        result = ToolResult.success(data={"key": "value"}, metadata={"source": "test"})

        assert result.status == ToolStatus.SUCCESS
        assert result.data == {"key": "value"}
        assert result.metadata == {"source": "test"}

    def test_success_factory_without_metadata(self):
        """Test ToolResult.success() without metadata"""
        result = ToolResult.success(data="test")

        assert result.metadata == {}

    def test_failure_factory_method(self):
        """Test ToolResult.failure() factory"""
        result = ToolResult.failure(error="Something went wrong", metadata={"code": 500})

        assert result.status == ToolStatus.FAILURE
        assert result.error == "Something went wrong"
        assert result.metadata == {"code": 500}

    def test_failure_factory_without_metadata(self):
        """Test ToolResult.failure() without metadata"""
        result = ToolResult.failure(error="Error")

        assert result.metadata == {}

    def test_default_execution_time(self):
        """Test default execution time is 0"""
        result = ToolResult(status=ToolStatus.SUCCESS)

        assert result.execution_time_ms == 0.0


class TestToolInput:
    """Tests for ToolInput class"""

    def test_default_context(self):
        """Test default empty context"""
        input_data = ToolInput()

        assert input_data.context == {}

    def test_custom_context(self):
        """Test custom context"""
        input_data = ToolInput(context={"query": "test", "limit": 10})

        assert input_data.context["query"] == "test"
        assert input_data.context["limit"] == 10

    def test_extra_fields_allowed(self):
        """Test extra fields are allowed"""
        input_data = ToolInput(custom_field="value")

        assert input_data.custom_field == "value"


class TestTool:
    """Tests for Tool abstract base class"""

    @pytest.fixture
    def sample_tool(self):
        """Create a concrete implementation for testing"""

        class SampleTool(Tool[str]):
            async def execute(self, input_data: ToolInput) -> ToolResult[str]:
                query = input_data.context.get("query", "")
                return ToolResult.success(f"Result for: {query}")

        return SampleTool(name="sample", description="A sample tool")

    def test_tool_initialization(self, sample_tool):
        """Test tool initialization"""
        assert sample_tool.name == "sample"
        assert sample_tool.description == "A sample tool"
        assert sample_tool.version == "1.0.0"
        assert sample_tool.is_async is True
        assert sample_tool.requires_confirmation is False

    def test_custom_initialization(self):
        """Test tool with custom parameters"""

        class CustomTool(Tool[str]):
            async def execute(self, input_data: ToolInput) -> ToolResult[str]:
                return ToolResult.success("test")

        tool = CustomTool(
            name="custom",
            description="Custom tool",
            version="2.0.0",
            is_async=False,
            requires_confirmation=True,
        )

        assert tool.version == "2.0.0"
        assert tool.is_async is False
        assert tool.requires_confirmation is True

    @pytest.mark.asyncio
    async def test_tool_call(self, sample_tool):
        """Test calling tool directly"""
        result = await sample_tool(query="test query")

        assert result.is_success
        assert result.data == "Result for: test query"
        assert result.execution_time_ms > 0

    @pytest.mark.asyncio
    async def test_tool_call_with_input(self, sample_tool):
        """Test calling tool with ToolInput"""
        input_data = ToolInput(context={"query": "hello"})
        result = await sample_tool(input_data)

        assert result.is_success
        assert result.data == "Result for: hello"

    @pytest.mark.asyncio
    async def test_tool_call_merges_kwargs(self, sample_tool):
        """Test kwargs are merged with input context"""
        input_data = ToolInput(context={"existing": "value"})
        result = await sample_tool(input_data, query="merged query")

        assert result.is_success
        assert result.data == "Result for: merged query"

    @pytest.mark.asyncio
    async def test_tool_call_handles_exception(self):
        """Test tool call handles exceptions gracefully"""

        class FailingTool(Tool[str]):
            async def execute(self, input_data: ToolInput) -> ToolResult[str]:
                raise ValueError("Intentional error")

        tool = FailingTool(name="failing", description="Fails on purpose")
        result = await tool()

        assert result.is_failure
        assert "Intentional error" in result.error
        assert result.metadata["exception_type"] == "ValueError"

    def test_get_schema(self, sample_tool):
        """Test getting tool schema"""
        schema = sample_tool.get_schema()

        assert schema["type"] == "function"
        assert schema["function"]["name"] == "sample"
        assert schema["function"]["description"] == "A sample tool"
        assert "parameters" in schema["function"]

    def test_get_input_schema_default(self, sample_tool):
        """Test default input schema"""
        schema = sample_tool._get_input_schema()

        assert schema["type"] == "object"
        assert schema["properties"] == {}
        assert schema["required"] == []

    def test_validate_input_default(self, sample_tool):
        """Test default validation returns empty list"""
        input_data = ToolInput()
        errors = sample_tool.validate_input(input_data)

        assert errors == []


class TestFunctionTool:
    """Tests for FunctionTool class"""

    def test_wrap_sync_function(self):
        """Test wrapping a synchronous function"""

        def my_func(name: str) -> str:
            return f"Hello, {name}"

        tool = FunctionTool(
            func=my_func,
            name="greeter",
            description="Greets a person",
        )

        assert tool.name == "greeter"
        assert tool.is_async is False

    def test_wrap_async_function(self):
        """Test wrapping an async function"""

        async def my_async_func(query: str) -> str:
            return f"Searching: {query}"

        tool = FunctionTool(
            func=my_async_func,
            name="search",
            description="Search function",
        )

        assert tool.is_async is True

    @pytest.mark.asyncio
    async def test_execute_sync_function(self):
        """Test executing wrapped sync function"""

        def add(a: int, b: int) -> int:
            return a + b

        tool = FunctionTool(
            func=add,
            name="add",
            description="Add two numbers",
        )

        result = await tool(a=2, b=3)

        assert result.is_success
        assert result.data == 5

    @pytest.mark.asyncio
    async def test_execute_async_function(self):
        """Test executing wrapped async function"""

        async def fetch(url: str) -> str:
            return f"Fetched: {url}"

        tool = FunctionTool(
            func=fetch,
            name="fetch",
            description="Fetch URL",
        )

        result = await tool(url="http://example.com")

        assert result.is_success
        assert result.data == "Fetched: http://example.com"

    @pytest.mark.asyncio
    async def test_execute_handles_exception(self):
        """Test exception handling in wrapped function"""

        def failing_func():
            raise RuntimeError("Function failed")

        tool = FunctionTool(
            func=failing_func,
            name="failing",
            description="Always fails",
        )

        result = await tool()

        assert result.is_failure
        assert "Function failed" in result.error

    def test_get_input_schema_from_signature(self):
        """Test input schema is derived from function signature"""

        def process(text: str, count: int, flag: bool = True) -> str:
            return text

        tool = FunctionTool(
            func=process,
            name="process",
            description="Process data",
        )

        schema = tool._get_input_schema()

        assert "text" in schema["properties"]
        assert "count" in schema["properties"]
        assert "flag" in schema["properties"]
        assert "text" in schema["required"]
        assert "count" in schema["required"]
        assert "flag" not in schema["required"]  # Has default

    def test_python_type_to_json(self):
        """Test type conversion"""

        def func(s: str, i: int, f: float, b: bool, l: list, d: dict):
            pass

        tool = FunctionTool(func=func, name="test", description="Test")

        assert tool._python_type_to_json(str) == "string"
        assert tool._python_type_to_json(int) == "integer"
        assert tool._python_type_to_json(float) == "number"
        assert tool._python_type_to_json(bool) == "boolean"
        assert tool._python_type_to_json(list) == "array"
        assert tool._python_type_to_json(dict) == "object"

    @pytest.mark.asyncio
    async def test_execute_with_tool_input(self):
        """Test execution using ToolInput object"""

        def greet(name: str) -> str:
            return f"Hello, {name}!"

        tool = FunctionTool(
            func=greet,
            name="greet",
            description="Greet someone",
        )

        input_data = ToolInput(context={"name": "World"})
        result = await tool.execute(input_data)

        assert result.is_success
        assert result.data == "Hello, World!"
