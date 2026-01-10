"""
Tests for the Grid Tool Registry

Tests cover tool registration, lookup, and execution.
"""

import pytest
from unittest.mock import AsyncMock, patch

from services.isdp.chat.tools.registry import (
    GridToolRegistry,
    ToolDefinition,
    get_tool_registry,
)
from services.isdp.chat.tools.base import (
    BaseTool,
    MockTool,
    ToolCategory,
    RiskLevel,
    ToolResult,
)


class TestGridToolRegistry:
    """Tests for GridToolRegistry"""

    def setup_method(self):
        """Reset registry before each test"""
        # Create a fresh registry for testing
        self.registry = GridToolRegistry()
        self.registry.clear()

    def test_singleton_pattern(self):
        """Test that registry is a singleton"""
        registry1 = GridToolRegistry()
        registry2 = GridToolRegistry()
        assert registry1 is registry2

    def test_register_tool(self):
        """Test registering a tool"""
        tool = MockTool(
            name="test_tool",
            description="A test tool",
            mock_response={"result": "success"},
        )
        definition = ToolDefinition(
            name="test_tool",
            description="A test tool",
            module="gmcp",
            sub_module="test",
            category=ToolCategory.DATA_QUERY,
        )

        self.registry.register(tool, definition)

        assert self.registry.get_tool("test_tool") is tool
        assert self.registry.get_definition("test_tool") is definition

    def test_get_module_tools(self):
        """Test getting tools by module"""
        # Register tools for different modules
        for module in ["gmcp", "isdp", "fcds"]:
            tool = MockTool(
                name=f"{module}_tool",
                description=f"Tool for {module}",
            )
            definition = ToolDefinition(
                name=f"{module}_tool",
                description=f"Tool for {module}",
                module=module,
                sub_module="test",
                category=ToolCategory.DATA_QUERY,
            )
            self.registry.register(tool, definition)

        gmcp_tools = self.registry.get_module_tools("gmcp")
        assert len(gmcp_tools) == 1
        assert gmcp_tools[0].name == "gmcp_tool"

        isdp_tools = self.registry.get_module_tools("isdp")
        assert len(isdp_tools) == 1
        assert isdp_tools[0].name == "isdp_tool"

    def test_get_tools_by_sub_module(self):
        """Test getting tools by module and sub-module"""
        # Register tools for different sub-modules
        for sub in ["data-ingestion", "time-series", "vision"]:
            tool = MockTool(
                name=f"gmcp_{sub}_tool",
                description=f"Tool for {sub}",
            )
            definition = ToolDefinition(
                name=f"gmcp_{sub}_tool",
                description=f"Tool for {sub}",
                module="gmcp",
                sub_module=sub,
                category=ToolCategory.DATA_QUERY,
            )
            self.registry.register(tool, definition)

        vision_tools = self.registry.get_tools_by_sub_module("gmcp", "vision")
        assert len(vision_tools) == 1
        assert "vision" in vision_tools[0].name

    def test_get_tools_by_category(self):
        """Test getting tools by category"""
        # Register tools with different categories
        for category in [ToolCategory.DATA_QUERY, ToolCategory.ANALYSIS, ToolCategory.EXECUTION]:
            tool = MockTool(
                name=f"{category.value}_tool",
                description=f"Tool for {category}",
                category=category,
            )
            definition = ToolDefinition(
                name=f"{category.value}_tool",
                description=f"Tool for {category}",
                module="gmcp",
                sub_module="test",
                category=category,
            )
            self.registry.register(tool, definition)

        query_tools = self.registry.get_tools_by_category(ToolCategory.DATA_QUERY)
        assert len(query_tools) == 1
        assert "data_query" in query_tools[0].name

    def test_get_high_risk_tools(self):
        """Test getting high risk tools"""
        # Register low risk tool
        low_risk_tool = MockTool(
            name="low_risk_tool",
            description="Low risk tool",
            risk_level=RiskLevel.LOW,
        )
        low_risk_def = ToolDefinition(
            name="low_risk_tool",
            description="Low risk tool",
            module="gmcp",
            sub_module="test",
            category=ToolCategory.DATA_QUERY,
            risk_level=RiskLevel.LOW,
        )
        self.registry.register(low_risk_tool, low_risk_def)

        # Register high risk tool
        high_risk_tool = MockTool(
            name="high_risk_tool",
            description="High risk tool",
            risk_level=RiskLevel.HIGH,
            requires_confirmation=True,
        )
        high_risk_def = ToolDefinition(
            name="high_risk_tool",
            description="High risk tool",
            module="isdp",
            sub_module="test",
            category=ToolCategory.EXECUTION,
            risk_level=RiskLevel.HIGH,
            requires_confirmation=True,
        )
        self.registry.register(high_risk_tool, high_risk_def)

        high_risk_tools = self.registry.get_high_risk_tools()
        assert len(high_risk_tools) == 1
        assert high_risk_tools[0].name == "high_risk_tool"

    @pytest.mark.asyncio
    async def test_execute_tool(self):
        """Test executing a tool through the registry"""
        tool = MockTool(
            name="executable_tool",
            description="Executable tool",
            mock_response={"status": "success", "data": [1, 2, 3]},
        )
        definition = ToolDefinition(
            name="executable_tool",
            description="Executable tool",
            module="gmcp",
            sub_module="test",
            category=ToolCategory.DATA_QUERY,
        )
        self.registry.register(tool, definition)

        result = await self.registry.execute_tool(
            "executable_tool",
            params={"param1": "value1"},
        )

        assert result.success is True
        assert result.data == {"status": "success", "data": [1, 2, 3]}

    @pytest.mark.asyncio
    async def test_execute_nonexistent_tool(self):
        """Test executing a tool that doesn't exist"""
        result = await self.registry.execute_tool(
            "nonexistent_tool",
            params={},
        )

        assert result.success is False
        assert "not found" in result.error.lower()

    def test_get_openai_functions(self):
        """Test getting tools in OpenAI function format"""
        tool = MockTool(
            name="function_tool",
            description="Tool with function schema",
            parameters_schema={
                "type": "object",
                "properties": {
                    "device_id": {"type": "string"},
                },
                "required": ["device_id"],
            },
        )
        definition = ToolDefinition(
            name="function_tool",
            description="Tool with function schema",
            module="gmcp",
            sub_module="test",
            category=ToolCategory.DATA_QUERY,
            parameters_schema={
                "type": "object",
                "properties": {
                    "device_id": {"type": "string"},
                },
                "required": ["device_id"],
            },
        )
        self.registry.register(tool, definition)

        functions = self.registry.get_openai_functions(module="gmcp")
        assert len(functions) == 1
        assert functions[0]["name"] == "function_tool"
        assert "properties" in functions[0]["parameters"]

    def test_search_tools(self):
        """Test searching tools by name or description"""
        # Register some tools
        tool1 = MockTool(name="fetch_data", description="Fetch realtime data")
        def1 = ToolDefinition(
            name="fetch_data",
            description="Fetch realtime data",
            module="gmcp",
            sub_module="data-ingestion",
            category=ToolCategory.DATA_QUERY,
            tags=["realtime", "fetch"],
        )
        self.registry.register(tool1, def1)

        tool2 = MockTool(name="analyze_data", description="Analyze historical data")
        def2 = ToolDefinition(
            name="analyze_data",
            description="Analyze historical data",
            module="gmcp",
            sub_module="time-series",
            category=ToolCategory.ANALYSIS,
            tags=["analysis", "historical"],
        )
        self.registry.register(tool2, def2)

        # Search by name
        results = self.registry.search_tools("fetch")
        assert len(results) == 1
        assert results[0].name == "fetch_data"

        # Search by description
        results = self.registry.search_tools("historical")
        assert len(results) == 1
        assert results[0].name == "analyze_data"

        # Search by tag
        results = self.registry.search_tools("realtime")
        assert len(results) == 1
        assert results[0].name == "fetch_data"

    def test_stats(self):
        """Test getting registry statistics"""
        # Register some tools
        for module in ["gmcp", "isdp"]:
            for i in range(3):
                tool = MockTool(
                    name=f"{module}_tool_{i}",
                    description=f"Tool {i} for {module}",
                )
                definition = ToolDefinition(
                    name=f"{module}_tool_{i}",
                    description=f"Tool {i} for {module}",
                    module=module,
                    sub_module="test",
                    category=ToolCategory.DATA_QUERY,
                )
                self.registry.register(tool, definition)

        stats = self.registry.stats()
        assert stats["total_tools"] == 6
        assert stats["by_module"]["gmcp"] == 3
        assert stats["by_module"]["isdp"] == 3


