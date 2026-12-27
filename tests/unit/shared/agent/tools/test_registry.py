"""
Tests for Tool Registry

Tests include:
- Tool registration
- Tool retrieval
- Namespacing
- Aliases
- Tool execution
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from shared.agent.tools.base import Tool, ToolInput, ToolResult, ToolStatus
from shared.agent.tools.registry import ToolRegistry, get_default_registry


class MockTool(Tool[str]):
    """Mock tool for testing"""

    async def execute(self, input_data: ToolInput) -> ToolResult[str]:
        return ToolResult.success(f"Mock result for {self.name}")


class TestToolRegistry:
    """Tests for ToolRegistry class"""

    @pytest.fixture
    def registry(self):
        """Create a fresh registry for each test"""
        return ToolRegistry()

    @pytest.fixture
    def sample_tool(self):
        """Create a sample tool"""
        return MockTool(name="sample", description="A sample tool")

    def test_register_tool(self, registry, sample_tool):
        """Test registering a tool"""
        registry.register(sample_tool)

        assert registry.get("sample") is sample_tool

    def test_register_duplicate_raises_error(self, registry, sample_tool):
        """Test registering duplicate tool raises ValueError"""
        registry.register(sample_tool)

        with pytest.raises(ValueError, match="already registered"):
            registry.register(sample_tool)

    def test_register_with_namespace(self, registry, sample_tool):
        """Test registering tool with namespace"""
        registry.register(sample_tool, namespace="grid")

        assert registry.get("sample", namespace="grid") is sample_tool
        assert registry.get("sample") is None  # Without namespace

    def test_unregister_tool(self, registry, sample_tool):
        """Test unregistering a tool"""
        registry.register(sample_tool)
        result = registry.unregister("sample")

        assert result is True
        assert registry.get("sample") is None

    def test_unregister_nonexistent(self, registry):
        """Test unregistering non-existent tool"""
        result = registry.unregister("nonexistent")

        assert result is False

    def test_get_nonexistent(self, registry):
        """Test getting non-existent tool returns None"""
        assert registry.get("nonexistent") is None

    def test_registry_with_default_namespace(self):
        """Test registry with default namespace"""
        registry = ToolRegistry(namespace="default")
        tool = MockTool(name="test", description="Test")

        registry.register(tool)

        # Tool should be accessible with full key
        assert registry.get("test") is tool

    def test_register_with_aliases(self, registry):
        """Test registering tool with aliases"""
        tool = MockTool(name="search", description="Search tool")
        registry.register(tool, aliases=["find", "lookup"])

        assert registry.get("search") is tool
        assert registry.get("find") is tool
        assert registry.get("lookup") is tool

    def test_unregister_removes_aliases(self, registry):
        """Test unregister removes associated aliases"""
        tool = MockTool(name="search", description="Search tool")
        registry.register(tool, aliases=["find"])

        registry.unregister("search")

        assert registry.get("search") is None
        assert registry.get("find") is None

    def test_list_tools(self, registry):
        """Test listing all registered tools"""
        tool1 = MockTool(name="tool1", description="Tool 1")
        tool2 = MockTool(name="tool2", description="Tool 2")

        registry.register(tool1)
        registry.register(tool2)

        tools = registry.get_all()

        assert len(tools) == 2
        assert tool1 in tools
        assert tool2 in tools

    def test_list_tool_names(self, registry):
        """Test listing all tool names"""
        tool1 = MockTool(name="tool1", description="Tool 1")
        tool2 = MockTool(name="tool2", description="Tool 2")

        registry.register(tool1)
        registry.register(tool2)

        names = registry.list_tools()

        assert len(names) == 2
        assert "tool1" in names
        assert "tool2" in names

    def test_clear_registry(self, registry):
        """Test clearing all tools"""
        tool1 = MockTool(name="tool1", description="Tool 1")
        tool2 = MockTool(name="tool2", description="Tool 2")

        registry.register(tool1)
        registry.register(tool2)

        registry.clear()

        assert len(registry) == 0

    def test_contains(self, registry, sample_tool):
        """Test checking if tool exists"""
        registry.register(sample_tool)

        assert "sample" in registry
        assert "nonexistent" not in registry

    def test_len(self, registry):
        """Test registry length"""
        assert len(registry) == 0

        tool1 = MockTool(name="tool1", description="Tool 1")
        tool2 = MockTool(name="tool2", description="Tool 2")

        registry.register(tool1)
        assert len(registry) == 1

        registry.register(tool2)
        assert len(registry) == 2

    def test_get_schemas(self, registry):
        """Test getting all tool schemas"""
        tool1 = MockTool(name="tool1", description="Tool 1")
        tool2 = MockTool(name="tool2", description="Tool 2")

        registry.register(tool1)
        registry.register(tool2)

        schemas = registry.get_all_schemas()

        assert len(schemas) == 2
        names = [s["function"]["name"] for s in schemas]
        assert "tool1" in names
        assert "tool2" in names

    def test_get_single_schema(self, registry):
        """Test getting schema for a single tool"""
        tool = MockTool(name="test", description="Test tool")
        registry.register(tool)

        schema = registry.get_schema("test")

        assert schema is not None
        assert schema["function"]["name"] == "test"

    @pytest.mark.asyncio
    async def test_execute_tool(self, registry):
        """Test executing tool through registry"""
        tool = MockTool(name="test", description="Test tool")
        registry.register(tool)

        result = await registry.execute("test")

        assert result.is_success
        assert "Mock result for test" in result.data

    @pytest.mark.asyncio
    async def test_execute_nonexistent_returns_failure(self, registry):
        """Test executing non-existent tool returns failure result"""
        result = await registry.execute("nonexistent")

        assert result.is_failure
        assert "not found" in result.error.lower()


class TestDefaultRegistry:
    """Tests for default registry singleton"""

    def test_get_default_registry(self):
        """Test getting default registry"""
        registry = get_default_registry()

        assert isinstance(registry, ToolRegistry)

    def test_default_registry_is_singleton(self):
        """Test default registry is the same instance"""
        registry1 = get_default_registry()
        registry2 = get_default_registry()

        assert registry1 is registry2
