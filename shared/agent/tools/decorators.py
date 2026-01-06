"""Tool decorators for Grid AutoPilot agents.

This module provides decorators for simplified tool definition.

Example:
    from shared.agent.tools import tool

    @tool(name="search", description="Search for information")
    async def search(query: str, limit: int = 10) -> list[str]:
        # Implementation
        return ["result1", "result2"]

    @tool(description="Calculate expression")
    def calculate(expression: str) -> float:
        return eval(expression)
"""

from functools import wraps
from typing import Any, Callable, Optional, TypeVar, Union, overload

from shared.agent.tools.base import FunctionTool, Tool
from shared.agent.tools.registry import get_default_registry


F = TypeVar("F", bound=Callable[..., Any])


@overload
def tool(func: F) -> Tool: ...


@overload
def tool(
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: str = "1.0.0",
    requires_confirmation: bool = False,
    register: bool = False,
    namespace: Optional[str] = None,
) -> Callable[[F], Tool]: ...


def tool(
    func: Optional[F] = None,
    *,
    name: Optional[str] = None,
    description: Optional[str] = None,
    version: str = "1.0.0",
    requires_confirmation: bool = False,
    register: bool = False,
    namespace: Optional[str] = None,
) -> Union[Tool, Callable[[F], Tool]]:
    """Decorator to convert a function into a Tool.

    Can be used with or without arguments:

        @tool
        async def my_tool(query: str) -> str:
            return f"Result for {query}"

        @tool(name="custom_name", description="Custom description")
        async def another_tool(x: int) -> int:
            return x * 2

    Args:
        func: The function to wrap (when used without parentheses).
        name: Tool name (defaults to function name).
        description: Tool description (defaults to function docstring).
        version: Tool version.
        requires_confirmation: Whether tool requires user confirmation.
        register: Whether to auto-register with default registry.
        namespace: Namespace for registration.

    Returns:
        A Tool instance wrapping the function.
    """

    def decorator(fn: F) -> Tool:
        tool_name = name or fn.__name__
        tool_description = description or fn.__doc__ or f"Tool: {tool_name}"

        # Create the function tool
        function_tool = FunctionTool(
            func=fn,
            name=tool_name,
            description=tool_description,
            version=version,
            requires_confirmation=requires_confirmation,
        )

        # Optionally register with default registry
        if register:
            registry = get_default_registry()
            registry.register(function_tool, namespace=namespace)

        return function_tool

    # Handle both @tool and @tool(...) usage
    if func is not None:
        return decorator(func)
    return decorator


def with_retry(
    max_retries: int = 3,
    retry_on: Optional[tuple[type[Exception], ...]] = None,
    backoff_factor: float = 1.0,
) -> Callable[[F], F]:
    """Decorator to add retry logic to a tool function.

    Args:
        max_retries: Maximum number of retry attempts.
        retry_on: Tuple of exception types to retry on.
        backoff_factor: Multiplier for exponential backoff.

    Returns:
        Decorated function with retry logic.

    Example:
        @tool(name="api_call")
        @with_retry(max_retries=3, retry_on=(ConnectionError, TimeoutError))
        async def call_api(endpoint: str) -> dict:
            return await http_client.get(endpoint)
    """
    import asyncio

    retry_exceptions = retry_on or (Exception,)

    def decorator(fn: F) -> F:
        @wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return await fn(*args, **kwargs)
                except retry_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        wait_time = backoff_factor * (2 ** attempt)
                        await asyncio.sleep(wait_time)
            raise last_exception  # type: ignore

        @wraps(fn)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            import time
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return fn(*args, **kwargs)
                except retry_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        wait_time = backoff_factor * (2 ** attempt)
                        time.sleep(wait_time)
            raise last_exception  # type: ignore

        import asyncio
        if asyncio.iscoroutinefunction(fn):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator


def with_timeout(timeout_seconds: float) -> Callable[[F], F]:
    """Decorator to add timeout to a tool function.

    Args:
        timeout_seconds: Maximum execution time in seconds.

    Returns:
        Decorated function with timeout.

    Example:
        @tool(name="slow_operation")
        @with_timeout(30.0)
        async def slow_operation(data: str) -> str:
            # Long running operation
            return result
    """
    import asyncio

    def decorator(fn: F) -> F:
        @wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await asyncio.wait_for(
                    fn(*args, **kwargs),
                    timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                raise TimeoutError(
                    f"Tool execution timed out after {timeout_seconds}s"
                )

        if asyncio.iscoroutinefunction(fn):
            return async_wrapper  # type: ignore
        else:
            # For sync functions, we can't easily add timeout
            # Just return the original function
            return fn

    return decorator


def with_validation(
    validator: Callable[[Any], list[str]]
) -> Callable[[F], F]:
    """Decorator to add input validation to a tool function.

    Args:
        validator: Function that takes kwargs and returns list of errors.

    Returns:
        Decorated function with validation.

    Example:
        def validate_query(query: str, **kwargs) -> list[str]:
            errors = []
            if not query:
                errors.append("Query cannot be empty")
            if len(query) > 1000:
                errors.append("Query too long")
            return errors

        @tool(name="search")
        @with_validation(validate_query)
        async def search(query: str) -> list[str]:
            return results
    """

    def decorator(fn: F) -> F:
        @wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            errors = validator(**kwargs)
            if errors:
                raise ValueError(f"Validation failed: {'; '.join(errors)}")
            return await fn(*args, **kwargs)

        @wraps(fn)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            errors = validator(**kwargs)
            if errors:
                raise ValueError(f"Validation failed: {'; '.join(errors)}")
            return fn(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(fn):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator


def confirm_before_execute(
    message: str = "Are you sure you want to proceed?"
) -> Callable[[F], F]:
    """Decorator to mark a tool as requiring confirmation.

    This sets a flag that the executor can check before running.
    The actual confirmation logic is handled by the executor.

    Args:
        message: Confirmation message to display.

    Returns:
        Decorated function with confirmation metadata.
    """

    def decorator(fn: F) -> F:
        fn._requires_confirmation = True  # type: ignore
        fn._confirmation_message = message  # type: ignore
        return fn

    return decorator
