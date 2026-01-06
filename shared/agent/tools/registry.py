"""Tool Registry for Grid AutoPilot agents.

This module provides a central registry for managing tools
available to agents.
"""

from typing import Any, Optional, Iterator
import logging

from shared.agent.tools.base import Tool, ToolResult, ToolInput


logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for managing available tools.

    Provides a central place to register, retrieve, and manage tools.
    Supports tool namespacing and version management.

    Example:
        registry = ToolRegistry()
        registry.register(my_tool)
        registry.register(other_tool, namespace="grid")

        tool = registry.get("my_tool")
        grid_tool = registry.get("grid.other_tool")

        result = await registry.execute("my_tool", query="test")
    """

    def __init__(self, namespace: str = ""):
        """Initialize the tool registry.

        Args:
            namespace: Optional namespace prefix for all tools.
        """
        self._tools: dict[str, Tool] = {}
        self._namespace = namespace
        self._aliases: dict[str, str] = {}

    def _make_key(self, name: str, namespace: Optional[str] = None) -> str:
        """Create a registry key for a tool.

        Args:
            name: Tool name.
            namespace: Optional namespace.

        Returns:
            Registry key.
        """
        ns = namespace or self._namespace
        if ns:
            return f"{ns}.{name}"
        return name

    def register(
        self,
        tool: Tool,
        namespace: Optional[str] = None,
        aliases: Optional[list[str]] = None
    ) -> None:
        """Register a tool.

        Args:
            tool: Tool instance to register.
            namespace: Optional namespace override.
            aliases: Optional list of aliases for the tool.

        Raises:
            ValueError: If a tool with the same name is already registered.
        """
        key = self._make_key(tool.name, namespace)

        if key in self._tools:
            raise ValueError(f"Tool '{key}' is already registered")

        self._tools[key] = tool
        logger.debug(f"Registered tool: {key}")

        # Register aliases
        if aliases:
            for alias in aliases:
                alias_key = self._make_key(alias, namespace)
                self._aliases[alias_key] = key
                logger.debug(f"Registered alias: {alias_key} -> {key}")

    def unregister(self, name: str, namespace: Optional[str] = None) -> bool:
        """Unregister a tool.

        Args:
            name: Name of the tool to unregister.
            namespace: Optional namespace.

        Returns:
            True if tool was unregistered, False if not found.
        """
        key = self._make_key(name, namespace)

        # Remove aliases pointing to this tool
        aliases_to_remove = [
            alias for alias, target in self._aliases.items()
            if target == key
        ]
        for alias in aliases_to_remove:
            del self._aliases[alias]

        if key in self._tools:
            del self._tools[key]
            logger.debug(f"Unregistered tool: {key}")
            return True
        return False

    def get(self, name: str, namespace: Optional[str] = None) -> Optional[Tool]:
        """Get a tool by name.

        Args:
            name: Name of the tool.
            namespace: Optional namespace.

        Returns:
            Tool instance if found, None otherwise.
        """
        key = self._make_key(name, namespace)

        # Check direct registration
        if key in self._tools:
            return self._tools[key]

        # Check aliases
        if key in self._aliases:
            return self._tools.get(self._aliases[key])

        # Try without namespace
        if name in self._tools:
            return self._tools[name]

        return None

    def has(self, name: str, namespace: Optional[str] = None) -> bool:
        """Check if a tool is registered.

        Args:
            name: Tool name.
            namespace: Optional namespace.

        Returns:
            True if tool is registered.
        """
        return self.get(name, namespace) is not None

    async def execute(
        self,
        name: str,
        input_data: Optional[ToolInput] = None,
        namespace: Optional[str] = None,
        **kwargs: Any
    ) -> ToolResult:
        """Execute a tool by name.

        Args:
            name: Tool name.
            input_data: Optional input data.
            namespace: Optional namespace.
            **kwargs: Additional arguments passed to the tool.

        Returns:
            ToolResult from the execution.

        Raises:
            ValueError: If tool is not found.
        """
        tool = self.get(name, namespace)
        if tool is None:
            key = self._make_key(name, namespace)
            return ToolResult.failure(f"Tool '{key}' not found")

        return await tool(input_data, **kwargs)

    def list_tools(self, namespace: Optional[str] = None) -> list[str]:
        """List all registered tool names.

        Args:
            namespace: Optional namespace to filter by.

        Returns:
            List of tool names.
        """
        if namespace:
            prefix = f"{namespace}."
            return [
                name for name in self._tools.keys()
                if name.startswith(prefix)
            ]
        return list(self._tools.keys())

    def get_all(self) -> list[Tool]:
        """Get all registered tools.

        Returns:
            List of all tool instances.
        """
        return list(self._tools.values())

    def get_all_schemas(self) -> list[dict[str, Any]]:
        """Get schemas for all registered tools.

        Returns:
            List of tool schemas for LLM function calling.
        """
        return [tool.get_schema() for tool in self._tools.values()]

    def get_schema(self, name: str, namespace: Optional[str] = None) -> Optional[dict[str, Any]]:
        """Get schema for a specific tool.

        Args:
            name: Tool name.
            namespace: Optional namespace.

        Returns:
            Tool schema if found, None otherwise.
        """
        tool = self.get(name, namespace)
        if tool:
            return tool.get_schema()
        return None

    def merge(self, other: "ToolRegistry", namespace: Optional[str] = None) -> None:
        """Merge another registry into this one.

        Args:
            other: Registry to merge.
            namespace: Optional namespace for merged tools.
        """
        for name, tool in other._tools.items():
            try:
                self.register(tool, namespace=namespace)
            except ValueError:
                logger.warning(f"Skipping duplicate tool: {name}")

    def clear(self) -> None:
        """Clear all registered tools."""
        self._tools.clear()
        self._aliases.clear()
        logger.debug("Cleared all tools from registry")

    def __len__(self) -> int:
        """Get the number of registered tools."""
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        """Check if a tool is registered."""
        return self.has(name)

    def __iter__(self) -> Iterator[Tool]:
        """Iterate over registered tools."""
        return iter(self._tools.values())

    def __repr__(self) -> str:
        """String representation."""
        return f"ToolRegistry(tools={list(self._tools.keys())})"


# Global default registry
_default_registry: Optional[ToolRegistry] = None


def get_default_registry() -> ToolRegistry:
    """Get the global default tool registry.

    Returns:
        The default ToolRegistry instance.
    """
    global _default_registry
    if _default_registry is None:
        _default_registry = ToolRegistry()
    return _default_registry


def set_default_registry(registry: ToolRegistry) -> None:
    """Set the global default tool registry.

    Args:
        registry: Registry to set as default.
    """
    global _default_registry
    _default_registry = registry
