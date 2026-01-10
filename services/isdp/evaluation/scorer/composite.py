"""
Composite scorer that combines multiple scorers.

Supports weighted combination of LLM-as-Judge and rule-based scoring,
with configurable dimension weighting.
"""

import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseScorer, DimensionScore, ScoringResult
from .llm_judge import LLMJudgeScorer
from .rule_scorer import RuleBasedScorer
from ..models.scenario import Scenario

logger = logging.getLogger(__name__)


class CompositeScorerConfig(BaseModel):
    """Configuration for composite scorer."""

    llm_weight: float = Field(0.6, ge=0.0, le=1.0, description="Weight for LLM judge scores")
    rule_weight: float = Field(0.4, ge=0.0, le=1.0, description="Weight for rule-based scores")
    require_both: bool = Field(True, description="Require both scorers to pass")
    use_llm_for_semantic: bool = Field(True, description="Use LLM for semantic dimensions")
    use_rules_for_deterministic: bool = Field(True, description="Use rules for deterministic checks")


class CompositeScorer(BaseScorer):
    """Scorer that combines LLM and rule-based evaluation."""

    def __init__(
        self,
        config: Optional[CompositeScorerConfig] = None,
        llm_scorer: Optional[LLMJudgeScorer] = None,
        rule_scorer: Optional[RuleBasedScorer] = None,
    ):
        """Initialize composite scorer.

        Args:
            config: Configuration for score combination
            llm_scorer: Optional pre-configured LLM scorer
            rule_scorer: Optional pre-configured rule scorer
        """
        self.config = config or CompositeScorerConfig()
        self._llm_scorer = llm_scorer or LLMJudgeScorer()
        self._rule_scorer = rule_scorer or RuleBasedScorer()

    @property
    def name(self) -> str:
        return "composite"

    def _merge_dimension_scores(
        self,
        llm_scores: list[DimensionScore],
        rule_scores: list[DimensionScore],
    ) -> list[DimensionScore]:
        """Merge dimension scores from both scorers."""
        merged: dict[str, DimensionScore] = {}

        # Add LLM scores with weight
        for score in llm_scores:
            weighted_score = score.score * self.config.llm_weight
            merged[f"llm_{score.dimension}"] = DimensionScore(
                dimension=f"llm_{score.dimension}",
                score=score.score,
                weight=score.weight * self.config.llm_weight,
                justification=f"[LLM] {score.justification}",
                passed=score.passed,
            )

        # Add rule scores with weight
        for score in rule_scores:
            merged[f"rule_{score.dimension}"] = DimensionScore(
                dimension=f"rule_{score.dimension}",
                score=score.score,
                weight=score.weight * self.config.rule_weight,
                justification=f"[Rule] {score.justification}",
                passed=score.passed,
            )

        return list(merged.values())

    async def score(
        self,
        scenario: Scenario,
        agent_output: dict[str, Any],
        reference_output: Optional[dict[str, Any]] = None,
    ) -> ScoringResult:
        """Score agent output using both LLM and rule-based evaluation."""
        # Run both scorers
        llm_result: Optional[ScoringResult] = None
        rule_result: Optional[ScoringResult] = None

        if self.config.use_llm_for_semantic:
            try:
                llm_result = await self._llm_scorer.score(
                    scenario, agent_output, reference_output
                )
            except Exception as e:
                logger.error(f"LLM scoring failed: {e}")

        if self.config.use_rules_for_deterministic:
            try:
                rule_result = await self._rule_scorer.score(
                    scenario, agent_output, reference_output
                )
            except Exception as e:
                logger.error(f"Rule scoring failed: {e}")

        # Handle cases where one scorer failed
        if llm_result is None and rule_result is None:
            return ScoringResult(
                scenario_id=scenario.id,
                overall_score=0.0,
                passed=False,
                dimension_scores=[],
                critical_failures=["all_scorers_failed"],
                hallucinations=[],
                metadata={"error": "Both scorers failed"},
            )

        if llm_result is None:
            return rule_result

        if rule_result is None:
            return llm_result

        # Merge scores
        merged_scores = self._merge_dimension_scores(
            llm_result.dimension_scores, rule_result.dimension_scores
        )

        # Calculate weighted overall score
        overall_score = (
            llm_result.overall_score * self.config.llm_weight
            + rule_result.overall_score * self.config.rule_weight
        )

        # Combine critical failures
        critical_failures = list(set(llm_result.critical_failures + rule_result.critical_failures))

        # Determine pass/fail
        if self.config.require_both:
            passed = llm_result.passed and rule_result.passed
        else:
            passed = overall_score >= scenario.rubric.passing_threshold and len(critical_failures) == 0

        # Merge metadata
        metadata = {
            "scorer": self.name,
            "llm_score": llm_result.overall_score,
            "rule_score": rule_result.overall_score,
            "llm_passed": llm_result.passed,
            "rule_passed": rule_result.passed,
            **llm_result.metadata,
            **rule_result.metadata,
        }

        return ScoringResult(
            scenario_id=scenario.id,
            overall_score=overall_score,
            passed=passed,
            dimension_scores=merged_scores,
            critical_failures=critical_failures,
            hallucinations=llm_result.hallucinations,
            metadata=metadata,
        )
