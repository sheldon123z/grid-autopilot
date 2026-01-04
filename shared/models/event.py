"""
Event models for Grid AutoPilot.

This module defines event-related models:
- AlarmEvent: Alarm and alert events from the grid
- OperationEvent: Operator and system operation events
- ChangeEvent: Configuration and state change events
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import Field, field_validator, model_validator

from .base import AlarmSeverity, EventType, GridBaseModel, generate_uuid


class AlarmType(str, Enum):
    """Alarm type enumeration."""
    OVERLOAD = "overload"
    UNDERVOLTAGE = "undervoltage"
    OVERVOLTAGE = "overvoltage"
    OVERCURRENT = "overcurrent"
    PROTECTION_TRIP = "protection_trip"
    EQUIPMENT_FAULT = "equipment_fault"
    COMMUNICATION_FAILURE = "communication_failure"
    TEMPERATURE_HIGH = "temperature_high"
    LOW_FREQUENCY = "low_frequency"
    HIGH_FREQUENCY = "high_frequency"
    SWITCH_FAILURE = "switch_failure"
    GROUND_FAULT = "ground_fault"
    OTHER = "other"


class OperationType(str, Enum):
    """Operation type enumeration."""
    SWITCH_OPEN = "switch_open"
    SWITCH_CLOSE = "switch_close"
    TAP_CHANGE = "tap_change"
    SETPOINT_CHANGE = "setpoint_change"
    MODE_CHANGE = "mode_change"
    MAINTENANCE_START = "maintenance_start"
    MAINTENANCE_END = "maintenance_end"
    MANUAL_OVERRIDE = "manual_override"
    AUTO_CONTROL = "auto_control"
    EMERGENCY_ACTION = "emergency_action"


class ChangeType(str, Enum):
    """Change type enumeration."""
    CONFIGURATION = "configuration"
    TOPOLOGY = "topology"
    PARAMETER = "parameter"
    STATUS = "status"
    MODEL = "model"
    PERMISSION = "permission"


class AlarmEvent(GridBaseModel):
    """
    Alarm event model.

    Represents an alarm or alert event from the power grid.
    """

    alarm_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the alarm",
    )
    device_id: str = Field(
        ...,
        min_length=1,
        description="ID of the device that triggered the alarm",
    )
    alarm_type: AlarmType = Field(
        ...,
        description="Type of alarm",
    )
    severity: AlarmSeverity = Field(
        ...,
        description="Severity level of the alarm",
    )
    description: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Human-readable description of the alarm",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the alarm occurred",
    )
    source: str = Field(
        default="",
        max_length=100,
        description="Source system that generated the alarm",
    )
    acknowledged: bool = Field(
        default=False,
        description="Whether the alarm has been acknowledged",
    )
    acknowledged_by: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User who acknowledged the alarm",
    )
    acknowledged_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the alarm was acknowledged",
    )
    cleared: bool = Field(
        default=False,
        description="Whether the alarm has been cleared",
    )
    cleared_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the alarm was cleared",
    )
    cleared_by: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User or system that cleared the alarm",
    )
    related_alarms: list[str] = Field(
        default_factory=list,
        description="IDs of related alarms",
    )
    measured_value: Optional[float] = Field(
        default=None,
        description="Measured value that triggered the alarm",
    )
    threshold_value: Optional[float] = Field(
        default=None,
        description="Threshold value that was exceeded",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional alarm properties",
    )

    def acknowledge(self, user: str) -> None:
        """Mark the alarm as acknowledged."""
        self.acknowledged = True
        self.acknowledged_by = user
        self.acknowledged_at = datetime.now()
        self.updated_at = datetime.now()

    def clear(self, user: Optional[str] = None) -> None:
        """Mark the alarm as cleared."""
        self.cleared = True
        self.cleared_at = datetime.now()
        self.cleared_by = user
        self.updated_at = datetime.now()

    def is_active(self) -> bool:
        """Check if the alarm is still active."""
        return not self.cleared

    @model_validator(mode="after")
    def validate_acknowledgement(self) -> "AlarmEvent":
        """Validate acknowledgement consistency."""
        if self.acknowledged and not self.acknowledged_at:
            self.acknowledged_at = datetime.now()
        if self.cleared and not self.cleared_at:
            self.cleared_at = datetime.now()
        return self


class OperationEvent(GridBaseModel):
    """
    Operation event model.

    Represents an operator or system operation event.
    """

    operation_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the operation",
    )
    device_id: str = Field(
        ...,
        min_length=1,
        description="ID of the device being operated",
    )
    operation_type: OperationType = Field(
        ...,
        description="Type of operation",
    )
    description: str = Field(
        default="",
        max_length=1000,
        description="Human-readable description of the operation",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the operation was initiated",
    )
    initiated_by: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="User or system that initiated the operation",
    )
    is_manual: bool = Field(
        default=True,
        description="Whether this was a manual operation",
    )
    success: bool = Field(
        default=True,
        description="Whether the operation was successful",
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the operation completed",
    )
    error_message: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Error message if the operation failed",
    )
    before_state: Optional[dict[str, Any]] = Field(
        default=None,
        description="State before the operation",
    )
    after_state: Optional[dict[str, Any]] = Field(
        default=None,
        description="State after the operation",
    )
    authorization_id: Optional[str] = Field(
        default=None,
        description="ID of the authorization or work order",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional operation properties",
    )

    def complete(self, success: bool = True, error_message: Optional[str] = None) -> None:
        """Mark the operation as completed."""
        self.success = success
        self.completed_at = datetime.now()
        self.error_message = error_message
        self.updated_at = datetime.now()

    def duration_seconds(self) -> Optional[float]:
        """Calculate operation duration in seconds."""
        if self.completed_at:
            return (self.completed_at - self.timestamp).total_seconds()
        return None


class ChangeEvent(GridBaseModel):
    """
    Change event model.

    Represents a configuration or state change event.
    """

    change_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the change",
    )
    entity_type: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Type of entity that changed",
    )
    entity_id: str = Field(
        ...,
        min_length=1,
        description="ID of the entity that changed",
    )
    change_type: ChangeType = Field(
        ...,
        description="Type of change",
    )
    field_name: str = Field(
        default="",
        max_length=100,
        description="Name of the field that changed",
    )
    old_value: Optional[Any] = Field(
        default=None,
        description="Previous value before the change",
    )
    new_value: Optional[Any] = Field(
        default=None,
        description="New value after the change",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the change occurred",
    )
    changed_by: str = Field(
        default="",
        max_length=100,
        description="User or system that made the change",
    )
    reason: str = Field(
        default="",
        max_length=500,
        description="Reason for the change",
    )
    is_rollbackable: bool = Field(
        default=False,
        description="Whether this change can be rolled back",
    )
    rollback_id: Optional[str] = Field(
        default=None,
        description="ID of the rollback change if this was rolled back",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional change properties",
    )

    def get_change_summary(self) -> str:
        """Get a human-readable summary of the change."""
        summary = f"{self.entity_type} [{self.entity_id}]: {self.change_type.value}"
        if self.field_name:
            summary += f" - {self.field_name}"
        if self.old_value is not None and self.new_value is not None:
            summary += f" changed from '{self.old_value}' to '{self.new_value}'"
        return summary


class EventBatch(GridBaseModel):
    """
    Batch of events for bulk processing.

    Groups multiple events together for efficient processing.
    """

    batch_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the batch",
    )
    source: str = Field(
        default="",
        max_length=100,
        description="Source system generating the batch",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the batch was created",
    )
    alarms: list[AlarmEvent] = Field(
        default_factory=list,
        description="Alarm events in the batch",
    )
    operations: list[OperationEvent] = Field(
        default_factory=list,
        description="Operation events in the batch",
    )
    changes: list[ChangeEvent] = Field(
        default_factory=list,
        description="Change events in the batch",
    )

    def total_events(self) -> int:
        """Return total number of events in the batch."""
        return len(self.alarms) + len(self.operations) + len(self.changes)

    def is_empty(self) -> bool:
        """Check if the batch is empty."""
        return self.total_events() == 0
