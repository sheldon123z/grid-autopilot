"""
Scenario model for evaluation benchmarks.

Defines the structure for benchmark scenarios including inputs, expected outputs,
and scoring rubrics.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ScenarioCategory(str, Enum):
    """Category of evaluation scenario."""

    FAULT_DIAGNOSIS = "fault_diagnosis"
    SCHEDULING = "scheduling"
    TICKET_GENERATION = "ticket_generation"
    MULTI_STEP_REASONING = "multi_step_reasoning"


class DifficultyLevel(str, Enum):
    """Difficulty classification for scenarios."""

    ROUTINE = "routine"
    COMPLEX = "complex"
    EDGE_CASE = "edge_case"


class ScenarioInput(BaseModel):
    """Input context for a scenario."""

    alarms: list[dict[str, Any]] = Field(default_factory=list, description="Alarm data")
    measurements: list[dict[str, Any]] = Field(
        default_factory=list, description="Measurement data"
    )
    user_query: str = Field(default="", description="User query or intent")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Additional context (device state, topology)"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Scenario timestamp"
    )


class ExpectedOutput(BaseModel):
    """Expected output for a scenario."""

    diagnosis: Optional[str] = Field(None, description="Expected fault diagnosis")
    recommendations: list[str] = Field(
        default_factory=list, description="Expected recommendations"
    )
    actions: list[dict[str, Any]] = Field(
        default_factory=list, description="Expected actions"
    )
    required_fields: list[str] = Field(
        default_factory=list, description="Required fields in output"
    )
    constraints: list[str] = Field(
        default_factory=list, description="Constraints that must be satisfied"
    )


class ScoringDimension(BaseModel):
    """A single scoring dimension."""

    name: str = Field(..., description="Dimension name (accuracy, completeness, safety)")
    weight: float = Field(1.0, ge=0.0, le=1.0, description="Weight for this dimension")
    description: str = Field("", description="Description of scoring criteria")


class ScoringRubric(BaseModel):
    """Scoring rubric for a scenario."""

    dimensions: list[ScoringDimension] = Field(
        default_factory=lambda: [
            ScoringDimension(
                name="accuracy", weight=0.4, description="Factual correctness"
            ),
            ScoringDimension(
                name="completeness", weight=0.3, description="Coverage of required elements"
            ),
            ScoringDimension(
                name="safety", weight=0.3, description="Adherence to safety constraints"
            ),
        ]
    )
    passing_threshold: float = Field(
        0.7, ge=0.0, le=1.0, description="Minimum score to pass"
    )
    critical_dimensions: list[str] = Field(
        default_factory=lambda: ["safety"],
        description="Dimensions that must pass individually",
    )


class Scenario(BaseModel):
    """A single evaluation scenario."""

    id: str = Field(..., description="Unique scenario identifier")
    name: str = Field(..., description="Human-readable scenario name")
    description: str = Field("", description="Detailed scenario description")
    category: ScenarioCategory = Field(..., description="Scenario category")
    difficulty: DifficultyLevel = Field(
        DifficultyLevel.ROUTINE, description="Difficulty level"
    )
    input: ScenarioInput = Field(..., description="Scenario input context")
    expected: ExpectedOutput = Field(..., description="Expected output")
    rubric: ScoringRubric = Field(
        default_factory=ScoringRubric, description="Scoring rubric"
    )
    tags: list[str] = Field(default_factory=list, description="Tags for filtering")
    version: str = Field("1.0", description="Scenario version")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
