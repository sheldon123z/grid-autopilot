"""
Base scorer interface and common types.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..models.scenario import Scenario


class DimensionScore(BaseModel):
    """Score for a single dimension."""

    dimension: str = Field(..., description="Dimension name")
    score: float = Field(..., ge=0.0, le=1.0, description="Score between 0 and 1")
    weight: float = Field(1.0, ge=0.0, le=1.0, description="Weight of this dimension")
    justification: str = Field("", description="Explanation for the score")
    passed: bool = Field(True, description="Whether this dimension passed threshold")


class ScoringResult(BaseModel):
    """Complete scoring result for a scenario."""

    scenario_id: str = Field(..., description="ID of the evaluated scenario")
    overall_score: float = Field(..., ge=0.0, le=1.0, description="Weighted overall score")
    passed: bool = Field(..., description="Whether the overall evaluation passed")
    dimension_scores: list[DimensionScore] = Field(
        default_factory=list, description="Individual dimension scores"
    )
    critical_failures: list[str] = Field(
        default_factory=list, description="Critical dimensions that failed"
    )
    hallucinations: list[str] = Field(
        default_factory=list, description="Detected hallucinations or factual errors"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional scoring metadata"
    )
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    def to_summary(self) -> str:
        """Generate human-readable summary."""
        status = "PASSED" if self.passed else "FAILED"
        lines = [
            f"Scenario: {self.scenario_id}",
            f"Status: {status}",
            f"Overall Score: {self.overall_score:.2%}",
            "",
            "Dimension Scores:",
        ]
        for dim in self.dimension_scores:
            dim_status = "" if dim.passed else " [FAILED]"
            lines.append(f"  {dim.dimension}: {dim.score:.2%}{dim_status}")

        if self.critical_failures:
            lines.append("")
            lines.append("Critical Failures:")
            for failure in self.critical_failures:
                lines.append(f"  - {failure}")

        if self.hallucinations:
            lines.append("")
            lines.append("Hallucinations Detected:")
            for h in self.hallucinations:
                lines.append(f"  - {h}")

        return "\n".join(lines)


class BaseScorer(ABC):
    """Abstract base class for scorers."""

    @abstractmethod
    async def score(
        self,
        scenario: Scenario,
        agent_output: dict[str, Any],
        reference_output: Optional[dict[str, Any]] = None,
    ) -> ScoringResult:
        """Score agent output against scenario expectations.

        Args:
            scenario: The evaluation scenario
            agent_output: The agent's output to evaluate
            reference_output: Optional reference output for comparison

        Returns:
            ScoringResult with detailed scores
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return scorer name."""
        pass
