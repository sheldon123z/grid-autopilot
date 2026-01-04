"""
Base model classes with common fields for Grid AutoPilot.

This module provides the foundation for all domain models using Pydantic v2.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class VoltageLevel(str, Enum):
    """Voltage level enumeration."""
    V500KV = "500kV"
    V220KV = "220kV"
    V110KV = "110kV"
    V35KV = "35kV"
    V10KV = "10kV"
    V380V = "380V"


class DeviceStatus(str, Enum):
    """Device status enumeration."""
    NORMAL = "normal"
    FAULT = "fault"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"


class SwitchPosition(str, Enum):
    """Switch position enumeration."""
    OPEN = "open"
    CLOSED = "closed"
    UNKNOWN = "unknown"


class QualityCode(int, Enum):
    """Data quality code enumeration."""
    GOOD = 0
    SUSPECT = 1
    BAD = 2
    INVALID = 3
    ESTIMATED = 4
    SUBSTITUTED = 5


class MeasurementType(str, Enum):
    """Measurement type enumeration."""
    VOLTAGE = "voltage"
    CURRENT = "current"
    ACTIVE_POWER = "active_power"
    REACTIVE_POWER = "reactive_power"
    FREQUENCY = "frequency"
    POWER_FACTOR = "power_factor"
    TEMPERATURE = "temperature"


class AlarmSeverity(str, Enum):
    """Alarm severity level enumeration."""
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    WARNING = "warning"
    INFO = "info"


class EventType(str, Enum):
    """Event type enumeration."""
    ALARM = "alarm"
    OPERATION = "operation"
    CHANGE = "change"
    SYSTEM = "system"


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid4())


class GridBaseModel(BaseModel):
    """
    Base model for all Grid AutoPilot entities.

    Provides common fields and configuration for all domain models.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
        validate_assignment=True,
        str_strip_whitespace=True,
        json_encoders={datetime: lambda v: v.isoformat()},
    )

    id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the entity",
        json_schema_extra={"example": "550e8400-e29b-41d4-a716-446655440000"},
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the entity was created",
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the entity was last updated",
    )


class NamedEntity(GridBaseModel):
    """
    Base model for named entities.

    Extends GridBaseModel with name and optional properties field.
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Human-readable name of the entity",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional properties as key-value pairs",
    )


class Coordinates(BaseModel):
    """Geographic coordinates model."""

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
    )

    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="Latitude in decimal degrees",
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="Longitude in decimal degrees",
    )


class TimeRange(BaseModel):
    """Time range model for queries and data series."""

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
    )

    start_time: datetime = Field(
        ...,
        description="Start time of the range",
    )
    end_time: datetime = Field(
        ...,
        description="End time of the range",
    )

    def duration_seconds(self) -> float:
        """Calculate duration in seconds."""
        return (self.end_time - self.start_time).total_seconds()
