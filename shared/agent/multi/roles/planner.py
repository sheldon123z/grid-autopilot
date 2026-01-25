"""
Planner role for multi-agent orchestration.

Responsible for decomposing tasks, selecting strategies, and creating execution plans.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseRole, RoleContext, RoleOutput, RoleType

logger = logging.getLogger(__name__)


class PlanStep(BaseModel):
    """A single step in a plan."""

    step_id: str
    description: str
    required_capability: str  # query, diagnose, execute, report
    tool: Optional[str] = None
    dependencies: list[str] = Field(default_factory=list)
    estimated_cost: str = "low"  # low, medium, high


class ExecutionPlan(BaseModel):
    """Complete execution plan."""

    plan_id: str
    goal: str
    steps: list[PlanStep]
    strategy: str
    estimated_duration: str = "short"  # short, medium, long


class PlannerConfig(BaseModel):
    """Configuration for planner role."""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field("qwen2.5-72b", description="LLM model for planning")
    max_steps: int = Field(10, description="Maximum steps in a plan")
    enable_parallel: bool = Field(True, description="Allow parallel step execution")


PLANNING_PROMPT = """You are a planning agent for a power grid operations system.

## User Intent
{user_intent}

## Available Capabilities
- query: Retrieve information from databases and services
- diagnose: Analyze faults and anomalies
- execute: Perform actions like scheduling, verification
- report: Generate reports and summaries

## Available Tools
{available_tools}

## Context
{context}

## Task
Create an execution plan with ordered steps. Each step should:
1. Have a clear description
2. Specify the required capability
3. Assign an appropriate tool
4. List any dependencies on previous steps

Respond in JSON format:
{{
  "goal": "Restate the goal clearly",
  "strategy": "Brief strategy description",
  "steps": [
    {{
      "step_id": "step_1",
      "description": "What this step does",
      "required_capability": "query|diagnose|execute|report",
      "tool": "tool_name or null",
      "dependencies": ["step_id of dependencies"]
    }}
  ],
  "estimated_duration": "short|medium|long"
}}
"""


class PlannerRole(BaseRole):
    """Planner role that creates execution plans."""

    def __init__(
        self,
        config: Optional[PlannerConfig] = None,
        llm_client: Optional[Any] = None,
        available_tools: Optional[list[str]] = None,
    ):
        """Initialize planner role.

        Args:
            config: Planner configuration
            llm_client: LLM client for planning
            available_tools: List of available tool names
        """
        super().__init__(RoleType.PLANNER)
        self.planner_config = config or PlannerConfig()
        self._llm_client = llm_client
        self.available_tools = available_tools or [
            "fetch_alarms",
            "query_device",
            "diagnose_fault",
            "generate_schedule",
            "create_ticket",
            "verify_procedure",
            "generate_report",
        ]

    async def validate_prerequisites(self, context: RoleContext) -> tuple[bool, list[str]]:
        """Validate planner prerequisites."""
        missing = []

        if not context.user_intent:
            missing.append("user_intent is required")

        return len(missing) == 0, missing

    async def execute(self, context: RoleContext) -> RoleOutput:
        """Create an execution plan for the user intent."""
        await self.on_enter(context)

        try:
            # Get or create LLM client
            llm = await self._get_llm_client()

            # Format prompt
            prompt = PLANNING_PROMPT.format(
                user_intent=context.user_intent,
                available_tools=", ".join(self.available_tools),
                context=json.dumps(context.accumulated_context, indent=2, default=str),
            )

            # Generate plan
            response = await llm.generate(
                prompt=prompt,
                temperature=0.2,
                max_tokens=1024,
            )

            # Parse plan
            plan = self._parse_plan(response, context)

            # Create output
            output = RoleOutput(
                role=self.role_type,
                success=True,
                actions=[{"type": "create_plan", "plan_id": plan.plan_id}],
                results=[{"plan": plan.model_dump()}],
                recommendations=[
                    f"Execute {len(plan.steps)} steps",
                    f"Strategy: {plan.strategy}",
                ],
                confidence=0.85,
                next_role=RoleType.EXECUTOR,
                context_updates={"execution_plan": plan.model_dump()},
            )

        except Exception as e:
            logger.error(f"Planning failed: {e}")
            output = RoleOutput(
                role=self.role_type,
                success=False,
                issues=[str(e)],
                confidence=0.3,
                recommendations=["Retry with simplified goal"],
            )

        await self.on_exit(output)
        return output

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.planner_config.model_name)
            except ImportError:
                self._llm_client = MockLLMClient()
        return self._llm_client

    def _parse_plan(self, response: str, context: RoleContext) -> ExecutionPlan:
        """Parse LLM response into execution plan."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            steps = []
            for i, step_data in enumerate(data.get("steps", [])[: self.planner_config.max_steps]):
                steps.append(
                    PlanStep(
                        step_id=step_data.get("step_id", f"step_{i + 1}"),
                        description=step_data.get("description", ""),
                        required_capability=step_data.get("required_capability", "query"),
                        tool=step_data.get("tool"),
                        dependencies=step_data.get("dependencies", []),
                    )
                )

            return ExecutionPlan(
                plan_id=f"plan_{context.task_id}",
                goal=data.get("goal", context.user_intent),
                steps=steps,
                strategy=data.get("strategy", "Sequential execution"),
                estimated_duration=data.get("estimated_duration", "medium"),
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse plan: {e}")
            # Return default plan
            return ExecutionPlan(
                plan_id=f"plan_{context.task_id}",
                goal=context.user_intent,
                steps=[
                    PlanStep(
                        step_id="step_1",
                        description="Analyze the request",
                        required_capability="query",
                    ),
                    PlanStep(
                        step_id="step_2",
                        description="Execute primary action",
                        required_capability="execute",
                        dependencies=["step_1"],
                    ),
                ],
                strategy="Default sequential plan",
            )


class MockLLMClient:
    """Mock LLM client for testing."""

    async def generate(self, prompt: str, temperature: float = 0.2, max_tokens: int = 1024) -> str:
        return json.dumps(
            {
                "goal": "Execute the requested operation",
                "strategy": "Query information, then execute actions",
                "steps": [
                    {
                        "step_id": "step_1",
                        "description": "Gather required information",
                        "required_capability": "query",
                        "tool": "fetch_alarms",
                        "dependencies": [],
                    },
                    {
                        "step_id": "step_2",
                        "description": "Analyze and diagnose",
                        "required_capability": "diagnose",
                        "tool": "diagnose_fault",
                        "dependencies": ["step_1"],
                    },
                    {
                        "step_id": "step_3",
                        "description": "Generate result",
                        "required_capability": "report",
                        "tool": "generate_report",
                        "dependencies": ["step_2"],
                    },
                ],
                "estimated_duration": "medium",
            }
        )
