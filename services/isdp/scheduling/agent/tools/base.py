"""Base tool interface for scheduling agent.

This module defines the abstract base class for all agent tools
and common result structures.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field


class ToolStatus(str, Enum):
    """Status of a tool execution."""

    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    TIMEOUT = "timeout"


T = TypeVar("T")


class ToolResult(BaseModel, Generic[T]):
    """Result of a tool execution.

    Attributes:
        status: Execution status.
        data: Result data if successful.
        error: Error message if failed.
        execution_time_ms: Execution time in milliseconds.
        metadata: Additional metadata about the execution.
    """

    status: ToolStatus = Field(description="Execution status")
    data: Optional[T] = Field(default=None, description="Result data")
    error: Optional[str] = Field(default=None, description="Error message")
    execution_time_ms: float = Field(
        default=0.0,
        description="Execution time in milliseconds"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )

    @property
    def is_success(self) -> bool:
        """Check if the execution was successful."""
        return self.status == ToolStatus.SUCCESS


class ToolInput(BaseModel):
    """Base class for tool input parameters.

    All tool-specific input classes should inherit from this.
    """

    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Execution context"
    )


class BaseTool(ABC, Generic[T]):
    """Abstract base class for agent tools.

    All tools that the scheduling agent can invoke must inherit from this class
    and implement the execute method.

    Attributes:
        name: Unique name of the tool.
        description: Human-readable description.
        version: Tool version.
    """

    def __init__(
        self,
        name: str,
        description: str,
        version: str = "1.0.0"
    ):
        """Initialize the tool.

        Args:
            name: Unique name of the tool.
            description: Human-readable description.
            version: Tool version.
        """
        self.name = name
        self.description = description
        self.version = version

    @abstractmethod
    async def execute(self, input_data: ToolInput) -> ToolResult[T]:
        """Execute the tool with the given input.

        Args:
            input_data: Input parameters for the tool.

        Returns:
            ToolResult containing the execution result.
        """
        pass

    async def __call__(self, input_data: ToolInput) -> ToolResult[T]:
        """Allow tool to be called directly.

        Args:
            input_data: Input parameters for the tool.

        Returns:
            ToolResult containing the execution result.
        """
        start_time = datetime.now()
        try:
            result = await self.execute(input_data)
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            result.execution_time_ms = execution_time
            return result
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            return ToolResult(
                status=ToolStatus.FAILURE,
                error=str(e),
                execution_time_ms=execution_time,
                metadata={"exception_type": type(e).__name__}
            )

    def get_schema(self) -> dict[str, Any]:
        """Get the tool schema for LLM function calling.

        Returns:
            Dictionary containing the tool schema.
        """
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "parameters": self._get_input_schema()
        }

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input parameter schema.

        Override this in subclasses to provide specific schemas.

        Returns:
            Dictionary containing the input schema.
        """
        return {
            "type": "object",
            "properties": {
                "context": {
                    "type": "object",
                    "description": "Execution context"
                }
            },
            "required": []
        }


class ToolRegistry:
    """Registry for managing available tools.

    Provides a central place to register and retrieve tools.
    """

    def __init__(self):
        """Initialize the tool registry."""
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool.

        Args:
            tool: Tool instance to register.

        Raises:
            ValueError: If a tool with the same name is already registered.
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name.

        Args:
            name: Name of the tool.

        Returns:
            Tool instance if found, None otherwise.
        """
        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        """List all registered tool names.

        Returns:
            List of tool names.
        """
        return list(self._tools.keys())

    def get_all_schemas(self) -> list[dict[str, Any]]:
        """Get schemas for all registered tools.

        Returns:
            List of tool schemas.
        """
        return [tool.get_schema() for tool in self._tools.values()]

    def unregister(self, name: str) -> bool:
        """Unregister a tool.

        Args:
            name: Name of the tool to unregister.

        Returns:
            True if tool was unregistered, False if not found.
        """
        if name in self._tools:
            del self._tools[name]
            return True
        return False
