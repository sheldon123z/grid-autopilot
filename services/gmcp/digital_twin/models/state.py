"""
Equipment state domain models.
"""

from datetime import datetime
from enum import Enum, StrEnum
from typing import Any

from pydantic import BaseModel, Field


class EquipmentStatus(StrEnum):
    """Equipment operational status."""

    NORMAL = "normal"
    WARNING = "warning"
    ALARM = "alarm"
    FAULT = "fault"
    MAINTENANCE = "maintenance"
    UNKNOWN = "unknown"


class SwitchPosition(StrEnum):
    """Switch position states."""

    OPEN = "open"
    CLOSED = "closed"
    UNKNOWN = "unknown"


class AlarmSeverity(StrEnum):
    """Alarm severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlarmInfo(BaseModel):
    """Active alarm information."""

    alarm_id: str
    alarm_type: str
    severity: AlarmSeverity
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)


class EquipmentState(BaseModel):
    """Current state of a grid equipment."""

    equipment_id: str = Field(..., description="Equipment identifier")
    equipment_type: str = Field(..., description="Equipment type")
    status: EquipmentStatus = Field(default=EquipmentStatus.UNKNOWN)
    measurements: dict[str, float] = Field(
        default_factory=dict, description="Measurement values (P, Q, V, I, etc.)"
    )
    switch_position: SwitchPosition | None = Field(
        None, description="Switch position for switching devices"
    )
    alarms: list[AlarmInfo] = Field(
        default_factory=list, description="Active alarms on this equipment"
    )
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class StateUpdateType(StrEnum):
    """Types of state updates."""

    STATUS = "status"
    MEASUREMENT = "measurement"
    ALARM = "alarm"
    SWITCH_POSITION = "switch_position"


class StateUpdate(BaseModel):
    """Single state update event."""

    equipment_id: str
    state_type: StateUpdateType
    property_name: str | None = None
    old_value: Any = None
    new_value: Any
    timestamp: datetime = Field(default_factory=datetime.now)
    sequence_number: int | None = None


class StateSnapshot(BaseModel):
    """Snapshot of all equipment states in a scene."""

    scene_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    equipment_states: dict[str, EquipmentState] = Field(default_factory=dict)
    summary: "StateSummary"


class StateSummary(BaseModel):
    """Summary statistics for equipment states."""

    total_equipment: int = 0
    normal_count: int = 0
    warning_count: int = 0
    alarm_count: int = 0
    fault_count: int = 0
    maintenance_count: int = 0
    unknown_count: int = 0


class StateHistoryRequest(BaseModel):
    """Request for equipment state history."""

    equipment_id: str
    start_time: datetime | None = None
    end_time: datetime | None = None
    limit: int = Field(default=100, ge=1, le=1000)


class StateHistoryResponse(BaseModel):
    """Response containing equipment state history."""

    equipment_id: str
    history: list[EquipmentState]
    total: int
