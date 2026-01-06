"""Tool converters for Grid AutoPilot agents.

This module provides converters to transform custom Tool instances
into LangChain-compatible BaseTool instances, enabling seamless
integration with LangChain agents and workflows.

Example:
    from shared.agent.tools import Tool
    from shared.agent.tools.converters import convert_legacy_tool

    # Convert a single tool
    legacy_tool = MyCustomTool()
    langchain_tool = convert_legacy_tool(legacy_tool)

    # Use with LangChain agent
    agent = create_react_agent(llm, [langchain_tool], prompt)
"""

import asyncio
import inspect
import logging
from functools import wraps
from typing import Any, Callable, Optional, Type, TypeVar, Union

from pydantic import BaseModel, Field, create_model

try:
    from langchain_core.tools import BaseTool, StructuredTool
    from langchain_core.callbacks import (
        AsyncCallbackManagerForToolRun,
        CallbackManagerForToolRun,
    )

    LANGCHAIN_AVAILABLE = True
except ImportError:
    # Provide stub classes for type hints when LangChain is not installed
    LANGCHAIN_AVAILABLE = False

    class BaseTool:  # type: ignore
        """Stub class when LangChain is not available."""

        pass

    class StructuredTool:  # type: ignore
        """Stub class when LangChain is not available."""

        pass

    AsyncCallbackManagerForToolRun = None  # type: ignore
    CallbackManagerForToolRun = None  # type: ignore


from shared.agent.tools.base import (
    Tool,
    ToolInput,
    ToolResult,
    ToolStatus,
    FunctionTool,
)


logger = logging.getLogger(__name__)


F = TypeVar("F", bound=Callable[..., Any])


def _check_langchain_available() -> None:
    """Check if LangChain is available and raise ImportError if not."""
    if not LANGCHAIN_AVAILABLE:
        raise ImportError(
            "LangChain is required for tool conversion. "
            "Install it with: pip install langchain-core"
        )


