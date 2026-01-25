"""
Rule-based scorer for deterministic evaluation.

Checks required fields, format compliance, constraint satisfaction,
and precision/recall metrics.
"""

import logging
import re
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..models.scenario import Scenario
from .base import BaseScorer, DimensionScore, ScoringResult

logger = logging.getLogger(__name__)


class RuleScorerConfig(BaseModel):
    """Configuration for rule-based scorer."""

    check_required_fields: bool = Field(True, description="Check for required fields")
    check_constraints: bool = Field(True, description="Check constraint satisfaction")
    check_format: bool = Field(True, description="Check format compliance")
    strict_matching: bool = Field(False, description="Use strict string matching")


class RuleBasedScorer(BaseScorer):
    """Scorer that uses deterministic rules to evaluate outputs."""

    def __init__(self, config: Optional[RuleScorerConfig] = None):
        """Initialize rule-based scorer.

        Args:
            config: Configuration for the scorer
        """
        self.config = config or RuleScorerConfig()

    @property
    def name(self) -> str:
        return "rule_based"

    def _check_required_fields(
        self,
        agent_output: dict[str, Any],
        required_fields: list[str],
    ) -> tuple[float, list[str]]:
        """Check presence of required fields.

        Returns:
            Tuple of (score, list of missing fields)
        """
        if not required_fields:
            return 1.0, []

        missing = []
        output_str = str(agent_output).lower()

        for field in required_fields:
            field_lower = field.lower()
            # Check if field name appears in output
            if field_lower not in output_str:
                # Also check for common variations
                variations = [
                    field_lower.replace("_", " "),
                    field_lower.replace("_", "-"),
                ]
                if not any(v in output_str for v in variations):
                    missing.append(field)

        if not missing:
            return 1.0, []

        score = 1.0 - (len(missing) / len(required_fields))
        return max(0.0, score), missing

    def _check_constraints(
        self,
        agent_output: dict[str, Any],
        constraints: list[str],
    ) -> tuple[float, list[str]]:
        """Check constraint satisfaction.

        Returns:
            Tuple of (score, list of violated constraints)
        """
        if not constraints:
            return 1.0, []

        violated = []
        output_str = str(agent_output).lower()

        for constraint in constraints:
            # Parse constraint (simple keyword-based for now)
            constraint_lower = constraint.lower()

            # Check for "must" constraints
            if "must" in constraint_lower:
                # Extract the key requirement
                must_match = re.search(r"must\s+(\w+)", constraint_lower)
                if must_match:
                    key_word = must_match.group(1)
                    if key_word not in output_str:
                        violated.append(constraint)

            # Check for "must not" constraints
            elif "must not" in constraint_lower or "should not" in constraint_lower:
                not_match = re.search(r"(?:must not|should not)\s+(\w+)", constraint_lower)
                if not_match:
                    forbidden_word = not_match.group(1)
                    if forbidden_word in output_str:
                        violated.append(constraint)

        if not violated:
            return 1.0, []

        score = 1.0 - (len(violated) / len(constraints))
        return max(0.0, score), violated

    def _calculate_precision_recall(
        self,
        agent_output: dict[str, Any],
        expected: dict[str, Any],
    ) -> tuple[float, float]:
        """Calculate precision and recall for key elements.

        Returns:
            Tuple of (precision, recall)
        """
        # Extract key elements from expected output
        expected_elements = set()
        if "recommendations" in expected:
            for rec in expected.get("recommendations", []):
                # Extract key words from recommendation
                words = set(re.findall(r"\b\w{4,}\b", str(rec).lower()))
                expected_elements.update(words)

        if "diagnosis" in expected and expected["diagnosis"]:
            words = set(re.findall(r"\b\w{4,}\b", str(expected["diagnosis"]).lower()))
            expected_elements.update(words)

        if not expected_elements:
            return 1.0, 1.0

        # Extract elements from agent output
        agent_str = str(agent_output).lower()
        agent_elements = set(re.findall(r"\b\w{4,}\b", agent_str))

        # Calculate precision and recall
        true_positives = len(expected_elements.intersection(agent_elements))

        if agent_elements:
            precision = true_positives / len(agent_elements) if agent_elements else 0.0
        else:
            precision = 0.0

        if expected_elements:
            recall = true_positives / len(expected_elements)
        else:
            recall = 1.0

        return precision, recall

    async def score(
        self,
        scenario: Scenario,
        agent_output: dict[str, Any],
        reference_output: Optional[dict[str, Any]] = None,
    ) -> ScoringResult:
        """Score agent output using deterministic rules."""
        dimension_scores = []
        metadata: dict[str, Any] = {"scorer": self.name}

        # Check required fields
        if self.config.check_required_fields:
            field_score, missing = self._check_required_fields(
                agent_output, scenario.expected.required_fields
            )
            dimension_scores.append(
                DimensionScore(
                    dimension="field_completeness",
                    score=field_score,
                    weight=0.3,
                    justification=(
                        f"Missing fields: {missing}" if missing else "All required fields present"
                    ),
                    passed=field_score >= 0.8,
                )
            )
            metadata["missing_fields"] = missing

        # Check constraints
        if self.config.check_constraints:
            constraint_score, violated = self._check_constraints(
                agent_output, scenario.expected.constraints
            )
            dimension_scores.append(
                DimensionScore(
                    dimension="constraint_satisfaction",
                    score=constraint_score,
                    weight=0.4,
                    justification=(
                        f"Violated: {violated}" if violated else "All constraints satisfied"
                    ),
                    passed=constraint_score >= 0.8,
                )
            )
            metadata["violated_constraints"] = violated

        # Calculate precision/recall
        expected_dict = scenario.expected.model_dump()
        precision, recall = self._calculate_precision_recall(agent_output, expected_dict)
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        dimension_scores.append(
            DimensionScore(
                dimension="content_coverage",
                score=f1,
                weight=0.3,
                justification=f"Precision: {precision:.2f}, Recall: {recall:.2f}",
                passed=f1 >= 0.6,
            )
        )
        metadata["precision"] = precision
        metadata["recall"] = recall
        metadata["f1"] = f1

        # Calculate overall score
        total_weight = sum(d.weight for d in dimension_scores)
        if total_weight > 0:
            overall_score = sum(d.score * d.weight for d in dimension_scores) / total_weight
        else:
            overall_score = 0.0

        # Check for critical failures
        critical_failures = []
        if "safety" in scenario.rubric.critical_dimensions:
            # Check for safety-related terms in violated constraints
            violated = metadata.get("violated_constraints", [])
            safety_violations = [
                v for v in violated if "safety" in v.lower() or "must not" in v.lower()
            ]
            if safety_violations:
                critical_failures.append("safety_constraint_violated")

        passed = overall_score >= 0.7 and len(critical_failures) == 0

        return ScoringResult(
            scenario_id=scenario.id,
            overall_score=overall_score,
            passed=passed,
            dimension_scores=dimension_scores,
            critical_failures=critical_failures,
            hallucinations=[],
            metadata=metadata,
        )
