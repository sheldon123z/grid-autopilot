"""
Multi-agent orchestration tool for chat agent integration.
"""

import os
import time
from typing import Any, Optional

from services.isdp.chat.tools.base import BaseTool, ToolCategory, RiskLevel, ToolResult
from shared.agent.multi.orchestrator.graph import MultiAgentOrchestrator


class MultiAgentOrchestrateTool(BaseTool):
    """Tool wrapper for multi-agent orchestration."""

    def __init__(self, orchestrator: Optional[MultiAgentOrchestrator] = None):
        super().__init__(
            name="multi_agent_orchestrate",
            description="Use multi-agent orchestration for complex tasks.",
            category=ToolCategory.ANALYSIS,
            risk_level=RiskLevel.MEDIUM,
            timeout_seconds=120,
        )
        self._orchestrator = orchestrator or MultiAgentOrchestrator()

    def get_parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_intent": {
                    "type": "string",
                    "description": "User intent or task description",
                },
                "context": {
                    "type": "object",
                    "description": "Optional context for the orchestration",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional session identifier",
                },
            },
            "required": ["user_intent"],
        }

    async def execute(
        self,
        user_intent: str,
        context: Optional[dict[str, Any]] = None,
        session_id: Optional[str] = None,
    ) -> ToolResult:
        if os.getenv("FEATURE_MULTI_AGENT", "true").lower() not in {"1", "true", "yes"}:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error="Multi-agent orchestration is disabled",
            )
        start_time = time.time()
        try:
            state = await self._orchestrator.run(
                user_intent=user_intent,
                context=context,
                session_id=session_id,
            )
            return ToolResult(
                tool_name=self.name,
                success=True,
                data=state,
                duration_ms=int((time.time() - start_time) * 1000),
            )
        except Exception as exc:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=str(exc),
                duration_ms=int((time.time() - start_time) * 1000),
            )