class TestMockTool:
    """Tests for MockTool"""

    @pytest.mark.asyncio
    async def test_mock_success_response(self):
        """Test mock tool with success response"""
        tool = MockTool(
            name="mock_tool",
            description="A mock tool",
            mock_response={"key": "value"},
        )

        result = await tool.execute(param1="test")

        assert result.success is True
        assert result.data == {"key": "value"}
        assert result.metadata["mock"] is True

    @pytest.mark.asyncio
    async def test_mock_error_response(self):
        """Test mock tool with error response"""
        tool = MockTool(
            name="mock_tool",
            description="A mock tool",
            mock_error="Simulated error",
        )

        result = await tool.execute()

        assert result.success is False
        assert result.error == "Simulated error"

    @pytest.mark.asyncio
    async def test_mock_delay(self):
        """Test mock tool with delay"""
        import time

        tool = MockTool(
            name="mock_tool",
            description="A mock tool",
            mock_response={"result": "delayed"},
            mock_delay_ms=100,
        )

        start = time.time()
        result = await tool.execute()
        elapsed = (time.time() - start) * 1000

        assert result.success is True
        assert elapsed >= 90  # Allow some margin


class TestToolDefinition:
    """Tests for ToolDefinition"""

    def test_to_openai_function(self):
        """Test converting definition to OpenAI function format"""
        definition = ToolDefinition(
            name="test_function",
            description="A test function",
            module="gmcp",
            sub_module="test",
            category=ToolCategory.DATA_QUERY,
            parameters_schema={
                "type": "object",
                "properties": {
                    "device_id": {
                        "type": "string",
                        "description": "Device ID",
                    },
                },
                "required": ["device_id"],
            },
        )

        function = definition.to_openai_function()

        assert function["name"] == "test_function"
        assert function["description"] == "A test function"
        assert function["parameters"]["type"] == "object"
        assert "device_id" in function["parameters"]["properties"]
