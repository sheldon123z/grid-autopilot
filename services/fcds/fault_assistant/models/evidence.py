"""
Evidence chain models for fault diagnosis.

Defines evidence items, chains, and visualization data.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class EvidenceType(str, Enum):
    """Types of evidence."""

    ALARM = "alarm"
    MEASUREMENT = "measurement"
    PROTECTION_LOG = "protection_log"
    SCADA_EVENT = "scada_event"
    HISTORICAL_CASE = "historical_case"
    EXPERT_KNOWLEDGE = "expert_knowledge"
    TOPOLOGY = "topology"
    WEATHER = "weather"


class EvidenceStrength(str, Enum):
    """Strength of evidence."""

    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"
    SUPPORTING = "supporting"


class EvidenceItem(BaseModel):
    """A single piece of evidence."""

    id: str = Field(..., description="Unique evidence ID")
    type: EvidenceType = Field(..., description="Type of evidence")
    strength: EvidenceStrength = Field(EvidenceStrength.MODERATE, description="Evidence strength")
    source: str = Field(..., description="Source of evidence (device, system, expert)")
    description: str = Field(..., description="Description of the evidence")
    value: Optional[Any] = Field(None, description="Evidence value or data")
    timestamp: Optional[datetime] = Field(None, description="When evidence was collected")
    supports_hypothesis: str = Field("", description="Which hypothesis this supports")
    contradicts_hypothesis: Optional[str] = Field(
        None, description="Which hypothesis this contradicts"
    )
    confidence: float = Field(0.8, ge=0.0, le=1.0, description="Confidence in evidence validity")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class EvidenceLink(BaseModel):
    """Link between two evidence items."""

    source_id: str = Field(..., description="Source evidence ID")
    target_id: str = Field(..., description="Target evidence ID")
    relationship: str = Field(..., description="Relationship type (causes, supports, contradicts)")
    explanation: str = Field("", description="Explanation of the link")


class EvidenceChain(BaseModel):
    """Chain of evidence supporting a fault hypothesis."""

    chain_id: str = Field(..., description="Unique chain ID")
    hypothesis: str = Field(..., description="Fault hypothesis this chain supports")
    hypothesis_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence")
    evidence_items: list[EvidenceItem] = Field(default_factory=list, description="Evidence items")
    links: list[EvidenceLink] = Field(default_factory=list, description="Links between evidence")
    root_cause_device: Optional[str] = Field(None, description="Identified root cause device")
    affected_devices: list[str] = Field(default_factory=list, description="All affected devices")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def get_visualization_data(self) -> dict[str, Any]:
        """Get data for evidence chain visualization.

        Returns data suitable for graph visualization libraries.
        """
        nodes = []
        edges = []

        # Add evidence items as nodes
        for item in self.evidence_items:
            nodes.append(
                {
                    "id": item.id,
                    "label": (
                        item.description[:50] + "..."
                        if len(item.description) > 50
                        else item.description
                    ),
                    "type": item.type.value,
                    "strength": item.strength.value,
                    "confidence": item.confidence,
                    "group": item.type.value,
                }
            )

        # Add links as edges
        for link in self.links:
            edges.append(
                {
                    "source": link.source_id,
                    "target": link.target_id,
                    "relationship": link.relationship,
                    "label": link.relationship,
                }
            )

        return {
            "hypothesis": self.hypothesis,
            "confidence": self.hypothesis_confidence,
            "nodes": nodes,
            "edges": edges,
            "root_cause": self.root_cause_device,
        }

    def get_strength_summary(self) -> dict[str, int]:
        """Get count of evidence by strength."""
        summary: dict[str, int] = {s.value: 0 for s in EvidenceStrength}
        for item in self.evidence_items:
            summary[item.strength.value] += 1
        return summary

    def add_evidence(self, item: EvidenceItem) -> None:
        """Add evidence item to chain."""
        self.evidence_items.append(item)

    def link_evidence(
        self,
        source_id: str,
        target_id: str,
        relationship: str,
        explanation: str = "",
    ) -> None:
        """Add link between evidence items."""
        self.links.append(
            EvidenceLink(
                source_id=source_id,
                target_id=target_id,
                relationship=relationship,
                explanation=explanation,
            )
        )

    def to_summary(self) -> str:
        """Generate text summary of evidence chain."""
        lines = [
            f"Hypothesis: {self.hypothesis}",
            f"Confidence: {self.hypothesis_confidence:.0%}",
            "",
            "Evidence Summary:",
        ]

        strength_summary = self.get_strength_summary()
        for strength, count in strength_summary.items():
            if count > 0:
                lines.append(f"  {strength.capitalize()}: {count}")

        lines.append("")
        lines.append("Key Evidence:")
        strong_evidence = [e for e in self.evidence_items if e.strength == EvidenceStrength.STRONG]
        for item in strong_evidence[:3]:
            lines.append(f"  - [{item.type.value}] {item.description}")

        if self.root_cause_device:
            lines.append("")
            lines.append(f"Identified Root Cause: {self.root_cause_device}")

        return "\n".join(lines)
