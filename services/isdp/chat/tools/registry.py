"""
Grid Tool Registry

Centralized registry for all agent tools across GMCP, ISDP, and FCDS modules.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from .base import (
    BaseTool,
    RiskLevel,
    ToolCategory,
    ToolResult,
)


@dataclass
class ToolDefinition:
    """Tool definition metadata"""

    name: str
    description: str
    module: str  # "gmcp", "isdp", "fcds"
    sub_module: str  # e.g., "data-ingestion", "scheduling"
    category: ToolCategory
    risk_level: RiskLevel = RiskLevel.LOW
    requires_confirmation: bool = False
    parameters_schema: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {},
            "required": [],
        }
    )
    examples: list[dict] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    def to_openai_function(self) -> dict:
        """Convert to OpenAI function calling format"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters_schema,
        }


class GridToolRegistry:
    """
    Centralized tool registry for the chat-driven agent system.

    Manages tool registration, lookup, and execution across all modules.
    """

    _instance: Optional["GridToolRegistry"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._tools: dict[str, BaseTool] = {}
        self._definitions: dict[str, ToolDefinition] = {}
        self._module_tools: dict[str, list[str]] = {
            "gmcp": [],
            "isdp": [],
            "fcds": [],
        }
        self._initialized = True

    def register(
        self,
        tool: BaseTool,
        definition: ToolDefinition,
    ) -> None:
        """Register a tool with its definition"""
        name = definition.name
        self._tools[name] = tool
        self._definitions[name] = definition

        module = definition.module.lower()
        if module in self._module_tools:
            if name not in self._module_tools[module]:
                self._module_tools[module].append(name)

    def register_from_config(
        self,
        config: dict[str, Any],
        tool_factory: Callable[[dict], BaseTool],
    ) -> None:
        """Register tools from configuration dictionary"""
        for tool_config in config.get("tools", []):
            definition = ToolDefinition(
                name=tool_config["name"],
                description=tool_config["description"],
                module=tool_config["module"],
                sub_module=tool_config.get("sub_module", ""),
                category=ToolCategory(tool_config.get("category", "data_query")),
                risk_level=RiskLevel(tool_config.get("risk_level", "low")),
                requires_confirmation=tool_config.get("requires_confirmation", False),
                parameters_schema=tool_config.get("parameters_schema", {}),
                examples=tool_config.get("examples", []),
                tags=tool_config.get("tags", []),
            )
            tool = tool_factory(tool_config)
            self.register(tool, definition)

    def get_tool(self, name: str) -> BaseTool | None:
        """Get tool by name"""
        return self._tools.get(name)

    def get_definition(self, name: str) -> ToolDefinition | None:
        """Get tool definition by name"""
        return self._definitions.get(name)

    def get_module_tools(self, module: str) -> list[BaseTool]:
        """Get all tools for a specific module"""
        tool_names = self._module_tools.get(module.lower(), [])
        return [self._tools[name] for name in tool_names if name in self._tools]

    def get_module_definitions(self, module: str) -> list[ToolDefinition]:
        """Get all tool definitions for a specific module"""
        tool_names = self._module_tools.get(module.lower(), [])
        return [self._definitions[name] for name in tool_names if name in self._definitions]

    def get_tools_by_sub_module(self, module: str, sub_module: str) -> list[BaseTool]:
        """Get tools filtered by module and sub-module"""
        tools = []
        for name in self._module_tools.get(module.lower(), []):
            definition = self._definitions.get(name)
            if definition and definition.sub_module == sub_module:
                tool = self._tools.get(name)
                if tool:
                    tools.append(tool)
        return tools

    def get_tools_by_category(self, category: ToolCategory) -> list[BaseTool]:
        """Get all tools of a specific category"""
        tools = []
        for name, definition in self._definitions.items():
            if definition.category == category:
                tool = self._tools.get(name)
                if tool:
                    tools.append(tool)
        return tools

    def get_tools_by_tags(self, tags: list[str]) -> list[BaseTool]:
        """Get tools that have any of the specified tags"""
        tools = []
        tag_set = set(tags)
        for name, definition in self._definitions.items():
            if tag_set & set(definition.tags):
                tool = self._tools.get(name)
                if tool:
                    tools.append(tool)
        return tools

    def get_high_risk_tools(self) -> list[BaseTool]:
        """Get all tools that require confirmation"""
        tools = []
        for name, definition in self._definitions.items():
            if definition.requires_confirmation or definition.risk_level in [
                RiskLevel.HIGH,
                RiskLevel.CRITICAL,
            ]:
                tool = self._tools.get(name)
                if tool:
                    tools.append(tool)
        return tools

    async def execute_tool(
        self,
        name: str,
        params: dict[str, Any],
        with_retry: bool = True,
    ) -> ToolResult:
        """Execute a tool by name"""
        tool = self._tools.get(name)
        if not tool:
            return ToolResult(
                tool_name=name,
                success=False,
                error=f"Tool not found: {name}",
            )

        if with_retry:
            return await tool.execute_with_retry(**params)
        return await tool.execute(**params)

    def list_all_tools(self) -> list[ToolDefinition]:
        """List all registered tool definitions"""
        return list(self._definitions.values())

    def get_openai_functions(
        self,
        module: str | None = None,
        sub_module: str | None = None,
    ) -> list[dict]:
        """Get tools in OpenAI function calling format"""
        if module and sub_module:
            tools = self.get_tools_by_sub_module(module, sub_module)
            return [t.to_openai_function() for t in tools]
        elif module:
            definitions = self.get_module_definitions(module)
            return [d.to_openai_function() for d in definitions]
        return [d.to_openai_function() for d in self._definitions.values()]

    def search_tools(
        self,
        query: str,
        module: str | None = None,
        limit: int = 10,
    ) -> list[ToolDefinition]:
        """Search tools by name or description"""
        query_lower = query.lower()
        results = []

        for definition in self._definitions.values():
            if module and definition.module.lower() != module.lower():
                continue

            score = 0
            if query_lower in definition.name.lower():
                score += 10
            if query_lower in definition.description.lower():
                score += 5
            for tag in definition.tags:
                if query_lower in tag.lower():
                    score += 3

            if score > 0:
                results.append((score, definition))

        results.sort(key=lambda x: -x[0])
        return [r[1] for r in results[:limit]]

    def clear(self) -> None:
        """Clear all registered tools (mainly for testing)"""
        self._tools.clear()
        self._definitions.clear()
        for module in self._module_tools:
            self._module_tools[module] = []

    async def close_all(self) -> None:
        """Close all tool HTTP clients to release resources.

        Should be called during application shutdown to properly
        clean up connection pools and file descriptors.
        """
        import logging

        logger = logging.getLogger(__name__)

        closed_count = 0
        for name, tool in self._tools.items():
            if hasattr(tool, "close") and callable(tool.close):
                try:
                    await tool.close()
                    closed_count += 1
                except Exception as e:
                    logger.warning(f"Error closing tool {name}: {e}")

        if closed_count > 0:
            logger.info(f"Closed {closed_count} tool clients")

    def stats(self) -> dict[str, Any]:
        """Get registry statistics"""
        return {
            "total_tools": len(self._tools),
            "by_module": {module: len(tools) for module, tools in self._module_tools.items()},
            "by_category": {
                cat.value: len(self.get_tools_by_category(cat)) for cat in ToolCategory
            },
            "high_risk_count": len(self.get_high_risk_tools()),
        }


_INITIALIZING = False


def get_tool_registry() -> GridToolRegistry:
    """Get the singleton tool registry instance"""
    global _INITIALIZING
    registry = GridToolRegistry()
    if registry.stats()["total_tools"] == 0 and not _INITIALIZING:
        from services.isdp.chat.tools import init_all_tools

        _INITIALIZING = True
        try:
            init_all_tools()
        finally:
            _INITIALIZING = False
    return registry
