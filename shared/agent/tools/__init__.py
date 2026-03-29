"""Tool system for Grid AutoPilot agents.

This module provides:
- Tool: Base class for all tools
- ToolRegistry: Central registry for tool management
- @tool decorator: Simplified tool definition
- LangChain conversion utilities

Example:
    from shared.agent.tools import tool, ToolRegistry

    @tool(name="calculator", description="Perform calculations")
    async def calculator(expression: str) -> float:
        return eval(expression)  # Simplified example

    registry = ToolRegistry()
    registry.register(calculator)

LangChain Integration Example:
    from shared.agent.tools import convert_legacy_tool, langchain_tool

    # Convert existing tool to LangChain
    lc_tool = convert_legacy_tool(my_tool)

    # Or use the enhanced decorator
    @langchain_tool(name="search", description="Search for info")
    async def search(query: str) -> list[str]:
        return ["result"]
"""

from shared.agent.tools.base import (FunctionTool, Tool, ToolInput, ToolResult,
                                     ToolStatus)
from shared.agent.tools.converters import (LANGCHAIN_AVAILABLE, DualTool,
                                           LegacyToolWrapper,
                                           convert_legacy_tool,
                                           convert_legacy_tools,
                                           create_langchain_tool_from_schema,
                                           dual_tool, langchain_tool)
from shared.agent.tools.decorators import tool
from shared.agent.tools.registry import ToolRegistry

__all__ = [
    # Base classes
    "Tool",
    "ToolResult",
    "ToolStatus",
    "ToolInput",
    "FunctionTool",
    # Registry
    "ToolRegistry",
    # Decorators
    "tool",
    # LangChain converters
    "LegacyToolWrapper",
    "convert_legacy_tool",
    "convert_legacy_tools",
    "langchain_tool",
    "DualTool",
    "dual_tool",
    "create_langchain_tool_from_schema",
    "LANGCHAIN_AVAILABLE",
]