class LegacyToolWrapper(BaseTool if LANGCHAIN_AVAILABLE else object):  # type: ignore
    """Wrapper class that adapts a legacy Tool to LangChain's BaseTool interface.

    This wrapper handles:
    - Async execution with proper callback support
    - ToolResult to string conversion
    - Error handling and status propagation
    - Schema preservation

    Attributes:
        legacy_tool: The wrapped legacy Tool instance.
        return_direct: Whether to return the result directly without parsing.
    """

    name: str = ""
    description: str = ""
    return_direct: bool = False
    args_schema: Optional[Type[BaseModel]] = None

    # Store reference to the legacy tool
    legacy_tool: Optional[Tool] = None

    class Config:
        """Pydantic configuration."""

        arbitrary_types_allowed = True
        extra = "allow"

    def __init__(
        self,
        legacy_tool: Tool,
        return_direct: bool = False,
        **kwargs: Any,
    ):
        """Initialize the wrapper.

        Args:
            legacy_tool: The legacy Tool instance to wrap.
            return_direct: Whether to return results directly.
            **kwargs: Additional arguments passed to BaseTool.
        """
        _check_langchain_available()

        # Build the args schema from the legacy tool
        args_schema = self._build_args_schema(legacy_tool)

        # Initialize the BaseTool
        super().__init__(
            name=legacy_tool.name,
            description=legacy_tool.description,
            return_direct=return_direct,
            args_schema=args_schema,
            **kwargs,
        )

        # Store reference to legacy tool
        self.legacy_tool = legacy_tool

    def _build_args_schema(self, legacy_tool: Tool) -> Type[BaseModel]:
        """Build a Pydantic model for the tool's input schema.

        Args:
            legacy_tool: The legacy tool to build schema from.

        Returns:
            A Pydantic model class for the input arguments.
        """
        input_schema = legacy_tool._get_input_schema()
        properties = input_schema.get("properties", {})
        required = set(input_schema.get("required", []))

        # Build field definitions
        fields: dict[str, Any] = {}
        for prop_name, prop_spec in properties.items():
            prop_type = prop_spec.get("type", "string")
            prop_desc = prop_spec.get("description", f"Parameter: {prop_name}")

            # Map JSON schema types to Python types
            python_type = self._json_type_to_python(prop_type)

            # Create field with or without default
            if prop_name in required:
                fields[prop_name] = (
                    python_type,
                    Field(description=prop_desc),
                )
            else:
                fields[prop_name] = (
                    Optional[python_type],
                    Field(default=None, description=prop_desc),
                )

        # If no fields defined, add a generic context field
        if not fields:
            fields["input"] = (
                str,
                Field(default="", description="Input for the tool"),
            )

        # Create the dynamic model
        model_name = f"{legacy_tool.name.title().replace('_', '')}Input"
        return create_model(model_name, **fields)

    def _json_type_to_python(self, json_type: str) -> type:
        """Convert JSON schema type to Python type.

        Args:
            json_type: JSON schema type string.

        Returns:
            Corresponding Python type.
        """
        type_map = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        return type_map.get(json_type, str)

    def _convert_result_to_string(self, result: ToolResult) -> str:
        """Convert a ToolResult to a string representation.

        Args:
            result: The ToolResult to convert.

        Returns:
            String representation suitable for LLM consumption.
        """
        if result.is_success:
            if result.data is None:
                return "Operation completed successfully."
            # Try to provide a meaningful string representation
            if isinstance(result.data, str):
                return result.data
            elif isinstance(result.data, (dict, list)):
                import json

                try:
                    return json.dumps(result.data, ensure_ascii=False, indent=2)
                except (TypeError, ValueError):
                    return str(result.data)
            else:
                return str(result.data)
        else:
            error_msg = result.error or "Unknown error occurred"
            status = result.status.value
            return f"Error ({status}): {error_msg}"

    def _run(
        self,
        run_manager: Optional["CallbackManagerForToolRun"] = None,
        **kwargs: Any,
    ) -> str:
        """Execute the tool synchronously.

        Args:
            run_manager: Optional callback manager.
            **kwargs: Tool input arguments.

        Returns:
            String result of tool execution.
        """
        if self.legacy_tool is None:
            return "Error: Legacy tool not initialized"

        # Create ToolInput from kwargs
        tool_input = ToolInput(context=kwargs)

        # Execute the tool
        try:
            # Run async tool in event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Create a new event loop for nested async execution
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(
                        asyncio.run,
                        self.legacy_tool(tool_input),
                    )
                    result = future.result()
            else:
                result = loop.run_until_complete(self.legacy_tool(tool_input))
        except Exception as e:
            logger.error(f"Error executing tool {self.name}: {e}")
            return f"Error: {str(e)}"

        return self._convert_result_to_string(result)

    async def _arun(
        self,
        run_manager: Optional["AsyncCallbackManagerForToolRun"] = None,
        **kwargs: Any,
    ) -> str:
        """Execute the tool asynchronously.

        Args:
            run_manager: Optional async callback manager.
            **kwargs: Tool input arguments.

        Returns:
            String result of tool execution.
        """
        if self.legacy_tool is None:
            return "Error: Legacy tool not initialized"

        # Create ToolInput from kwargs
        tool_input = ToolInput(context=kwargs)

        # Execute the tool
        try:
            result = await self.legacy_tool(tool_input)
        except Exception as e:
            logger.error(f"Error executing tool {self.name}: {e}")
            return f"Error: {str(e)}"

        return self._convert_result_to_string(result)


def convert_legacy_tool(
    legacy_tool: Tool,
    return_direct: bool = False,
) -> BaseTool:
    """Convert a legacy Tool to a LangChain BaseTool.

    This function wraps a custom Tool instance in a LangChain-compatible
    wrapper, preserving the tool's functionality and schema.

    Args:
        legacy_tool: The legacy Tool instance to convert.
        return_direct: Whether the tool result should be returned directly
            without further processing by the LLM.

    Returns:
        A LangChain BaseTool instance wrapping the legacy tool.

    Raises:
        ImportError: If LangChain is not installed.
        TypeError: If the input is not a Tool instance.

    Example:
        from shared.agent.tools import Tool, ToolResult, ToolInput

        class MyTool(Tool[str]):
            def __init__(self):
                super().__init__(name="my_tool", description="My custom tool")

            async def execute(self, input_data: ToolInput) -> ToolResult[str]:
                return ToolResult.success("Result")

        # Convert to LangChain tool
        lc_tool = convert_legacy_tool(MyTool())

        # Use with LangChain
        result = await lc_tool.ainvoke({"query": "test"})
    """
    _check_langchain_available()

    if not isinstance(legacy_tool, Tool):
        raise TypeError(
            f"Expected a Tool instance, got {type(legacy_tool).__name__}"
        )

    logger.debug(f"Converting legacy tool: {legacy_tool.name}")

    return LegacyToolWrapper(
        legacy_tool=legacy_tool,
        return_direct=return_direct,
    )


