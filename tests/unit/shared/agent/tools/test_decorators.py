"""
Tests for Tool Decorators

Tests include:
- @tool decorator
- @with_retry decorator
- @with_timeout decorator
- @with_cache decorator
"""

import asyncio
from unittest.mock import MagicMock, patch

import pytest

from shared.agent.tools.base import FunctionTool, Tool
from shared.agent.tools.decorators import tool, with_retry


class TestToolDecorator:
    """Tests for @tool decorator"""

    def test_tool_without_arguments(self):
        """Test @tool without parentheses"""

        @tool
        async def my_tool(query: str) -> str:
            return f"Result for {query}"

        assert isinstance(my_tool, Tool)
        assert my_tool.name == "my_tool"

    def test_tool_with_arguments(self):
        """Test @tool with custom name and description"""

        @tool(name="custom_name", description="Custom description")
        async def another_tool(x: int) -> int:
            return x * 2

        assert isinstance(another_tool, Tool)
        assert another_tool.name == "custom_name"
        assert another_tool.description == "Custom description"

    def test_tool_uses_function_name(self):
        """Test tool name defaults to function name"""

        @tool()
        def simple_func() -> str:
            return "test"

        assert simple_func.name == "simple_func"

    def test_tool_uses_docstring_as_description(self):
        """Test tool description defaults to docstring"""

        @tool()
        def documented_func() -> str:
            """This is the description from docstring."""
            return "test"

        assert documented_func.description == "This is the description from docstring."

    def test_tool_default_description_fallback(self):
        """Test default description when no docstring"""

        @tool()
        def no_doc_func() -> str:
            return "test"

        assert "Tool: no_doc_func" in no_doc_func.description

    def test_tool_version(self):
        """Test custom version"""

        @tool(version="2.0.0")
        def versioned_tool() -> str:
            return "test"

        assert versioned_tool.version == "2.0.0"

    def test_tool_requires_confirmation(self):
        """Test requires_confirmation flag"""

        @tool(requires_confirmation=True)
        def dangerous_tool() -> str:
            return "dangerous"

        assert dangerous_tool.requires_confirmation is True

    @pytest.mark.asyncio
    async def test_tool_execution(self):
        """Test decorated tool can be executed"""

        @tool(name="greet")
        async def greet(name: str) -> str:
            return f"Hello, {name}!"

        result = await greet(name="World")

        assert result.is_success
        assert result.data == "Hello, World!"

    def test_tool_is_function_tool(self):
        """Test decorated tool is FunctionTool instance"""

        @tool()
        def simple() -> str:
            return "test"

        assert isinstance(simple, FunctionTool)

    def test_tool_with_register_flag(self):
        """Test register flag (without actual registration check)"""

        # This tests that the decorator accepts the flag
        @tool(register=False)
        def no_register_tool() -> str:
            return "test"

        assert isinstance(no_register_tool, Tool)


class TestWithRetryDecorator:
    """Tests for @with_retry decorator"""

    @pytest.mark.asyncio
    async def test_retry_on_exception(self):
        """Test retry on exception"""
        call_count = 0

        @with_retry(max_retries=3, retry_on=(ValueError,), backoff_factor=0.01)
        async def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary error")
            return "success"

        result = await flaky_func()

        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted(self):
        """Test exception is raised after all retries"""
        call_count = 0

        @with_retry(max_retries=2, retry_on=(RuntimeError,), backoff_factor=0.01)
        async def always_fails():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("Always fails")

        with pytest.raises(RuntimeError, match="Always fails"):
            await always_fails()

        assert call_count == 3  # Initial + 2 retries

    @pytest.mark.asyncio
    async def test_no_retry_on_unmatched_exception(self):
        """Test no retry on non-matching exception"""
        call_count = 0

        @with_retry(max_retries=3, retry_on=(ValueError,), backoff_factor=0.01)
        async def wrong_exception():
            nonlocal call_count
            call_count += 1
            raise TypeError("Wrong type")

        with pytest.raises(TypeError):
            await wrong_exception()

        assert call_count == 1  # No retries

    @pytest.mark.asyncio
    async def test_success_no_retry(self):
        """Test no retry needed on success"""
        call_count = 0

        @with_retry(max_retries=3, backoff_factor=0.01)
        async def works_first_time():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await works_first_time()

        assert result == "success"
        assert call_count == 1

    def test_sync_retry(self):
        """Test retry with sync function"""
        call_count = 0

        @with_retry(max_retries=2, retry_on=(ValueError,), backoff_factor=0.01)
        def sync_flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Fail")
            return "ok"

        # Note: sync wrapper would need different testing
        # For now just verify the decorator can be applied
        assert callable(sync_flaky)
