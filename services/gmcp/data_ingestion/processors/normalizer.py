"""
Data normalizer for raw data points.

Transforms protocol-specific data into a unified format for downstream processing.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from adapters.base import PointType, RawDataPoint


class NormalizerConfig(BaseModel):
    """Configuration for data normalizer."""

    apply_scale_factors: bool = Field(default=True, description="Apply scale factors")
    convert_to_si: bool = Field(default=True, description="Convert to SI units")
    normalize_quality: bool = Field(default=True, description="Normalize quality flags")
    default_equipment_prefix: str = Field(
        default="EQ_", description="Default equipment ID prefix"
    )


class NormalizedMeasurementType(str, Enum):
    """Normalized measurement types."""

    VOLTAGE = "voltage"
    CURRENT = "current"
    ACTIVE_POWER = "active_power"
    REACTIVE_POWER = "reactive_power"
    FREQUENCY = "frequency"
    POWER_FACTOR = "power_factor"
    TEMPERATURE = "temperature"
    SWITCH_STATUS = "switch_status"
    TAP_POSITION = "tap_position"
    PHASE_ANGLE = "phase_angle"
    UNKNOWN = "unknown"


@dataclass
class NormalizedDataPoint:
    """
    Normalized data point for downstream processing.

    All values are converted to SI units:
    - Voltage: kV
    - Current: A
    - Power: MW/Mvar
    - Frequency: Hz
    """

    source_id: str
    point_id: str
    measurement_type: NormalizedMeasurementType
    value: float
    unit: str
    timestamp: datetime
    quality_code: int
    equipment_id: str | None = None
    equipment_type: str | None = None
    substation_id: str | None = None
    tags: dict[str, str] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "source_id": self.source_id,
            "point_id": self.point_id,
            "measurement_type": self.measurement_type.value,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp.isoformat(),
            "quality_code": self.quality_code,
            "equipment_id": self.equipment_id,
            "equipment_type": self.equipment_type,
            "substation_id": self.substation_id,
            "tags": self.tags or {},
        }


class DataNormalizer:
    """
    Normalizes raw data points from various protocols.

    Handles:
    - Unit conversion (to SI units)
    - Type mapping (protocol types to normalized types)
    - Scale factor application
    - Quality flag normalization
    """

    # Point type to measurement type mapping
    POINT_TYPE_MAP: dict[PointType, NormalizedMeasurementType] = {
        PointType.MEASURED_VALUE: NormalizedMeasurementType.UNKNOWN,
        PointType.SCALED_VALUE: NormalizedMeasurementType.UNKNOWN,
        PointType.SHORT_FLOAT: NormalizedMeasurementType.UNKNOWN,
        PointType.SINGLE_POINT: NormalizedMeasurementType.SWITCH_STATUS,
        PointType.DOUBLE_POINT: NormalizedMeasurementType.SWITCH_STATUS,
        PointType.STEP_POSITION: NormalizedMeasurementType.TAP_POSITION,
        PointType.NORMALIZED_VALUE: NormalizedMeasurementType.UNKNOWN,
    }

    # Unit conversion factors to SI units
    UNIT_CONVERSIONS: dict[str, tuple[str, float]] = {
        "V": ("kV", 0.001),
        "kV": ("kV", 1.0),
        "mV": ("kV", 0.000001),
        "A": ("A", 1.0),
        "mA": ("A", 0.001),
        "kA": ("A", 1000.0),
        "W": ("MW", 0.000001),
        "kW": ("MW", 0.001),
        "MW": ("MW", 1.0),
        "var": ("Mvar", 0.000001),
        "kvar": ("Mvar", 0.001),
        "Mvar": ("Mvar", 1.0),
        "Hz": ("Hz", 1.0),
        "°C": ("°C", 1.0),
        "degC": ("°C", 1.0),
    }

    def __init__(self) -> None:
        """Initialize the normalizer."""
        self._type_overrides: dict[str, NormalizedMeasurementType] = {}
        self._scale_overrides: dict[str, float] = {}

    def register_type_override(
        self, point_id_pattern: str, measurement_type: NormalizedMeasurementType
    ) -> None:
        """Register a type override for specific point IDs."""
        self._type_overrides[point_id_pattern] = measurement_type

    def register_scale_override(self, point_id_pattern: str, scale_factor: float) -> None:
        """Register a scale factor override for specific point IDs."""
        self._scale_overrides[point_id_pattern] = scale_factor

    def normalize(
        self,
        raw_point: RawDataPoint,
        scale_factor: float = 1.0,
        target_unit: str | None = None,
    ) -> NormalizedDataPoint:
        """
        Normalize a raw data point.

        Args:
            raw_point: Raw data point from protocol adapter
            scale_factor: Optional scale factor to apply
            target_unit: Target unit for conversion

        Returns:
            Normalized data point
        """
        # Determine measurement type
        measurement_type = self._determine_measurement_type(raw_point)

        # Get value and apply conversions
        value = self._convert_value(raw_point.value, scale_factor)

        # Get unit
        source_unit = raw_point.metadata.get("unit", "")
        unit = self._normalize_unit(source_unit, target_unit)

        # Apply unit conversion if known
        if source_unit in self.UNIT_CONVERSIONS:
            target, conversion_factor = self.UNIT_CONVERSIONS[source_unit]
            value *= conversion_factor
            unit = target

        # Normalize quality code
        quality_code = self._normalize_quality(raw_point.quality_flags)

        # Extract equipment info from metadata or tags
        equipment_id = raw_point.metadata.get("equipment_id") or raw_point.tags.get("equipment_id")
        equipment_type = raw_point.metadata.get("equipment_type") or raw_point.tags.get(
            "equipment_type"
        )
        substation_id = raw_point.metadata.get("substation_id") or raw_point.tags.get(
            "substation_id"
        )

        return NormalizedDataPoint(
            source_id=raw_point.source_id,
            point_id=raw_point.point_id,
            measurement_type=measurement_type,
            value=value,
            unit=unit,
            timestamp=raw_point.timestamp,
            quality_code=quality_code,
            equipment_id=equipment_id,
            equipment_type=equipment_type,
            substation_id=substation_id,
            tags=raw_point.tags if raw_point.tags else None,
        )

    def _determine_measurement_type(self, raw_point: RawDataPoint) -> NormalizedMeasurementType:
        """Determine the normalized measurement type."""
        # Check for overrides first
        for pattern, mtype in self._type_overrides.items():
            if pattern in raw_point.point_id:
                return mtype

        # Check metadata for explicit type
        if "measurement_type" in raw_point.metadata:
            try:
                return NormalizedMeasurementType(raw_point.metadata["measurement_type"])
            except ValueError:
                pass

        # Infer from point ID naming convention
        point_id_lower = raw_point.point_id.lower()
        if "voltage" in point_id_lower or "_u_" in point_id_lower or point_id_lower.endswith("_u"):
            return NormalizedMeasurementType.VOLTAGE
        if "current" in point_id_lower or "_i_" in point_id_lower or point_id_lower.endswith("_i"):
            return NormalizedMeasurementType.CURRENT
        if "active" in point_id_lower and "power" in point_id_lower:
            return NormalizedMeasurementType.ACTIVE_POWER
        if "reactive" in point_id_lower and "power" in point_id_lower:
            return NormalizedMeasurementType.REACTIVE_POWER
        if "_p_" in point_id_lower or point_id_lower.endswith("_p"):
            return NormalizedMeasurementType.ACTIVE_POWER
        if "_q_" in point_id_lower or point_id_lower.endswith("_q"):
            return NormalizedMeasurementType.REACTIVE_POWER
        if "freq" in point_id_lower:
            return NormalizedMeasurementType.FREQUENCY
        if "temp" in point_id_lower:
            return NormalizedMeasurementType.TEMPERATURE
        if "status" in point_id_lower or "position" in point_id_lower:
            return NormalizedMeasurementType.SWITCH_STATUS

        # Fall back to point type mapping
        return self.POINT_TYPE_MAP.get(raw_point.point_type, NormalizedMeasurementType.UNKNOWN)

    def _convert_value(self, value: Any, scale_factor: float) -> float:
        """Convert value to float and apply scale factor."""
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        if isinstance(value, (int, float)):
            return float(value) * scale_factor
        if isinstance(value, str):
            try:
                return float(value) * scale_factor
            except ValueError:
                return 0.0
        return 0.0

    def _normalize_unit(self, source_unit: str, target_unit: str | None) -> str:
        """Normalize unit string."""
        if target_unit:
            return target_unit
        if source_unit in self.UNIT_CONVERSIONS:
            return self.UNIT_CONVERSIONS[source_unit][0]
        return source_unit or ""

    def _normalize_quality(self, quality_flags: int) -> int:
        """Normalize quality flags to standard codes."""
        # 0 = Good, 1 = Suspect, 2 = Bad, 3 = Invalid
        if quality_flags == 0:
            return 0  # Good
        if quality_flags & 0x01:  # Invalid flag
            return 3  # Invalid
        if quality_flags & 0x02:  # Not topical
            return 1  # Suspect
        if quality_flags & 0x04:  # Substituted
            return 1  # Suspect
        if quality_flags & 0x08:  # Blocked
            return 2  # Bad
        return 1  # Suspect (any other flag)

    def normalize_batch(
        self, raw_points: list[RawDataPoint], scale_factors: dict[str, float] | None = None
    ) -> list[NormalizedDataPoint]:
        """
        Normalize a batch of raw data points.

        Args:
            raw_points: List of raw data points
            scale_factors: Optional dict mapping point_id to scale factor

        Returns:
            List of normalized data points
        """
        scale_factors = scale_factors or {}
        return [
            self.normalize(point, scale_factor=scale_factors.get(point.point_id, 1.0))
            for point in raw_points
        ]
