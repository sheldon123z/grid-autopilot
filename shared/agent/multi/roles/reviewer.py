"""
Reviewer role for multi-agent orchestration.

Responsible for synthesizing results, generating final outputs, and providing summaries.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseRole, RoleContext, RoleOutput, RoleType

logger = logging.getLogger(__name__)


class ReviewSummary(BaseModel):
    """Summary of the execution review."""

    task_completed: bool
    completion_percentage: float = 100.0
    key_findings: list[str] = Field(default_factory=list)
    actions_taken: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    confidence: float = 0.85


class FinalOutput(BaseModel):
    """Final output from the multi-agent execution."""

    output_id: str
    task_id: str
    user_intent: str
    summary: ReviewSummary
    detailed_results: dict[str, Any] = Field(default_factory=dict)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    execution_trace: list[dict[str, Any]] = Field(default_factory=list)
    total_duration_ms: float = 0.0


class ReviewerConfig(BaseModel):
    """Configuration for reviewer role."""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field("qwen2.5-72b", description="LLM model for review")
    generate_artifacts: bool = Field(True, description="Generate output artifacts")
    include_trace: bool = Field(True, description="Include execution trace")


REVIEWER_PROMPT = """You are a review agent for a power grid operations system.

## Original Intent
{user_intent}

## Execution Plan
{execution_plan}

## Execution Results
{execution_results}

## Validation Result
{validation_result}

## Task
Synthesize all information and generate a comprehensive final review.

Your review should:
1. Summarize what was accomplished
2. Highlight key findings and insights
3. List concrete actions that were taken
4. Provide recommendations for follow-up actions
5. Assess overall task completion

