"""
Node type definitions for topology graph.

Defines the different types of nodes that can exist in the power grid topology:
- Substation: Power distribution facility
- Busbar: Electrical bus for power distribution
- Switch: Circuit breaker, disconnector, or grounding switch
- Transformer: Voltage transformation equipment
- LineSegment: Transmission/distribution line segment
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class NodeTypeEnum(str, Enum):
    """Enumeration of topology node types."""

    SUBSTATION = "substation"
    BUSBAR = "busbar"
    SWITCH = "switch"
    TRANSFORMER = "transformer"
    LINE_SEGMENT = "line_segment"
    GENERATOR = "generator"
    LOAD = "load"
    CAPACITOR = "capacitor"
    REACTOR = "reactor"
    VIRTUAL = "virtual"


class NodeStatus(str, Enum):
    """Node operational status."""

    NORMAL = "normal"
    FAULT = "fault"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"


class BusbarType(str, Enum):
    """Busbar configuration type."""

    SINGLE = "single"
    DOUBLE = "double"
    RING = "ring"
    BREAKER_AND_HALF = "breaker_and_half"


class SwitchType(str, Enum):
    """Switch equipment type."""

    CIRCUIT_BREAKER = "circuit_breaker"
    DISCONNECTOR = "disconnector"
    GROUNDING_SWITCH = "grounding_switch"
    LOAD_BREAK_SWITCH = "load_break_switch"


class SwitchStatus(str, Enum):
    """Switch position status."""

    OPEN = "open"
    CLOSED = "closed"
    UNKNOWN = "unknown"


class WindingType(str, Enum):
    """Transformer winding configuration."""

    TWO_WINDING = "two_winding"
    THREE_WINDING = "three_winding"
    AUTO_TRANSFORMER = "auto_transformer"


class LineType(str, Enum):
    """Transmission line type."""

    OVERHEAD = "overhead"
    CABLE = "cable"
    MIXED = "mixed"


class Coordinates(BaseModel):
    """Geographic coordinates."""

    model_config = ConfigDict(frozen=True)

    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in degrees")


class NodeBase(BaseModel):
    """Base class for all topology nodes."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    id: str = Field(..., min_length=1, description="Unique node identifier")
    name: str = Field(default="", max_length=255, description="Node display name")
    node_type: NodeTypeEnum = Field(..., description="Type of the node")
    status: NodeStatus = Field(default=NodeStatus.NORMAL, description="Operational status")
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional node properties",
    )


class SubstationNode(NodeBase):
    """Substation node definition."""

    node_type: NodeTypeEnum = Field(default=NodeTypeEnum.SUBSTATION, frozen=True)
    voltage_levels: list[str] = Field(
        default_factory=list,
        description="Voltage levels present at this substation (e.g., ['220kV', '110kV'])",
    )
    region: Optional[str] = Field(default=None, description="Geographic region")
    coordinates: Optional[Coordinates] = Field(
        default=None,
        description="Geographic coordinates",
    )
    area_code: Optional[str] = Field(default=None, description="Administrative area code")
    rated_capacity_mva: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Rated capacity in MVA",
    )


class BusbarNode(NodeBase):
    """Busbar node definition."""

    node_type: NodeTypeEnum = Field(default=NodeTypeEnum.BUSBAR, frozen=True)
    voltage_level: str = Field(..., description="Voltage level (e.g., '220kV')")
    busbar_type: BusbarType = Field(
        default=BusbarType.SINGLE,
        description="Busbar configuration type",
    )
    parent_substation: str = Field(
        ...,
        min_length=1,
        description="ID of the parent substation",
    )
    section_id: Optional[str] = Field(default=None, description="Section identifier")
    is_energized: bool = Field(default=False, description="Whether the busbar is energized")


class SwitchNode(NodeBase):
    """Switch node definition."""

    node_type: NodeTypeEnum = Field(default=NodeTypeEnum.SWITCH, frozen=True)
    switch_type: SwitchType = Field(
        default=SwitchType.CIRCUIT_BREAKER,
        description="Type of switch",
    )
    switch_status: SwitchStatus = Field(
        default=SwitchStatus.UNKNOWN,
        description="Current switch position",
    )
    controllable: bool = Field(
        default=True,
        description="Whether the switch can be remotely controlled",
    )
    parent_substation: Optional[str] = Field(
        default=None,
        description="ID of the parent substation",
    )
    rated_current_a: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Rated current in Amperes",
    )
    breaking_capacity_ka: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Breaking capacity in kA",
    )


class TransformerNode(NodeBase):
    """Transformer node definition."""

    node_type: NodeTypeEnum = Field(default=NodeTypeEnum.TRANSFORMER, frozen=True)
    rated_capacity_mva: float = Field(
        default=0.0,
        ge=0.0,
        description="Rated capacity in MVA",
    )
    voltage_ratio: str = Field(
        default="",
        description="Voltage ratio (e.g., '220/110kV')",
    )
    winding_type: WindingType = Field(
        default=WindingType.TWO_WINDING,
        description="Winding configuration",
    )
    parent_substation: Optional[str] = Field(
        default=None,
        description="ID of the parent substation",
    )
    tap_position: Optional[int] = Field(
        default=None,
        description="Current tap changer position",
    )
    cooling_type: Optional[str] = Field(
        default=None,
        description="Cooling type (e.g., 'ONAN', 'ONAF')",
    )


class LineSegmentNode(NodeBase):
    """Transmission/distribution line segment node definition."""

    node_type: NodeTypeEnum = Field(default=NodeTypeEnum.LINE_SEGMENT, frozen=True)
    line_type: LineType = Field(
        default=LineType.OVERHEAD,
        description="Type of transmission line",
    )
    length_km: float = Field(
        default=0.0,
        ge=0.0,
        description="Line segment length in kilometers",
    )
    conductor_type: Optional[str] = Field(
        default=None,
        description="Conductor material and specification",
    )
    voltage_level: Optional[str] = Field(
        default=None,
        description="Rated voltage level",
    )
    rated_current_a: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Rated current capacity in Amperes",
    )
    from_substation: Optional[str] = Field(
        default=None,
        description="Source substation ID",
    )
    to_substation: Optional[str] = Field(
        default=None,
        description="Destination substation ID",
    )
