"""
Chat Agent Tools

Unified tool registration and management for the chat-driven agent system.
"""

from services.isdp.chat.tools.registry import GridToolRegistry, ToolDefinition, get_tool_registry
from services.isdp.chat.tools.base import (
    BaseTool,
    HttpToolAdapter,
    FunctionTool,
    MockTool,
    ToolCategory,
    RiskLevel,
    RetryPolicy,
    ToolResult as ToolExecutionResult,
)
from services.isdp.chat.tools.gmcp_tools import create_gmcp_tools, init_gmcp_tools
from services.isdp.chat.tools.isdp_tools import create_isdp_tools, init_isdp_tools
from services.isdp.chat.tools.fcds_tools import create_fcds_tools, init_fcds_tools

__all__ = [
    # Registry
    "GridToolRegistry",
    "ToolDefinition",
    "get_tool_registry",
    # Base classes
    "BaseTool",
    "HttpToolAdapter",
    "FunctionTool",
    "MockTool",
    "ToolCategory",
    "RiskLevel",
    "RetryPolicy",
    "ToolExecutionResult",
    # Tool creators
    "create_gmcp_tools",
    "create_isdp_tools",
    "create_fcds_tools",
    # Initialization
    "init_gmcp_tools",
    "init_isdp_tools",
    "init_fcds_tools",
    "init_all_tools",
]


def init_all_tools() -> dict[str, int]:
    """
    Initialize all tools from all modules.

    Returns:
        Dictionary with tool counts per module
    """
    return {
        "gmcp": init_gmcp_tools(),
        "isdp": init_isdp_tools(),
        "fcds": init_fcds_tools(),
    }