def convert_legacy_tools(
    tools: list[Tool],
    return_direct: bool = False,
) -> list[BaseTool]:
    """Convert multiple legacy Tools to LangChain BaseTools.

    Args:
        tools: List of legacy Tool instances to convert.
        return_direct: Whether tool results should be returned directly.

    Returns:
        List of LangChain BaseTool instances.

    Raises:
        ImportError: If LangChain is not installed.

    Example:
        tools = [SearchTool(), CalculatorTool(), DataTool()]
        lc_tools = convert_legacy_tools(tools)

        # Use with LangChain agent
        agent = create_react_agent(llm, lc_tools, prompt)
    """
    _check_langchain_available()

    converted = []
    for tool in tools:
        try:
            converted.append(convert_legacy_tool(tool, return_direct))
        except Exception as e:
            logger.error(f"Failed to convert tool {getattr(tool, 'name', 'unknown')}: {e}")
            raise

    logger.info(f"Converted {len(converted)} legacy tools to LangChain format")
    return converted


def langchain_tool(
    func: Optional[F] = None,
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: str = "1.0.0",
    requires_confirmation: bool = False,
    return_direct: bool = False,
    register: bool = False,
    namespace: Optional[str] = None,
) -> Union[BaseTool, Callable[[F], BaseTool]]:
    """Enhanced decorator that creates both legacy Tool and LangChain BaseTool.

    This decorator provides a unified way to define tools that are compatible
    with both the legacy tool system and LangChain. It creates a FunctionTool
    internally and wraps it in a LangChain-compatible interface.

    Can be used with or without arguments:

        @langchain_tool
        async def my_tool(query: str) -> str:
            return f"Result for {query}"

        @langchain_tool(name="custom_name", description="Custom description")
        async def another_tool(x: int) -> int:
            return x * 2

    Args:
        func: The function to wrap (when used without parentheses).
        name: Tool name (defaults to function name).
        description: Tool description (defaults to function docstring).
        version: Tool version.
        requires_confirmation: Whether tool requires user confirmation.
        return_direct: Whether to return results directly in LangChain.
        register: Whether to auto-register with default registry.
        namespace: Namespace for registration.

    Returns:
        A LangChain BaseTool instance wrapping the function.

    Example:
        @langchain_tool(name="search", description="Search the web")
        async def search(query: str, limit: int = 10) -> list[str]:
            # Implementation
            return ["result1", "result2"]

        # Use directly with LangChain
        result = await search.ainvoke({"query": "test", "limit": 5})
    """
    _check_langchain_available()

    def decorator(fn: F) -> BaseTool:
        tool_name = name or fn.__name__
        tool_description = description or fn.__doc__ or f"Tool: {tool_name}"

        # Create the function tool using the legacy system
        function_tool = FunctionTool(
            func=fn,
            name=tool_name,
            description=tool_description,
            version=version,
            requires_confirmation=requires_confirmation,
        )

        # Optionally register with default registry
        if register:
            from shared.agent.tools.registry import get_default_registry

            registry = get_default_registry()
            registry.register(function_tool, namespace=namespace)

        # Convert to LangChain tool
        lc_tool = convert_legacy_tool(function_tool, return_direct=return_direct)

        # Preserve original function attributes
        lc_tool.__doc__ = fn.__doc__
        lc_tool.__name__ = fn.__name__  # type: ignore

        # Store reference to legacy tool for access
        lc_tool._legacy_tool = function_tool  # type: ignore

        return lc_tool

    # Handle both @langchain_tool and @langchain_tool(...) usage
    if func is not None:
        return decorator(func)
    return decorator


