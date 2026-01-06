"""Base Tool classes for Grid AutoPilot agents.

This module defines the abstract base class for all agent tools
and common result structures.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Generic, Optional, TypeVar, get_type_hints
import inspect

from pydantic import BaseModel, Field


class ToolStatus(str, Enum):
    """Status of a tool execution."""

    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"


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

    @property
    def is_failure(self) -> bool:
        """Check if the execution failed."""
        return self.status == ToolStatus.FAILURE

    @classmethod
    def success(
        cls,
        data: T,
        metadata: Optional[dict[str, Any]] = None
    ) -> "ToolResult[T]":
        """Create a successful result.

        Args:
            data: Result data.
            metadata: Optional metadata.

        Returns:
            ToolResult with success status.
        """
        return cls(
            status=ToolStatus.SUCCESS,
            data=data,
            metadata=metadata or {}
        )

    @classmethod
    def failure(
        cls,
        error: str,
        metadata: Optional[dict[str, Any]] = None
    ) -> "ToolResult[T]":
        """Create a failure result.

        Args:
            error: Error message.
            metadata: Optional metadata.

        Returns:
            ToolResult with failure status.
        """
        return cls(
            status=ToolStatus.FAILURE,
            error=error,
            metadata=metadata or {}
        )


class ToolInput(BaseModel):
    """Base class for tool input parameters.

    All tool-specific input classes should inherit from this.
    """

    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Execution context"
    )

    class Config:
        """Pydantic configuration."""
        extra = "allow"


class Tool(ABC, Generic[T]):
    """Abstract base class for agent tools.

    All tools that agents can invoke must inherit from this class
    and implement the execute method.

    Tools are designed to:
    - Have clear input/output contracts
    - Provide schema for LLM function calling
    - Handle errors gracefully
    - Track execution time

    Attributes:
        name: Unique name of the tool.
        description: Human-readable description.
        version: Tool version.
        is_async: Whether the tool is async.
        requires_confirmation: Whether tool requires user confirmation.

    Example:
        class SearchTool(Tool[list[str]]):
            def __init__(self):
                super().__init__(
                    name="search",
                    description="Search for information"
                )

            async def execute(self, input_data: ToolInput) -> ToolResult[list[str]]:
                query = input_data.context.get("query", "")
                results = await self._search(query)
                return ToolResult.success(results)
    """

    def __init__(
        self,
        name: str,
        description: str,
        version: str = "1.0.0",
        is_async: bool = True,
        requires_confirmation: bool = False,
    ):
        """Initialize the tool.

        Args:
            name: Unique name of the tool.
            description: Human-readable description.
            version: Tool version.
            is_async: Whether the tool is async.
            requires_confirmation: Whether tool requires user confirmation.
        """
        self.name = name
        self.description = description
        self.version = version
        self.is_async = is_async
        self.requires_confirmation = requires_confirmation

    @abstractmethod
    async def execute(self, input_data: ToolInput) -> ToolResult[T]:
        """Execute the tool with the given input.

        Args:
            input_data: Input parameters for the tool.

        Returns:
            ToolResult containing the execution result.
        """
        pass

    async def __call__(
        self,
        input_data: Optional[ToolInput] = None,
        **kwargs: Any
    ) -> ToolResult[T]:
        """Allow tool to be called directly.

        Supports both ToolInput and keyword arguments.

        Args:
            input_data: Optional input parameters.
            **kwargs: Additional keyword arguments added to context.

        Returns:
            ToolResult containing the execution result.
        """
        # Create input from kwargs if not provided
        if input_data is None:
            input_data = ToolInput(context=kwargs)
        elif kwargs:
            # Merge kwargs into context
            input_data.context.update(kwargs)

        start_time = datetime.now()
        try:
            result = await self.execute(input_data)
            execution_time = (
                datetime.now() - start_time
            ).total_seconds() * 1000
            result.execution_time_ms = execution_time
            return result
        except Exception as e:
            execution_time = (
                datetime.now() - start_time
            ).total_seconds() * 1000
            return ToolResult(
                status=ToolStatus.FAILURE,
                error=str(e),
                execution_time_ms=execution_time,
                metadata={"exception_type": type(e).__name__}
            )

    def get_schema(self) -> dict[str, Any]:
        """Get the tool schema for LLM function calling.

        Returns:
            Dictionary containing the tool schema in OpenAI format.
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self._get_input_schema()
            }
        }

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input parameter schema.

        Override this in subclasses to provide specific schemas.

        Returns:
            Dictionary containing the input schema.
        """
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    def validate_input(self, input_data: ToolInput) -> list[str]:
        """Validate input data.

        Override this to add custom validation logic.

        Args:
            input_data: Input to validate.

        Returns:
            List of validation error messages (empty if valid).
        """
        return []


class FunctionTool(Tool[T]):
    """A tool that wraps a function.

    This is used internally by the @tool decorator to create
    tools from functions.
    """

    def __init__(
        self,
        func: Any,
        name: str,
        description: str,
        version: str = "1.0.0",
        requires_confirmation: bool = False,
    ):
        """Initialize the function tool.

        Args:
            func: The function to wrap.
            name: Tool name.
            description: Tool description.
            version: Tool version.
            requires_confirmation: Whether tool requires confirmation.
        """
        super().__init__(
            name=name,
            description=description,
            version=version,
            is_async=inspect.iscoroutinefunction(func),
            requires_confirmation=requires_confirmation,
        )
        self._func = func
        self._signature = inspect.signature(func)
        self._type_hints = get_type_hints(func) if func else {}

    async def execute(self, input_data: ToolInput) -> ToolResult[T]:
        """Execute the wrapped function.

        Args:
            input_data: Input parameters.

        Returns:
            ToolResult with function output.
        """
        try:
            # Extract arguments from context
            kwargs = {}
            for param_name in self._signature.parameters:
                if param_name in input_data.context:
                    kwargs[param_name] = input_data.context[param_name]
                elif hasattr(input_data, param_name):
                    kwargs[param_name] = getattr(input_data, param_name)

            # Call the function
            if self.is_async:
                result = await self._func(**kwargs)
            else:
                result = self._func(**kwargs)

            return ToolResult.success(result)
        except Exception as e:
            return ToolResult.failure(str(e))

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input schema from function signature.

        Returns:
            JSON Schema for function parameters.
        """
        properties: dict[str, Any] = {}
        required: list[str] = []

        for param_name, param in self._signature.parameters.items():
            if param_name == "self":
                continue

            # Get type hint
            type_hint = self._type_hints.get(param_name, str)
            json_type = self._python_type_to_json(type_hint)

            properties[param_name] = {
                "type": json_type,
                "description": f"Parameter: {param_name}"
            }

            # Check if required
            if param.default == inspect.Parameter.empty:
                required.append(param_name)

        return {
            "type": "object",
            "properties": properties,
            "required": required
        }

    def _python_type_to_json(self, python_type: Any) -> str:
        """Convert Python type to JSON Schema type.

        Args:
            python_type: Python type annotation.

        Returns:
            JSON Schema type string.
        """
        type_map = {
            str: "string",
            int: "integer",
            float: "number",
            bool: "boolean",
            list: "array",
            dict: "object",
        }

        # Handle Optional, List, etc.
        origin = getattr(python_type, "__origin__", None)
        if origin is not None:
            if origin is list:
                return "array"
            elif origin is dict:
                return "object"

        return type_map.get(python_type, "string")
