"""
Recommendation models for fault disposal.

Defines disposal recommendations, steps, and safety precautions.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class RecommendationPriority(str, Enum):
    """Priority levels for recommendations."""

    IMMEDIATE = "immediate"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class StepType(str, Enum):
    """Types of recommendation steps."""

    INVESTIGATION = "investigation"
    ISOLATION = "isolation"
    VERIFICATION = "verification"
    REPAIR = "repair"
    RESTORATION = "restoration"
    COMMUNICATION = "communication"
    DOCUMENTATION = "documentation"


class SafetyLevel(str, Enum):
    """Safety levels for operations."""

    HIGH_RISK = "high_risk"
    MEDIUM_RISK = "medium_risk"
    LOW_RISK = "low_risk"
    STANDARD = "standard"


class SafetyPrecaution(BaseModel):
    """Safety precaution for an operation."""

    id: str = Field(..., description="Precaution ID")
    description: str = Field(..., description="Precaution description")
    level: SafetyLevel = Field(..., description="Safety level")
    mandatory: bool = Field(True, description="Whether precaution is mandatory")
    regulation_ref: Optional[str] = Field(None, description="Reference to regulation")
    verification_required: bool = Field(
        False, description="Requires verification before proceeding"
    )


class RecommendationStep(BaseModel):
    """A single step in a disposal recommendation."""

    step_number: int = Field(..., description="Step sequence number")
    type: StepType = Field(..., description="Type of step")
    action: str = Field(..., description="Action to perform")
    description: str = Field("", description="Detailed description")
    target_equipment: list[str] = Field(default_factory=list, description="Target equipment")
    personnel_required: list[str] = Field(
        default_factory=list, description="Required personnel roles"
    )
    estimated_duration_min: Optional[int] = Field(None, description="Estimated duration in minutes")
    safety_precautions: list[SafetyPrecaution] = Field(
        default_factory=list, description="Safety precautions"
    )
    success_criteria: list[str] = Field(
        default_factory=list, description="Criteria for step completion"
    )
    fallback_action: Optional[str] = Field(None, description="Action if step fails")
    requires_approval: bool = Field(False, description="Requires supervisor approval")


class DisposalRecommendation(BaseModel):
    """Complete disposal recommendation for a fault."""

    id: str = Field(..., description="Recommendation ID")
    fault_summary: str = Field(..., description="Summary of the fault")
    fault_hypothesis: str = Field(..., description="Fault hypothesis being addressed")
    priority: RecommendationPriority = Field(..., description="Priority level")
    steps: list[RecommendationStep] = Field(default_factory=list, description="Ordered steps")
    total_duration_min: int = Field(0, description="Estimated total duration")
    personnel_requirements: list[str] = Field(
        default_factory=list, description="All required personnel"
    )
    equipment_requirements: list[str] = Field(
        default_factory=list, description="Required equipment/tools"
    )
    safety_summary: str = Field("", description="Overall safety considerations")
    constraints: list[str] = Field(default_factory=list, description="Constraints and limitations")
    alternative_approaches: list[str] = Field(
        default_factory=list, description="Alternative approaches"
    )
    case_references: list[str] = Field(
        default_factory=list, description="References to similar cases"
    )
    regulation_references: list[str] = Field(
        default_factory=list, description="Applicable regulations"
    )
    confidence: float = Field(0.8, ge=0.0, le=1.0, description="Confidence in recommendation")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def get_critical_precautions(self) -> list[SafetyPrecaution]:
        """Get all high-risk safety precautions."""
        precautions = []
        for step in self.steps:
            for p in step.safety_precautions:
                if p.level == SafetyLevel.HIGH_RISK and p not in precautions:
                    precautions.append(p)
        return precautions

    def get_step(self, step_number: int) -> Optional[RecommendationStep]:
        """Get step by number."""
        for step in self.steps:
            if step.step_number == step_number:
                return step
        return None

    def to_checklist(self) -> list[dict[str, Any]]:
        """Convert to checklist format for execution tracking."""
        checklist = []
        for step in self.steps:
            checklist.append(
                {
                    "step": step.step_number,
                    "action": step.action,
                    "type": step.type.value,
                    "completed": False,
                    "requires_approval": step.requires_approval,
                    "safety_count": len(step.safety_precautions),
                }
            )
        return checklist

    def to_summary(self) -> str:
        """Generate text summary for operator."""
        lines = [
            "DISPOSAL RECOMMENDATION",
            "=" * 40,
            f"Fault: {self.fault_summary}",
            f"Priority: {self.priority.value.upper()}",
            f"Confidence: {self.confidence:.0%}",
            f"Estimated Duration: {self.total_duration_min} minutes",
            "",
            "STEPS:",
        ]

        for step in self.steps:
            approval = " [APPROVAL REQUIRED]" if step.requires_approval else ""
            lines.append(f"  {step.step_number}. [{step.type.value}] {step.action}{approval}")

        if self.constraints:
            lines.append("")
            lines.append("CONSTRAINTS:")
            for constraint in self.constraints:
                lines.append(f"  - {constraint}")

        critical = self.get_critical_precautions()
        if critical:
            lines.append("")
            lines.append("CRITICAL SAFETY PRECAUTIONS:")
            for p in critical:
                lines.append(f"  - {p.description}")

        return "\n".join(lines)

    def to_display_card(self) -> dict[str, Any]:
        """Convert to card format for UI display."""
        return {
            "id": self.id,
            "title": f"Disposal Recommendation: {self.fault_summary[:50]}",
            "priority": self.priority.value,
            "confidence": self.confidence,
            "duration_min": self.total_duration_min,
            "steps_count": len(self.steps),
            "critical_precautions": len(self.get_critical_precautions()),
            "steps": [
                {
                    "number": s.step_number,
                    "action": s.action,
                    "type": s.type.value,
                }
                for s in self.steps
            ],
        }
