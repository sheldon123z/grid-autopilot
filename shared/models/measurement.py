"""
Measurement models for Grid AutoPilot.

This module defines measurement and telemetry data models:
- Measurement: Single point measurement data
- MeasurementSeries: Time series of measurements
- SwitchStatus: Switch position status data
"""

from datetime import datetime
from typing import Optional

from pydantic import (BaseModel, ConfigDict, Field, field_validator,
                      model_validator)

from .base import (GridBaseModel, MeasurementType, QualityCode, SwitchPosition,
                   generate_uuid)


class MeasurementValue(BaseModel):
    """Single measurement value with timestamp and quality."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    timestamp: datetime = Field(
        ...,
        description="Timestamp of the measurement",
    )
    value: float = Field(
        ...,
        description="Measured value",
    )
    quality: QualityCode = Field(
        default=QualityCode.GOOD,
        description="Data quality indicator",
    )


class Measurement(GridBaseModel):
    """
    Single point measurement data.

    Represents a single measurement from a device at a specific point in time.
    """

    measurement_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the measurement point",
    )
    device_id: str = Field(
        ...,
        min_length=1,
        description="ID of the device being measured",
    )
    measurement_type: MeasurementType = Field(
        ...,
        description="Type of measurement",
    )
    value: float = Field(
        ...,
        description="Measured value",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the measurement",
    )
    quality: QualityCode = Field(
        default=QualityCode.GOOD,
        description="Data quality indicator",
    )
    unit: str = Field(
        default="",
        max_length=20,
        description="Unit of measurement (e.g., 'kV', 'A', 'MW')",
    )
    source: str = Field(
        default="",
        max_length=100,
        description="Source system or device providing the measurement",
    )

    @field_validator("unit", mode="before")
    @classmethod
    def set_default_unit(cls, v: str, info) -> str:
        """Set default unit based on measurement type if not provided."""
        if v:
            return v
        # Try to get measurement_type from data
        measurement_type = info.data.get("measurement_type")
        if measurement_type:
            unit_map = {
                MeasurementType.VOLTAGE: "kV",
                MeasurementType.CURRENT: "A",
                MeasurementType.ACTIVE_POWER: "MW",
                MeasurementType.REACTIVE_POWER: "MVar",
                MeasurementType.FREQUENCY: "Hz",
                MeasurementType.POWER_FACTOR: "",
                MeasurementType.TEMPERATURE: "C",
            }
            return unit_map.get(measurement_type, "")
        return v


class MeasurementSeries(GridBaseModel):
    """
    Time series of measurements.

    Represents a sequence of measurements over a time range.
    """

    measurement_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the measurement point",
    )
    device_id: str = Field(
        ...,
        min_length=1,
        description="ID of the device being measured",
    )
    measurement_type: MeasurementType = Field(
        ...,
        description="Type of measurement",
    )
    values: list[MeasurementValue] = Field(
        default_factory=list,
        description="List of measurement values with timestamps",
    )
    start_time: datetime = Field(
        ...,
        description="Start time of the series",
    )
    end_time: datetime = Field(
        ...,
        description="End time of the series",
    )
    interval_seconds: int = Field(
        default=1,
        ge=1,
        description="Expected interval between measurements in seconds",
    )
    unit: str = Field(
        default="",
        max_length=20,
        description="Unit of measurement",
    )

    @model_validator(mode="after")
    def validate_time_range(self) -> "MeasurementSeries":
        """Ensure end_time is after start_time."""
        if self.end_time < self.start_time:
            raise ValueError("end_time must be after start_time")
        return self

    def get_statistics(self) -> dict:
        """Calculate basic statistics for the series."""
        if not self.values:
            return {
                "count": 0,
                "min": None,
                "max": None,
                "mean": None,
                "first": None,
                "last": None,
            }

        values_list = [v.value for v in self.values]
        return {
            "count": len(values_list),
            "min": min(values_list),
            "max": max(values_list),
            "mean": sum(values_list) / len(values_list),
            "first": values_list[0] if values_list else None,
            "last": values_list[-1] if values_list else None,
        }

    def get_good_quality_values(self) -> list[MeasurementValue]:
        """Return only measurements with GOOD quality."""
        return [v for v in self.values if v.quality == QualityCode.GOOD]


class SwitchStatus(GridBaseModel):
    """
    Switch position status data.

    Represents the current status of a switch device.
    """

    switch_id: str = Field(
        ...,
        min_length=1,
        description="ID of the switch device",
    )
    position: SwitchPosition = Field(
        ...,
        description="Current position of the switch",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the status",
    )
    source: str = Field(
        default="",
        max_length=100,
        description="Source system providing the status",
    )
    quality: QualityCode = Field(
        default=QualityCode.GOOD,
        description="Data quality indicator",
    )
    reason: str | None = Field(
        default=None,
        max_length=255,
        description="Reason for the current position or last change",
    )
    changed_by: str | None = Field(
        default=None,
        max_length=100,
        description="User or system that made the last change",
    )
    previous_position: SwitchPosition | None = Field(
        default=None,
        description="Previous position before the last change",
    )

    def is_closed(self) -> bool:
        """Check if switch is in closed position."""
        return self.position == SwitchPosition.CLOSED

    def is_open(self) -> bool:
        """Check if switch is in open position."""
        return self.position == SwitchPosition.OPEN

    def is_unknown(self) -> bool:
        """Check if switch position is unknown."""
        return self.position == SwitchPosition.UNKNOWN