class DualTool:
    """A tool that provides both legacy and LangChain interfaces.

    This class wraps a tool function and provides access to both
    the legacy Tool interface and the LangChain BaseTool interface
    through separate properties.

    Example:
        dual = DualTool(
            func=my_func,
            name="my_tool",
            description="My tool"
        )

        # Use legacy interface
        result = await dual.legacy(query="test")

        # Use LangChain interface
        result = await dual.langchain.ainvoke({"query": "test"})
    """

    def __init__(
        self,
        func: Callable[..., Any],
        name: str,
        description: str,
        version: str = "1.0.0",
        requires_confirmation: bool = False,
        return_direct: bool = False,
    ):
        """Initialize the dual tool.

        Args:
            func: The function to wrap.
            name: Tool name.
            description: Tool description.
            version: Tool version.
            requires_confirmation: Whether tool requires user confirmation.
            return_direct: Whether to return results directly in LangChain.
        """
        self._func = func
        self._name = name
        self._description = description
        self._version = version
        self._requires_confirmation = requires_confirmation
        self._return_direct = return_direct

        # Create legacy tool
        self._legacy_tool = FunctionTool(
            func=func,
            name=name,
            description=description,
            version=version,
            requires_confirmation=requires_confirmation,
        )

        # Lazily create LangChain tool
        self._langchain_tool: Optional[BaseTool] = None

    @property
    def legacy(self) -> Tool:
        """Get the legacy Tool interface.

        Returns:
            The legacy Tool instance.
        """
        return self._legacy_tool

    @property
    def langchain(self) -> BaseTool:
        """Get the LangChain BaseTool interface.

        Returns:
            The LangChain BaseTool instance.
        """
        if self._langchain_tool is None:
            _check_langchain_available()
            self._langchain_tool = convert_legacy_tool(
                self._legacy_tool,
                return_direct=self._return_direct,
            )
        return self._langchain_tool

    @property
    def name(self) -> str:
        """Get the tool name."""
        return self._name

    @property
    def description(self) -> str:
        """Get the tool description."""
        return self._description

    async def __call__(
        self,
        input_data: Optional[ToolInput] = None,
        **kwargs: Any,
    ) -> ToolResult:
        """Call the tool using the legacy interface.

        Args:
            input_data: Optional input data.
            **kwargs: Additional keyword arguments.

        Returns:
            ToolResult from execution.
        """
        return await self._legacy_tool(input_data, **kwargs)

    def get_schema(self) -> dict[str, Any]:
        """Get the tool schema.

        Returns:
            Tool schema dictionary.
        """
        return self._legacy_tool.get_schema()


def dual_tool(
    func: Optional[F] = None,
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: str = "1.0.0",
    requires_confirmation: bool = False,
    return_direct: bool = False,
) -> Union[DualTool, Callable[[F], DualTool]]:
    """Decorator to create a DualTool from a function.

    Creates a tool that provides both legacy and LangChain interfaces.

    Args:
        func: The function to wrap (when used without parentheses).
        name: Tool name (defaults to function name).
        description: Tool description (defaults to function docstring).
        version: Tool version.
        requires_confirmation: Whether tool requires user confirmation.
        return_direct: Whether to return results directly in LangChain.

    Returns:
        A DualTool instance.

    Example:
        @dual_tool(name="search", description="Search for information")
        async def search(query: str) -> list[str]:
            return ["result1", "result2"]

        # Legacy usage
        result = await search(query="test")

        # LangChain usage
        lc_result = await search.langchain.ainvoke({"query": "test"})
    """

    def decorator(fn: F) -> DualTool:
        tool_name = name or fn.__name__
        tool_description = description or fn.__doc__ or f"Tool: {tool_name}"

        return DualTool(
            func=fn,
            name=tool_name,
            description=tool_description,
            version=version,
            requires_confirmation=requires_confirmation,
            return_direct=return_direct,
        )

    if func is not None:
        return decorator(func)
    return decorator


def create_langchain_tool_from_schema(
    name: str,
    description: str,
    func: Callable[..., Any],
    args_schema: Optional[Type[BaseModel]] = None,
    return_direct: bool = False,
) -> BaseTool:
    """Create a LangChain tool directly from a function and optional schema.

    This is a utility function for creating LangChain tools without going
    through the legacy tool system. Useful for quick tool creation.

    Args:
        name: Tool name.
        description: Tool description.
        func: The function to wrap.
        args_schema: Optional Pydantic model for input validation.
        return_direct: Whether to return results directly.

    Returns:
        A LangChain StructuredTool instance.

    Example:
        class SearchInput(BaseModel):
            query: str = Field(description="Search query")
            limit: int = Field(default=10, description="Max results")

        async def search_impl(query: str, limit: int = 10) -> list[str]:
            return ["result1", "result2"]

        tool = create_langchain_tool_from_schema(
            name="search",
            description="Search for information",
            func=search_impl,
            args_schema=SearchInput,
        )
    """
    _check_langchain_available()

    return StructuredTool.from_function(
        func=func,
        name=name,
        description=description,
        args_schema=args_schema,
        return_direct=return_direct,
        coroutine=func if inspect.iscoroutinefunction(func) else None,
    )


__all__ = [
    "LegacyToolWrapper",
    "convert_legacy_tool",
    "convert_legacy_tools",
    "langchain_tool",
    "DualTool",
    "dual_tool",
    "create_langchain_tool_from_schema",
    "LANGCHAIN_AVAILABLE",
]