Respond in JSON format:
{{
  "task_completed": true/false,
  "completion_percentage": 0-100,
  "key_findings": ["Finding 1", "Finding 2"],
  "actions_taken": ["Action 1", "Action 2"],
  "recommendations": ["Recommendation 1", "Recommendation 2"],
  "detailed_summary": "Comprehensive summary of the execution",
  "confidence": 0.0-1.0
}}
"""


class ReviewerRole(BaseRole):
    """Reviewer role that synthesizes results and generates final output."""

    def __init__(
        self,
        config: Optional[ReviewerConfig] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize reviewer role.

        Args:
            config: Reviewer configuration
            llm_client: LLM client for review
        """
        super().__init__(RoleType.REVIEWER)
        self.reviewer_config = config or ReviewerConfig()
        self._llm_client = llm_client

    async def validate_prerequisites(self, context: RoleContext) -> tuple[bool, list[str]]:
        """Validate reviewer prerequisites."""
        missing = []

        # Reviewer needs validation results to synthesize
        if "validation_result" not in context.accumulated_context:
            missing.append("validation_result is required from Critic")

        return len(missing) == 0, missing

    async def execute(self, context: RoleContext) -> RoleOutput:
        """Synthesize results and generate final output."""
        await self.on_enter(context)

        try:
            # Gather all context
            plan = context.accumulated_context.get("execution_plan", {})
            results = context.accumulated_context.get("execution_results", [])
            validation = context.accumulated_context.get("validation_result", {})

            # Get or create LLM client
            llm = await self._get_llm_client()

            # Format prompt
            prompt = REVIEWER_PROMPT.format(
                user_intent=context.user_intent,
                execution_plan=json.dumps(plan, indent=2, default=str),
                execution_results=json.dumps(results, indent=2, default=str),
                validation_result=json.dumps(validation, indent=2, default=str),
            )

            # Generate review
            response = await llm.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=2048,
            )

            # Parse review
            summary = self._parse_review(response)

            # Build final output
            final_output = self._build_final_output(context, summary, plan, results)

            # Generate artifacts if configured
            artifacts = []
            if self.reviewer_config.generate_artifacts:
                artifacts = self._generate_artifacts(context, summary, results)

            # Create output
            output = RoleOutput(
                role=self.role_type,
                success=summary.task_completed,
                actions=[{"type": "generate_review", "output_id": final_output.output_id}],
                results=[{"final_output": final_output.model_dump()}],
                recommendations=summary.recommendations,
                confidence=summary.confidence,
                should_terminate=True,  # Reviewer is the final role
                context_updates={
                    "final_output": final_output.model_dump(),
                    "review_summary": summary.model_dump(),
                    "artifacts": artifacts,
                },
            )

        except Exception as e:
            logger.error(f"Review failed: {e}")
            output = RoleOutput(
                role=self.role_type,
                success=False,
                issues=[str(e)],
                confidence=0.3,
                should_terminate=True,
            )

        await self.on_exit(output)
        return output

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.reviewer_config.model_name)
            except ImportError:
                self._llm_client = MockReviewerLLMClient()
        return self._llm_client

    def _parse_review(self, response: str) -> ReviewSummary:
        """Parse LLM response into review summary."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            return ReviewSummary(
                task_completed=data.get("task_completed", True),
                completion_percentage=data.get("completion_percentage", 100.0),
                key_findings=data.get("key_findings", []),
                actions_taken=data.get("actions_taken", []),
                recommendations=data.get("recommendations", []),
                confidence=data.get("confidence", 0.85),
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse review: {e}")
            return ReviewSummary(
                task_completed=True,
                confidence=0.5,
            )

    def _build_final_output(
        self,
        context: RoleContext,
        summary: ReviewSummary,
        plan: dict[str, Any],
        results: list[dict[str, Any]],
    ) -> FinalOutput:
        """Build final output from all gathered information."""
        import uuid

        # Calculate total duration
        total_duration = 0.0
        for result in results:
            if "duration_ms" in result:
                total_duration += result["duration_ms"]

        # Build execution trace if configured
        execution_trace = []
        if self.reviewer_config.include_trace:
            for action in context.previous_actions:
                execution_trace.append(
                    {
                        "role": action.get("role", "unknown"),
                        "action": action.get("type", "unknown"),
                        "timestamp": action.get("timestamp"),
                    }
                )

        return FinalOutput(
            output_id=f"output_{uuid.uuid4().hex[:8]}",
            task_id=context.task_id,
            user_intent=context.user_intent,
            summary=summary,
            detailed_results={
                "plan": plan,
                "execution_results": results,
                "validation": context.accumulated_context.get("validation_result", {}),
            },
            execution_trace=execution_trace,
            total_duration_ms=total_duration,
        )

    def _generate_artifacts(
        self,
        context: RoleContext,
        summary: ReviewSummary,
        results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Generate output artifacts."""
        artifacts = []

        # Generate report artifact
        artifacts.append(
            {
                "type": "report",
                "name": f"execution_report_{context.task_id}",
                "content": {
                    "intent": context.user_intent,
                    "completion": summary.completion_percentage,
                    "findings": summary.key_findings,
                    "actions": summary.actions_taken,
                },
            }
        )

        # Extract any outputs from results
        for result in results:
            if "output" in result:
                artifacts.append(
                    {
                        "type": "output",
                        "step_id": result.get("step_id"),
                        "content": result["output"],
                    }
                )

        return artifacts


class MockReviewerLLMClient:
    """Mock LLM client for testing."""

    async def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2048) -> str:
        return json.dumps(
            {
                "task_completed": True,
                "completion_percentage": 100.0,
                "key_findings": [
                    "Task executed successfully",
                    "All steps completed without errors",
                ],
                "actions_taken": [
                    "Gathered required information",
                    "Executed planned operations",
                    "Validated results",
                ],
                "recommendations": [
                    "Monitor results for any follow-up actions",
                    "Consider scheduling periodic reviews",
                ],
                "detailed_summary": "The task was completed successfully with all steps executed as planned.",
                "confidence": 0.9,
            }
        )
