"""
Base Tool Definitions

Abstract base classes for tool adapters and execution.
"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional
from uuid import uuid4

import httpx


class ToolCategory(str, Enum):
    """Tool category classification"""
    DATA_QUERY = "data_query"
    DATA_MUTATION = "data_mutation"
    ANALYSIS = "analysis"
    GENERATION = "generation"
    VALIDATION = "validation"
    EXECUTION = "execution"


class RiskLevel(str, Enum):
    """Tool execution risk level"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ToolResult:
    """Result of tool execution"""
    tool_name: str
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    duration_ms: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "tool_name": self.tool_name,
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "duration_ms": self.duration_ms,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }


@dataclass
class RetryPolicy:
    """Retry policy for tool execution"""
    max_retries: int = 3
    initial_delay_ms: int = 100
    max_delay_ms: int = 5000
    exponential_base: float = 2.0
    retryable_errors: list[str] = field(default_factory=lambda: [
        "timeout", "connection_error", "rate_limit", "service_unavailable"
    ])


class BaseTool(ABC):
    """Abstract base class for all tools"""

    def __init__(
        self,
        name: str,
        description: str,
        category: ToolCategory = ToolCategory.DATA_QUERY,
        risk_level: RiskLevel = RiskLevel.LOW,
        requires_confirmation: bool = False,
        timeout_seconds: int = 30,
        retry_policy: Optional[RetryPolicy] = None,
    ):
        self.name = name
        self.description = description
        self.category = category
        self.risk_level = risk_level
        self.requires_confirmation = requires_confirmation
        self.timeout_seconds = timeout_seconds
        self.retry_policy = retry_policy or RetryPolicy()

    @abstractmethod
    def get_parameters_schema(self) -> dict[str, Any]:
        """Return JSON schema for tool parameters"""
        pass

    @abstractmethod
    async def execute(self, **params) -> ToolResult:
        """Execute the tool with given parameters"""
        pass

    async def execute_with_retry(self, **params) -> ToolResult:
        """Execute tool with retry logic"""
        last_error = None
        delay_ms = self.retry_policy.initial_delay_ms

        for attempt in range(self.retry_policy.max_retries + 1):
            try:
                result = await self.execute(**params)
                if result.success:
                    return result

                # Check if error is retryable
                if result.error and any(
                    err in result.error.lower()
                    for err in self.retry_policy.retryable_errors
                ):
                    last_error = result.error
                else:
                    return result  # Non-retryable error

            except Exception as e:
                last_error = str(e)

            # Wait before retry
            if attempt < self.retry_policy.max_retries:
                await asyncio.sleep(delay_ms / 1000)
                delay_ms = min(
                    delay_ms * self.retry_policy.exponential_base,
                    self.retry_policy.max_delay_ms
                )

        return ToolResult(
            tool_name=self.name,
            success=False,
            error=f"Max retries exceeded. Last error: {last_error}",
        )

    def to_openai_function(self) -> dict:
        """Convert to OpenAI function calling format"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.get_parameters_schema(),
        }


class HttpToolAdapter(BaseTool):
    """HTTP-based tool adapter for REST API services"""

    def __init__(
        self,
        name: str,
        description: str,
        base_url: str,
        endpoint: str,
        method: str = "POST",
        headers: Optional[dict[str, str]] = None,
        auth_token: Optional[str] = None,
        parameters_schema: Optional[dict[str, Any]] = None,
        response_mapper: Optional[Callable[[dict], Any]] = None,
        **kwargs,
    ):
        super().__init__(name, description, **kwargs)
        self.base_url = base_url.rstrip("/")
        self.endpoint = endpoint
        self.method = method.upper()
        self.headers = headers or {}
        self.auth_token = auth_token
        self._parameters_schema = parameters_schema or {
            "type": "object",
            "properties": {},
            "required": [],
        }
        self.response_mapper = response_mapper
        self._client: Optional[httpx.AsyncClient] = None

    def get_parameters_schema(self) -> dict[str, Any]:
        return self._parameters_schema

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = self.headers.copy()
            if self.auth_token:
                headers["Authorization"] = f"Bearer {self.auth_token}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self.timeout_seconds,
            )
        return self._client

    async def execute(self, **params) -> ToolResult:
        """Execute HTTP request"""
        start_time = time.time()

        try:
            client = await self._get_client()
            url = self.endpoint

            if self.method == "GET":
                response = await client.get(url, params=params)
            elif self.method == "POST":
                response = await client.post(url, json=params)
            elif self.method == "PUT":
                response = await client.put(url, json=params)
            elif self.method == "DELETE":
                response = await client.delete(url, params=params)
            else:
                return ToolResult(
                    tool_name=self.name,
                    success=False,
                    error=f"Unsupported HTTP method: {self.method}",
                )

            duration_ms = int((time.time() - start_time) * 1000)

            if response.status_code >= 400:
                return ToolResult(
                    tool_name=self.name,
                    success=False,
                    error=f"HTTP {response.status_code}: {response.text[:500]}",
                    duration_ms=duration_ms,
                )

            data = response.json()
            if self.response_mapper:
                data = self.response_mapper(data)

            return ToolResult(
                tool_name=self.name,
                success=True,
                data=data,
                duration_ms=duration_ms,
            )

        except httpx.TimeoutException:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error="Request timeout",
                duration_ms=int((time.time() - start_time) * 1000),
            )
        except httpx.ConnectError as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"Connection error: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000),
            )
        except Exception as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"Unexpected error: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000),
            )

    async def close(self):
        """Close the HTTP client"""
        if self._client:
            await self._client.aclose()
            self._client = None


class FunctionTool(BaseTool):
    """Tool that wraps a Python function"""

    def __init__(
        self,
        name: str,
        description: str,
        func: Callable,
        parameters_schema: dict[str, Any],
        **kwargs,
    ):
        super().__init__(name, description, **kwargs)
        self.func = func
        self._parameters_schema = parameters_schema

    def get_parameters_schema(self) -> dict[str, Any]:
        return self._parameters_schema

    async def execute(self, **params) -> ToolResult:
        """Execute the wrapped function"""
        start_time = time.time()

        try:
            if asyncio.iscoroutinefunction(self.func):
                result = await self.func(**params)
            else:
                result = self.func(**params)

            return ToolResult(
                tool_name=self.name,
                success=True,
                data=result,
                duration_ms=int((time.time() - start_time) * 1000),
            )
        except Exception as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=str(e),
                duration_ms=int((time.time() - start_time) * 1000),
            )


class MockTool(BaseTool):
    """Mock tool for testing and development"""

    def __init__(
        self,
        name: str,
        description: str,
        mock_response: Any = None,
        mock_error: Optional[str] = None,
        mock_delay_ms: int = 0,
        parameters_schema: Optional[dict[str, Any]] = None,
        **kwargs,
    ):
        super().__init__(name, description, **kwargs)
        self.mock_response = mock_response
        self.mock_error = mock_error
        self.mock_delay_ms = mock_delay_ms
        self._parameters_schema = parameters_schema or {
            "type": "object",
            "properties": {},
            "required": [],
        }

    def get_parameters_schema(self) -> dict[str, Any]:
        return self._parameters_schema

    async def execute(self, **params) -> ToolResult:
        """Return mock response"""
        if self.mock_delay_ms > 0:
            await asyncio.sleep(self.mock_delay_ms / 1000)

        if self.mock_error:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=self.mock_error,
                duration_ms=self.mock_delay_ms,
            )

        return ToolResult(
            tool_name=self.name,
            success=True,
            data=self.mock_response,
            duration_ms=self.mock_delay_ms,
            metadata={"mock": True, "params": params},
        )
