"""
Prompt optimizer for improving prompts based on feedback.

Generates prompt improvements and manages A/B testing.
"""

import json
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from .aggregator import TemplateMetrics

logger = logging.getLogger(__name__)


class PromptStatus(str, Enum):
    """Status of a prompt version."""

    DRAFT = "draft"
    TESTING = "testing"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    ROLLED_BACK = "rolled_back"


class PromptVersion(BaseModel):
    """A version of a prompt template."""

    version_id: str
    template_id: str
    version_number: int
    prompt_text: str
    status: PromptStatus = PromptStatus.DRAFT
    created_at: datetime = Field(default_factory=datetime.utcnow)
    activated_at: Optional[datetime] = None
    parent_version_id: Optional[str] = None
    performance_delta: Optional[float] = None
    change_summary: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ImprovementSuggestion(BaseModel):
    """A suggested prompt improvement."""

    suggestion_id: str
    template_id: str
    current_version_id: str
    suggested_prompt: str
    change_description: str
    expected_improvement: float
    based_on_corrections: list[dict[str, str]] = Field(default_factory=list)
    confidence: float = 0.7


class ABTestConfig(BaseModel):
    """Configuration for A/B testing."""

    test_id: str
    control_version_id: str
    variant_version_id: str
    traffic_split: float = 0.5  # Percentage going to variant
    min_samples: int = 100
    duration_days: int = 7
    success_threshold: float = 0.05  # 5% improvement to succeed


class PromptOptimizerConfig(BaseModel):
    """Configuration for prompt optimizer."""

    model_config = {"protected_namespaces": ()}

    model_name: str = Field("qwen2.5-72b", description="LLM for generating improvements")
    min_improvement_threshold: float = Field(0.05, description="Min improvement to suggest")
    max_versions_per_template: int = Field(10, description="Max versions to keep")


IMPROVEMENT_PROMPT = """You are a prompt engineering expert. Analyze the following prompt template and suggest improvements based on user feedback patterns.

## Current Prompt Template
{current_prompt}

## Performance Metrics
- Average Rating: {avg_rating}/5
- Correction Rate: {correction_rate:.1%}
- Rejection Rate: {rejection_rate:.1%}

## Common Corrections
{corrections}

## Common Issues
{issues}

## Task
Generate an improved version of the prompt that addresses the identified issues.

Focus on:
1. Clarity and specificity
2. Better handling of edge cases
3. Reducing ambiguity
4. Improving output format

Respond in JSON format:
{{
  "improved_prompt": "The improved prompt text...",
  "change_description": "Brief description of changes made",
  "expected_improvement": 0.0-1.0,
  "key_changes": ["Change 1", "Change 2"]
}}
"""


