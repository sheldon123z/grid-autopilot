"""
Alarm models for fault assistant.

Defines raw alarms, aggregated alarms, and correlation structures.
"""

from datetime import datetime
from enum import Enum, StrEnum
from typing import Any, Optional

from pydantic import BaseModel, Field


class AlarmSeverity(StrEnum):
    """Alarm severity levels."""

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    WARNING = "warning"
    INFO = "info"


class AlarmType(StrEnum):
    """Types of alarms."""

    PROTECTION_ACTION = "protection_action"
    BREAKER_TRIP = "breaker_trip"
    BREAKER_FAILURE = "breaker_failure"
    OVERLOAD = "overload"
    UNDERVOLTAGE = "undervoltage"
    OVERVOLTAGE = "overvoltage"
    GROUND_FAULT = "ground_fault"
    PHASE_FAULT = "phase_fault"
    GAS_RELAY = "gas_relay"
    TEMPERATURE = "temperature"
    AUTO_RECLOSE = "auto_reclose"
    COMMUNICATION = "communication"
    OTHER = "other"


class RawAlarm(BaseModel):
    """Raw alarm from monitoring system."""

    id: str = Field(..., description="Unique alarm ID")
    type: AlarmType = Field(..., description="Alarm type")
    severity: AlarmSeverity = Field(..., description="Alarm severity")
    device_id: str = Field(..., description="Source device ID")
    device_type: str = Field("", description="Device type (breaker, line, transformer)")
    substation: str = Field("", description="Substation ID")
    message: str = Field(..., description="Alarm message text")
    timestamp: datetime = Field(..., description="Alarm timestamp")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Additional parameters")
    acknowledged: bool = Field(False, description="Whether alarm has been acknowledged")


class AlarmCorrelation(BaseModel):
    """Correlation between two alarms."""

    alarm_id_1: str = Field(..., description="First alarm ID")
    alarm_id_2: str = Field(..., description="Second alarm ID")
    correlation_type: str = Field(
        ..., description="Type of correlation (temporal, spatial, causal)"
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="Correlation confidence")
    time_delta_ms: float | None = Field(None, description="Time difference in milliseconds")
    explanation: str = Field("", description="Explanation of correlation")


class AlarmGroup(BaseModel):
    """Group of correlated alarms."""

    group_id: str = Field(..., description="Unique group ID")
    primary_alarm_id: str = Field(..., description="ID of primary/root alarm")
    alarm_ids: list[str] = Field(default_factory=list, description="All alarm IDs in group")
    correlations: list[AlarmCorrelation] = Field(
        default_factory=list, description="Correlations in group"
    )
    time_span_start: datetime = Field(..., description="Start of alarm sequence")
    time_span_end: datetime = Field(..., description="End of alarm sequence")
    affected_equipment: list[str] = Field(
        default_factory=list, description="All affected equipment"
    )
    affected_substations: list[str] = Field(
        default_factory=list, description="Affected substations"
    )


class AggregatedAlarm(BaseModel):
    """Aggregated alarm with semantic summary."""

    id: str = Field(..., description="Aggregation ID")
    group: AlarmGroup = Field(..., description="Underlying alarm group")
    raw_alarms: list[RawAlarm] = Field(
        default_factory=list, description="Raw alarms in aggregation"
    )
    summary: str = Field(..., description="Semantic summary of the alarm situation")
    probable_cause: str = Field("", description="Most likely root cause")
    confidence: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in probable cause")
    hypotheses: list[dict[str, Any]] = Field(
        default_factory=list, description="Alternative hypotheses"
    )
    severity: AlarmSeverity = Field(..., description="Overall severity")
    impact_assessment: str = Field("", description="Assessment of impact")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def get_timeline(self) -> list[dict[str, Any]]:
        """Get chronological timeline of alarms."""
        return sorted(
            [
                {
                    "timestamp": a.timestamp.isoformat(),
                    "device": a.device_id,
                    "type": a.type.value,
                    "message": a.message,
                }
                for a in self.raw_alarms
            ],
            key=lambda x: x["timestamp"],
        )

    def to_display(self) -> str:
        """Format for display to operator."""
        lines = [
            f"Alarm Summary: {self.summary}",
            f"Severity: {self.severity.value.upper()}",
            f"Probable Cause: {self.probable_cause}",
            f"Confidence: {self.confidence:.0%}",
            "",
            "Affected Equipment:",
        ]
        for eq in self.group.affected_equipment:
            lines.append(f"  - {eq}")

        lines.append("")
        lines.append("Timeline:")
        for event in self.get_timeline()[:5]:  # Show first 5
            lines.append(f"  {event['timestamp']}: {event['device']} - {event['message']}")

        return "\n".join(lines)
