"""
Executor role for multi-agent orchestration.

Responsible for invoking tools and services to accomplish sub-goals.
"""

import logging
from collections.abc import Callable
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseRole, RoleContext, RoleOutput, RoleType

logger = logging.getLogger(__name__)


class ToolResult(BaseModel):
    """Result from a tool execution."""

    tool_name: str
    success: bool
    result: Any = None
    error: str | None = None
    duration_ms: float = 0.0


class ExecutorConfig(BaseModel):
    """Configuration for executor role."""

    max_retries: int = Field(2, description="Maximum retries per tool")
    timeout_seconds: float = Field(30.0, description="Timeout per tool call")
    parallel_execution: bool = Field(False, description="Execute independent steps in parallel")


class ExecutorRole(BaseRole):
    """Executor role that invokes tools to accomplish tasks."""

    def __init__(
        self,
        config: ExecutorConfig | None = None,
        tool_registry: dict[str, Callable] | None = None,
    ):
        """Initialize executor role.

        Args:
            config: Executor configuration
            tool_registry: Dictionary mapping tool names to callable functions
        """
        super().__init__(RoleType.EXECUTOR)
        self.executor_config = config or ExecutorConfig()
        self.tool_registry = tool_registry or {}

    def register_tool(self, name: str, func: Callable) -> None:
        """Register a tool for execution.

        Args:
            name: Tool name
            func: Async callable function
        """
        self.tool_registry[name] = func

    async def validate_prerequisites(self, context: RoleContext) -> tuple[bool, list[str]]:
        """Validate executor prerequisites."""
        missing = []

        # Check for execution plan
        if "execution_plan" not in context.accumulated_context:
            missing.append("execution_plan is required from Planner")

        return len(missing) == 0, missing

    async def execute(self, context: RoleContext) -> RoleOutput:
        """Execute the plan steps using registered tools."""
        await self.on_enter(context)

        plan = context.accumulated_context.get("execution_plan", {})
        steps = plan.get("steps", [])

        if not steps:
            return RoleOutput(
                role=self.role_type,
                success=False,
                issues=["No steps to execute"],
                confidence=0.5,
            )

        actions = []
        results = []
        issues = []
        all_success = True

        for step in steps:
            step_id = step.get("step_id", "unknown")
            tool_name = step.get("tool")
            description = step.get("description", "")

            logger.info(f"Executing step {step_id}: {description}")

            if tool_name and tool_name in self.tool_registry:
                # Execute registered tool
                tool_result = await self._execute_tool(
                    tool_name,
                    context,
                    step,
                )
                actions.append(
                    {
                        "type": "tool_call",
                        "step_id": step_id,
                        "tool": tool_name,
                        "success": tool_result.success,
                    }
                )
                results.append(
                    {
                        "step_id": step_id,
                        "tool": tool_name,
                        "result": tool_result.result,
                        "success": tool_result.success,
                    }
                )

                if not tool_result.success:
                    issues.append(f"Step {step_id} failed: {tool_result.error}")
                    all_success = False

            elif tool_name:
                # Tool not registered - simulate execution
                logger.warning(f"Tool {tool_name} not registered, simulating")
                actions.append(
                    {
                        "type": "simulated_call",
                        "step_id": step_id,
                        "tool": tool_name,
                    }
                )
                results.append(
                    {
                        "step_id": step_id,
                        "tool": tool_name,
                        "result": {"simulated": True},
                        "success": True,
                    }
                )
            else:
                # No tool specified - log and continue
                actions.append(
                    {
                        "type": "no_tool",
                        "step_id": step_id,
                        "description": description,
                    }
                )

        output = RoleOutput(
            role=self.role_type,
            success=all_success,
            actions=actions,
            results=results,
            issues=issues,
            confidence=0.9 if all_success else 0.6,
            next_role=RoleType.CRITIC,
            context_updates={
                "execution_results": results,
                "execution_success": all_success,
            },
        )

        await self.on_exit(output)
        return output

    async def _execute_tool(
        self,
        tool_name: str,
        context: RoleContext,
        step: dict[str, Any],
    ) -> ToolResult:
        """Execute a single tool with retry logic."""
        import asyncio
        from datetime import datetime

        tool_func = self.tool_registry[tool_name]
        retries = 0

        while retries <= self.executor_config.max_retries:
            start_time = datetime.utcnow()

            try:
                # Call tool with timeout
                result = await asyncio.wait_for(
                    tool_func(context=context, step=step),
                    timeout=self.executor_config.timeout_seconds,
                )

                duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                return ToolResult(
                    tool_name=tool_name,
                    success=True,
                    result=result,
                    duration_ms=duration_ms,
                )

            except TimeoutError:
                retries += 1
                logger.warning(f"Tool {tool_name} timed out, retry {retries}")

            except Exception as e:
                retries += 1
                logger.warning(f"Tool {tool_name} failed: {e}, retry {retries}")

                if retries > self.executor_config.max_retries:
                    return ToolResult(
                        tool_name=tool_name,
                        success=False,
                        error=str(e),
                        duration_ms=(datetime.utcnow() - start_time).total_seconds() * 1000,
                    )

        return ToolResult(
            tool_name=tool_name,
            success=False,
            error="Max retries exceeded",
        )