class PromptOptimizer:
    """Optimizes prompts based on aggregated feedback.

    Generates improvement suggestions and manages prompt versions.
    """

    def __init__(
        self,
        config: Optional[PromptOptimizerConfig] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize prompt optimizer.

        Args:
            config: Optimizer configuration
            llm_client: LLM client for generating improvements
        """
        self.config = config or PromptOptimizerConfig()
        self._llm_client = llm_client
        self._versions: dict[str, list[PromptVersion]] = {}
        self._ab_tests: dict[str, ABTestConfig] = {}

    async def generate_improvement(
        self,
        template_id: str,
        current_prompt: str,
        metrics: TemplateMetrics,
        correction_examples: list[dict[str, str]],
        issues: list[str],
    ) -> Optional[ImprovementSuggestion]:
        """Generate a prompt improvement suggestion.

        Args:
            template_id: Template identifier
            current_prompt: Current prompt text
            metrics: Performance metrics for the template
            correction_examples: Examples of user corrections
            issues: Common issues identified

        Returns:
            Improvement suggestion or None if not needed
        """
        # Check if improvement is needed
        if not metrics.is_underperforming:
            logger.info(f"Template {template_id} is performing well, no improvement needed")
            return None

        try:
            llm = await self._get_llm_client()

            # Format corrections
            corrections_text = "\n".join(
                f"- Original: {c.get('original', '')[:100]}\n  Corrected: {c.get('corrected', '')[:100]}"
                for c in correction_examples[:5]
            )

            # Format prompt
            prompt = IMPROVEMENT_PROMPT.format(
                current_prompt=current_prompt,
                avg_rating=metrics.avg_rating,
                correction_rate=metrics.correction_rate,
                rejection_rate=metrics.rejection_rate,
                corrections=corrections_text or "No corrections available",
                issues=", ".join(issues) or "No specific issues identified",
            )

            # Generate improvement
            response = await llm.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=2048,
            )

            # Parse response
            suggestion = self._parse_improvement(
                template_id,
                self._get_current_version_id(template_id),
                response,
                correction_examples,
            )

            if (
                suggestion
                and suggestion.expected_improvement >= self.config.min_improvement_threshold
            ):
                return suggestion

            return None

        except Exception as e:
            logger.error(f"Failed to generate improvement: {e}")
            return None

    def create_version(
        self,
        template_id: str,
        prompt_text: str,
        parent_version_id: Optional[str] = None,
        change_summary: Optional[str] = None,
    ) -> PromptVersion:
        """Create a new prompt version.

        Args:
            template_id: Template identifier
            prompt_text: New prompt text
            parent_version_id: Parent version ID
            change_summary: Summary of changes

        Returns:
            Created version
        """
        if template_id not in self._versions:
            self._versions[template_id] = []

        version_number = len(self._versions[template_id]) + 1

        version = PromptVersion(
            version_id=f"pv_{uuid.uuid4().hex[:12]}",
            template_id=template_id,
            version_number=version_number,
            prompt_text=prompt_text,
            parent_version_id=parent_version_id,
            change_summary=change_summary,
        )

        self._versions[template_id].append(version)

        # Cleanup old versions if needed
        self._cleanup_old_versions(template_id)

        logger.info(f"Created prompt version {version.version_id} for template {template_id}")
        return version

    def activate_version(
        self,
        version_id: str,
        performance_delta: Optional[float] = None,
    ) -> Optional[PromptVersion]:
        """Activate a prompt version.

        Args:
            version_id: Version to activate
            performance_delta: Performance improvement over previous

        Returns:
            Activated version or None if not found
        """
        for template_versions in self._versions.values():
            for version in template_versions:
                if version.version_id == version_id:
                    # Deprecate current active version
                    for v in template_versions:
                        if v.status == PromptStatus.ACTIVE:
                            v.status = PromptStatus.DEPRECATED

                    # Activate new version
                    version.status = PromptStatus.ACTIVE
                    version.activated_at = datetime.utcnow()
                    version.performance_delta = performance_delta

                    logger.info(f"Activated prompt version {version_id}")
                    return version

        return None

    def rollback_version(self, template_id: str) -> Optional[PromptVersion]:
        """Rollback to previous version.

        Args:
            template_id: Template to rollback

        Returns:
            Rolled back version or None
        """
        if template_id not in self._versions:
            return None

        versions = self._versions[template_id]

        # Find current active and previous version
        active_version = None
        previous_version = None

        for version in sorted(versions, key=lambda v: v.version_number, reverse=True):
            if version.status == PromptStatus.ACTIVE:
                active_version = version
            elif version.status == PromptStatus.DEPRECATED and not previous_version:
                previous_version = version

        if active_version and previous_version:
            active_version.status = PromptStatus.ROLLED_BACK
            previous_version.status = PromptStatus.ACTIVE
            previous_version.activated_at = datetime.utcnow()

            logger.info(
                f"Rolled back template {template_id} to version {previous_version.version_id}"
            )
            return previous_version

        return None

    def create_ab_test(
        self,
        control_version_id: str,
        variant_version_id: str,
        traffic_split: float = 0.5,
        min_samples: int = 100,
        duration_days: int = 7,
    ) -> ABTestConfig:
        """Create an A/B test between two versions.

        Args:
            control_version_id: Control version
            variant_version_id: Variant version
            traffic_split: Traffic percentage to variant
            min_samples: Minimum samples required
            duration_days: Test duration

        Returns:
            A/B test configuration
        """
        test = ABTestConfig(
            test_id=f"ab_{uuid.uuid4().hex[:8]}",
            control_version_id=control_version_id,
            variant_version_id=variant_version_id,
            traffic_split=traffic_split,
            min_samples=min_samples,
            duration_days=duration_days,
        )

        self._ab_tests[test.test_id] = test

        # Update version statuses
        for template_versions in self._versions.values():
            for version in template_versions:
                if version.version_id == variant_version_id:
                    version.status = PromptStatus.TESTING

        logger.info(f"Created A/B test {test.test_id}")
        return test

    def get_version_history(self, template_id: str) -> list[PromptVersion]:
        """Get version history for a template.

        Args:
            template_id: Template identifier

        Returns:
            List of versions sorted by version number
        """
        if template_id not in self._versions:
            return []

        return sorted(
            self._versions[template_id],
            key=lambda v: v.version_number,
        )

    def get_active_version(self, template_id: str) -> Optional[PromptVersion]:
        """Get active version for a template.

        Args:
            template_id: Template identifier

        Returns:
            Active version or None
        """
        if template_id not in self._versions:
            return None

        for version in self._versions[template_id]:
            if version.status == PromptStatus.ACTIVE:
                return version

        return None

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.config.model_name)
            except ImportError:
                self._llm_client = MockOptimizerLLMClient()
        return self._llm_client

    def _get_current_version_id(self, template_id: str) -> str:
        """Get current version ID for a template."""
        version = self.get_active_version(template_id)
        return version.version_id if version else "unknown"

    def _parse_improvement(
        self,
        template_id: str,
        current_version_id: str,
        response: str,
        corrections: list[dict[str, str]],
    ) -> Optional[ImprovementSuggestion]:
        """Parse LLM response into improvement suggestion."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            return ImprovementSuggestion(
                suggestion_id=f"sug_{uuid.uuid4().hex[:8]}",
                template_id=template_id,
                current_version_id=current_version_id,
                suggested_prompt=data.get("improved_prompt", ""),
                change_description=data.get("change_description", ""),
                expected_improvement=data.get("expected_improvement", 0.0),
                based_on_corrections=corrections[:5],
                confidence=0.7,
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse improvement: {e}")
            return None

    def _cleanup_old_versions(self, template_id: str) -> None:
        """Clean up old versions to stay within limit."""
        if template_id not in self._versions:
            return

        versions = self._versions[template_id]
        if len(versions) <= self.config.max_versions_per_template:
            return

        # Keep active and testing versions, remove oldest deprecated
        to_keep = []
        to_remove = []

        for version in versions:
            if version.status in (PromptStatus.ACTIVE, PromptStatus.TESTING):
                to_keep.append(version)
            else:
                to_remove.append(version)

        # Sort to_remove by version number and keep newest
        to_remove.sort(key=lambda v: v.version_number)
        keep_count = self.config.max_versions_per_template - len(to_keep)
        to_keep.extend(to_remove[-keep_count:] if keep_count > 0 else [])

        self._versions[template_id] = to_keep


class MockOptimizerLLMClient:
    """Mock LLM client for testing."""

    async def generate(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2048) -> str:
        return json.dumps(
            {
                "improved_prompt": "Improved version of the prompt with clearer instructions.",
                "change_description": "Added explicit output format and clarified edge cases",
                "expected_improvement": 0.15,
                "key_changes": [
                    "Added output format specification",
                    "Clarified handling of edge cases",
                    "Improved examples",
                ],
            }
        )
