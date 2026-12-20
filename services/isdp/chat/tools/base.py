"""
Base Tool Definitions

Abstract base classes for tool adapters and execution.

Production Features:
- Connection pooling with configurable limits
- Granular timeout configuration (connect/read/write/pool)
- HTTP/2 support for multiplexing
- Retry with HTTP status awareness (5xx, 429)
- Context manager support for proper lifecycle
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


class ToolCategory(StrEnum):
    """Tool category classification"""

    DATA_QUERY = "data_query"
    DATA_MUTATION = "data_mutation"
    ANALYSIS = "analysis"
    GENERATION = "generation"
    VALIDATION = "validation"
    EXECUTION = "execution"


class RiskLevel(StrEnum):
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
    data: Any | None = None
    error: str | None = None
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
    retryable_errors: list[str] = field(
        default_factory=lambda: ["timeout", "connection_error", "rate_limit", "service_unavailable"]
    )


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
        retry_policy: RetryPolicy | None = None,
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
        """Execute tool with retry logic.

        Uses metadata.retryable flag if present, otherwise falls back to
        string matching against retry_policy.retryable_errors.
        """
        last_error = None
        delay_ms = self.retry_policy.initial_delay_ms

        for attempt in range(self.retry_policy.max_retries + 1):
            try:
                result = await self.execute(**params)
                if result.success:
                    return result

                # Check if error is retryable using metadata first
                is_retryable = result.metadata.get("retryable", False)

                # Fall back to string matching if metadata not present
                if not is_retryable and result.error:
                    is_retryable = any(
                        err in result.error.lower() for err in self.retry_policy.retryable_errors
                    )

                if is_retryable:
                    last_error = result.error
                    logger.warning(
                        f"Tool {self.name} retry {attempt + 1}/{self.retry_policy.max_retries + 1}: {result.error}"
                    )
                else:
                    return result  # Non-retryable error

            except Exception as e:
                last_error = str(e)
                logger.warning(f"Tool {self.name} exception retry {attempt + 1}: {e}")

            # Wait before retry
            if attempt < self.retry_policy.max_retries:
                await asyncio.sleep(delay_ms / 1000)
                delay_ms = min(
                    delay_ms * self.retry_policy.exponential_base, self.retry_policy.max_delay_ms
                )

        return ToolResult(
            tool_name=self.name,
            success=False,
            error=f"Max retries exceeded. Last error: {last_error}",
            metadata={"error_type": "max_retries_exceeded"},
        )

    def to_openai_function(self) -> dict:
        """Convert to OpenAI function calling format"""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.get_parameters_schema(),
        }


class HttpToolAdapter(BaseTool):
    """HTTP-based tool adapter for REST API services.

    Production Features:
    - Connection pooling with configurable limits
    - Granular timeout (connect=5s, read=timeout_seconds, write=5s, pool=30s)
    - HTTP/2 multiplexing support
    - Context manager for proper lifecycle management
    """

    def __init__(
        self,
        name: str,
        description: str,
        base_url: str,
        endpoint: str,
        method: str = "POST",
        headers: dict[str, str] | None = None,
        auth_token: str | None = None,
        parameters_schema: dict[str, Any] | None = None,
        response_mapper: Callable[[dict], Any] | None = None,
        connect_timeout: float = 5.0,
        pool_timeout: float = 30.0,
        max_connections: int = 20,
        max_keepalive_connections: int = 10,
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
        self._client: httpx.AsyncClient | None = None

        # Connection pool and timeout configuration
        self._connect_timeout = connect_timeout
        self._pool_timeout = pool_timeout
        self._max_connections = max_connections
        self._max_keepalive_connections = max_keepalive_connections

    def get_parameters_schema(self) -> dict[str, Any]:
        return self._parameters_schema

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = self.headers.copy()
            if self.auth_token:
                headers["Authorization"] = f"Bearer {self.auth_token}"

            # Granular timeout configuration
            timeout = httpx.Timeout(
                connect=self._connect_timeout,
                read=float(self.timeout_seconds),
                write=5.0,
                pool=self._pool_timeout,
            )

            # Connection pool limits
            limits = httpx.Limits(
                max_connections=self._max_connections,
                max_keepalive_connections=self._max_keepalive_connections,
            )

            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=timeout,
                limits=limits,
                http2=True,  # Enable HTTP/2 multiplexing
            )
        return self._client

    async def __aenter__(self):
        """Context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - ensures cleanup."""
        await self.close()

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

            # Enhanced error handling with retryable status codes
            if response.status_code >= 400:
                error_type = "client_error"
                retryable = False

                if response.status_code == 429:
                    error_type = "rate_limit"
                    retryable = True
                elif response.status_code >= 500:
                    error_type = "server_error"
                    retryable = True

                return ToolResult(
                    tool_name=self.name,
                    success=False,
                    error=f"HTTP {response.status_code}: {response.text[:500]}",
                    duration_ms=duration_ms,
                    metadata={
                        "error_type": error_type,
                        "status_code": response.status_code,
                        "retryable": retryable,
                        "endpoint": f"{self.base_url}{self.endpoint}",
                    },
                )

            # Parse JSON response with error handling
            try:
                data = response.json()
            except ValueError as e:
                return ToolResult(
                    tool_name=self.name,
                    success=False,
                    error=f"Invalid JSON response: {str(e)}",
                    duration_ms=duration_ms,
                    metadata={
                        "error_type": "json_decode_error",
                        "response_text": response.text[:200],
                        "endpoint": f"{self.base_url}{self.endpoint}",
                    },
                )

            if self.response_mapper:
                try:
                    data = self.response_mapper(data)
                except Exception as e:
                    return ToolResult(
                        tool_name=self.name,
                        success=False,
                        error=f"Response mapping failed: {str(e)}",
                        duration_ms=duration_ms,
                        metadata={"error_type": "mapping_error"},
                    )

            return ToolResult(
                tool_name=self.name,
                success=True,
                data=data,
                duration_ms=duration_ms,
            )

        except httpx.TimeoutException as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"Request timeout: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000),
                metadata={
                    "error_type": "timeout",
                    "retryable": True,
                    "endpoint": f"{self.base_url}{self.endpoint}",
                },
            )
        except httpx.ConnectError as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"Connection error: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000),
                metadata={
                    "error_type": "connection_error",
                    "retryable": True,
                    "endpoint": f"{self.base_url}{self.endpoint}",
                },
            )
        except Exception as e:
            logger.error(f"Unexpected error in {self.name}: {e}", exc_info=True)
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"Unexpected error: {str(e)}",
                duration_ms=int((time.time() - start_time) * 1000),
                metadata={"error_type": "unexpected_error"},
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
        mock_error: str | None = None,
        mock_delay_ms: int = 0,
        parameters_schema: dict[str, Any] | None = None,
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
