"""
Equipment models for Grid AutoPilot.

This module defines the core equipment entities in the power grid:
- Substation: Electrical substation facility
- Transformer: Power transformer equipment
- Busbar: Bus bar for power distribution
- Switch: Circuit breaker and disconnector
- Line: Transmission or distribution line
"""

from typing import Optional

from pydantic import Field, field_validator

from .base import (
    Coordinates,
    DeviceStatus,
    NamedEntity,
    SwitchPosition,
    VoltageLevel,
)


class Substation(NamedEntity):
    """
    Electrical substation model.

    A substation is a facility where voltage is transformed and distributed.
    """

    voltage_levels: list[VoltageLevel] = Field(
        default_factory=list,
        description="List of voltage levels in this substation",
    )
    region: str = Field(
        default="",
        max_length=100,
        description="Geographic region or administrative area",
    )
    coordinates: Optional[Coordinates] = Field(
        default=None,
        description="Geographic coordinates of the substation",
    )
    status: DeviceStatus = Field(
        default=DeviceStatus.NORMAL,
        description="Current operational status",
    )

    @field_validator("voltage_levels", mode="before")
    @classmethod
    def validate_voltage_levels(cls, v: list) -> list[VoltageLevel]:
        """Ensure voltage levels are valid and unique."""
        if not v:
            return []
        # Convert string values to VoltageLevel if needed
        result = []
        for level in v:
            if isinstance(level, str):
                result.append(VoltageLevel(level))
            else:
                result.append(level)
        return list(set(result))


class Transformer(NamedEntity):
    """
    Power transformer model.

    Transforms voltage between different levels in a substation.
    """

    substation_id: str = Field(
        default="",
        description="ID of the parent substation",
    )
    rated_capacity_mva: float = Field(
        default=0.0,
        ge=0.0,
        description="Rated capacity in MVA",
    )
    voltage_ratio: str = Field(
        default="",
        max_length=50,
        description="Voltage ratio (e.g., '220/110kV')",
    )
    winding_type: str = Field(
        default="two_winding",
        description="Winding configuration type",
    )
    cooling_type: str = Field(
        default="",
        max_length=50,
        description="Cooling method (e.g., 'ONAN', 'ONAF')",
    )
    status: DeviceStatus = Field(
        default=DeviceStatus.NORMAL,
        description="Current operational status",
    )

    @field_validator("winding_type")
    @classmethod
    def validate_winding_type(cls, v: str) -> str:
        """Validate winding type is one of the allowed values."""
        allowed_types = ["two_winding", "three_winding", "auto_transformer"]
        if v and v not in allowed_types:
            raise ValueError(f"winding_type must be one of {allowed_types}")
        return v


class Busbar(NamedEntity):
    """
    Bus bar model.

    A busbar is a metallic strip for collecting and distributing electrical power.
    """

    substation_id: str = Field(
        default="",
        description="ID of the parent substation",
    )
    voltage_level: VoltageLevel = Field(
        default=VoltageLevel.V110KV,
        description="Voltage level of the busbar",
    )
    busbar_type: str = Field(
        default="single",
        description="Busbar configuration type",
    )
    status: DeviceStatus = Field(
        default=DeviceStatus.NORMAL,
        description="Current operational status",
    )

    @field_validator("busbar_type")
    @classmethod
    def validate_busbar_type(cls, v: str) -> str:
        """Validate busbar type is one of the allowed values."""
        allowed_types = ["single", "double", "ring", "breaker_and_half"]
        if v and v not in allowed_types:
            raise ValueError(f"busbar_type must be one of {allowed_types}")
        return v


class Switch(NamedEntity):
    """
    Switch model (circuit breaker or disconnector).

    Switches are used to control and protect electrical circuits.
    """

    substation_id: str = Field(
        default="",
        description="ID of the parent substation",
    )
    switch_type: str = Field(
        default="circuit_breaker",
        description="Type of switch device",
    )
    position: SwitchPosition = Field(
        default=SwitchPosition.UNKNOWN,
        description="Current switch position",
    )
    controllable: bool = Field(
        default=True,
        description="Whether the switch can be remotely controlled",
    )
    rated_current_a: float = Field(
        default=0.0,
        ge=0.0,
        description="Rated current in Amperes",
    )
    rated_voltage_kv: float = Field(
        default=0.0,
        ge=0.0,
        description="Rated voltage in kV",
    )

    @field_validator("switch_type")
    @classmethod
    def validate_switch_type(cls, v: str) -> str:
        """Validate switch type is one of the allowed values."""
        allowed_types = [
            "circuit_breaker",
            "disconnector",
            "load_switch",
            "grounding_switch",
            "fuse",
        ]
        if v and v not in allowed_types:
            raise ValueError(f"switch_type must be one of {allowed_types}")
        return v


class Line(NamedEntity):
    """
    Transmission or distribution line model.

    Represents an electrical line connecting substations.
    """

    from_substation_id: str = Field(
        default="",
        description="ID of the source substation",
    )
    to_substation_id: str = Field(
        default="",
        description="ID of the destination substation",
    )
    voltage_level: VoltageLevel = Field(
        default=VoltageLevel.V110KV,
        description="Voltage level of the line",
    )
    length_km: float = Field(
        default=0.0,
        ge=0.0,
        description="Line length in kilometers",
    )
    conductor_type: str = Field(
        default="",
        max_length=100,
        description="Type of conductor material and specification",
    )
    line_type: str = Field(
        default="overhead",
        description="Type of line installation",
    )
    status: DeviceStatus = Field(
        default=DeviceStatus.NORMAL,
        description="Current operational status",
    )
    impedance_r: float = Field(
        default=0.0,
        ge=0.0,
        description="Resistance in Ohms",
    )
    impedance_x: float = Field(
        default=0.0,
        description="Reactance in Ohms",
    )
    impedance_b: float = Field(
        default=0.0,
        description="Susceptance in Siemens",
    )

    @field_validator("line_type")
    @classmethod
    def validate_line_type(cls, v: str) -> str:
        """Validate line type is one of the allowed values."""
        allowed_types = ["overhead", "underground", "submarine"]
        if v and v not in allowed_types:
            raise ValueError(f"line_type must be one of {allowed_types}")
        return v
