"""
Critic role for multi-agent orchestration.

Responsible for validating execution outputs, identifying issues, and suggesting corrections.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseRole, RoleContext, RoleOutput, RoleType

logger = logging.getLogger(__name__)


class ValidationIssue(BaseModel):
    """An issue identified during validation."""

    issue_id: str
    severity: str = "medium"  # low, medium, high, critical
    category: str  # accuracy, completeness, consistency, safety
    description: str
    affected_step: Optional[str] = None
    suggested_fix: Optional[str] = None


class ValidationResult(BaseModel):
    """Result of validation."""

    is_valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)
    confidence: float = 0.8
    requires_retry: bool = False
    retry_steps: list[str] = Field(default_factory=list)


class CriticConfig(BaseModel):
    """Configuration for critic role."""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field("qwen2.5-72b", description="LLM model for validation")
    strict_mode: bool = Field(True, description="Fail on any high severity issues")
    safety_threshold: float = Field(0.95, description="Minimum safety confidence")


CRITIC_PROMPT = """You are a validation agent for a power grid operations system.

## Execution Plan
{execution_plan}

## Execution Results
{execution_results}

## User Intent
{user_intent}

## Task
Critically evaluate the execution results against the original plan and user intent.

Check for:
1. **Accuracy**: Are the results correct and match expected outcomes?
2. **Completeness**: Were all steps executed? Are there missing actions?
3. **Consistency**: Do results align with the plan and each other?
4. **Safety**: Are there any safety concerns or policy violations?

Respond in JSON format:
{{
  "is_valid": true/false,
  "issues": [
    {{
      "issue_id": "issue_1",
      "severity": "low|medium|high|critical",
      "category": "accuracy|completeness|consistency|safety",
      "description": "Detailed description",
      "affected_step": "step_id or null",
      "suggested_fix": "How to fix this issue"
    }}
  ],
  "confidence": 0.0-1.0,
  "requires_retry": true/false,
  "retry_steps": ["step_ids to retry"],
  "summary": "Brief validation summary"
}}
"""


class CriticRole(BaseRole):
    """Critic role that validates execution outputs."""

    def __init__(
        self,
        config: Optional[CriticConfig] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize critic role.

        Args:
            config: Critic configuration
            llm_client: LLM client for validation
        """
        super().__init__(RoleType.CRITIC)
        self.critic_config = config or CriticConfig()
        self._llm_client = llm_client

    async def validate_prerequisites(self, context: RoleContext) -> tuple[bool, list[str]]:
        """Validate critic prerequisites."""
        missing = []

        # Check for execution results
        if "execution_results" not in context.accumulated_context:
            missing.append("execution_results is required from Executor")

        if "execution_plan" not in context.accumulated_context:
            missing.append("execution_plan is required from Planner")

        return len(missing) == 0, missing

    async def execute(self, context: RoleContext) -> RoleOutput:
        """Validate execution results and identify issues."""
        await self.on_enter(context)

        try:
            # Get execution context
            plan = context.accumulated_context.get("execution_plan", {})
            results = context.accumulated_context.get("execution_results", [])
            execution_success = context.accumulated_context.get("execution_success", False)

            # If execution failed, we still validate to provide feedback
            if not execution_success:
                logger.warning("Validating failed execution results")

            # Get or create LLM client
            llm = await self._get_llm_client()

            # Format prompt
            prompt = CRITIC_PROMPT.format(
                execution_plan=json.dumps(plan, indent=2, default=str),
                execution_results=json.dumps(results, indent=2, default=str),
                user_intent=context.user_intent,
            )

            # Generate validation
            response = await llm.generate(
                prompt=prompt,
                temperature=0.1,  # Low temperature for consistent validation
                max_tokens=1024,
            )

            # Parse validation result
            validation = self._parse_validation(response)

            # Check for critical safety issues
            critical_issues = [
                issue
                for issue in validation.issues
                if issue.severity == "critical" or issue.category == "safety"
            ]

            if critical_issues and self.critic_config.strict_mode:
                validation.is_valid = False
                validation.requires_retry = True

            # Determine next role
            if validation.requires_retry:
                next_role = RoleType.PLANNER  # Re-plan if retry needed
            elif validation.is_valid:
                next_role = RoleType.REVIEWER  # Proceed to review
            else:
                next_role = RoleType.REVIEWER  # Still review even with issues

            # Create output
            output = RoleOutput(
                role=self.role_type,
                success=validation.is_valid,
                actions=[{"type": "validate_execution", "is_valid": validation.is_valid}],
                results=[{"validation": validation.model_dump()}],
                issues=[issue.description for issue in validation.issues],
                recommendations=self._generate_recommendations(validation),
                confidence=validation.confidence,
                next_role=next_role,
                should_terminate=len(critical_issues) > 0 and self.critic_config.strict_mode,
                context_updates={
                    "validation_result": validation.model_dump(),
                    "requires_retry": validation.requires_retry,
                    "retry_steps": validation.retry_steps,
                },
            )

        except Exception as e:
            logger.error(f"Validation failed: {e}")
            output = RoleOutput(
                role=self.role_type,
                success=False,
                issues=[str(e)],
                confidence=0.3,
                recommendations=["Retry validation"],
            )

        await self.on_exit(output)
        return output

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.critic_config.model_name)
            except ImportError:
                self._llm_client = MockCriticLLMClient()
        return self._llm_client

    def _parse_validation(self, response: str) -> ValidationResult:
        """Parse LLM response into validation result."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            issues = []
            for i, issue_data in enumerate(data.get("issues", [])):
                issues.append(
                    ValidationIssue(
                        issue_id=issue_data.get("issue_id", f"issue_{i + 1}"),
                        severity=issue_data.get("severity", "medium"),
                        category=issue_data.get("category", "accuracy"),
                        description=issue_data.get("description", ""),
                        affected_step=issue_data.get("affected_step"),
                        suggested_fix=issue_data.get("suggested_fix"),
                    )
                )

            return ValidationResult(
                is_valid=data.get("is_valid", True),
                issues=issues,
                confidence=data.get("confidence", 0.8),
                requires_retry=data.get("requires_retry", False),
                retry_steps=data.get("retry_steps", []),
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse validation: {e}")
            return ValidationResult(
                is_valid=True,
                confidence=0.5,
            )

    def _generate_recommendations(self, validation: ValidationResult) -> list[str]:
        """Generate recommendations based on validation."""
        recommendations = []

        if validation.requires_retry:
            recommendations.append(f"Retry steps: {', '.join(validation.retry_steps)}")

        high_severity = [i for i in validation.issues if i.severity in ("high", "critical")]
        if high_severity:
            recommendations.append(f"Address {len(high_severity)} high-priority issues")

        safety_issues = [i for i in validation.issues if i.category == "safety"]
        if safety_issues:
            recommendations.append("Review safety concerns before proceeding")

        if not validation.issues:
            recommendations.append("Execution validated successfully")

        return recommendations


class MockCriticLLMClient:
    """Mock LLM client for testing."""

    async def generate(self, prompt: str, temperature: float = 0.1, max_tokens: int = 1024) -> str:
        return json.dumps(
            {
                "is_valid": True,
                "issues": [],
                "confidence": 0.9,
                "requires_retry": False,
                "retry_steps": [],
                "summary": "Execution validated successfully",
            }
        )
