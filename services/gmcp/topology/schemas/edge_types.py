"""
Edge type definitions for topology graph.

Defines the different types of edges that connect nodes in the power grid topology:
- ElectricalConnection: Direct or through-switch electrical connection
- Contains: Containment relationship (substation contains equipment)
- Controls: Control relationship (switch controls connectivity)
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EdgeTypeEnum(str, Enum):
    """Enumeration of topology edge types."""

    ELECTRICAL_CONNECTION = "electrical_connection"
    CONTAINS = "contains"
    CONTROLS = "controls"
    TRANSFORMER_WINDING = "transformer_winding"
    VIRTUAL = "virtual"


class ConnectionType(str, Enum):
    """Type of electrical connection."""

    DIRECT = "direct"
    THROUGH_SWITCH = "through_switch"
    THROUGH_TRANSFORMER = "through_transformer"


class ContainmentRelation(str, Enum):
    """Type of containment relationship."""

    SUBSTATION_EQUIPMENT = "substation_equipment"
    BAY_EQUIPMENT = "bay_equipment"
    VOLTAGE_LEVEL_EQUIPMENT = "voltage_level_equipment"


class Impedance(BaseModel):
    """Electrical impedance parameters."""

    model_config = ConfigDict(frozen=True)

    r: float = Field(default=0.0, description="Resistance in Ohms")
    x: float = Field(default=0.0, description="Reactance in Ohms")
    b: float = Field(default=0.0, description="Susceptance in Siemens")

    def is_zero(self) -> bool:
        """Check if impedance is effectively zero."""
        return abs(self.r) < 1e-9 and abs(self.x) < 1e-9 and abs(self.b) < 1e-9


class EdgeBase(BaseModel):
    """Base class for all topology edges."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    id: str = Field(..., min_length=1, description="Unique edge identifier")
    source: str = Field(..., min_length=1, description="Source node ID")
    target: str = Field(..., min_length=1, description="Target node ID")
    edge_type: EdgeTypeEnum = Field(..., description="Type of the edge")
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional edge properties",
    )

    @model_validator(mode="after")
    def validate_different_nodes(self) -> "EdgeBase":
        """Ensure source and target are different nodes."""
        if self.source == self.target:
            raise ValueError("source and target must be different nodes")
        return self


class ElectricalConnectionEdge(EdgeBase):
    """Electrical connection edge definition."""

    edge_type: EdgeTypeEnum = Field(
        default=EdgeTypeEnum.ELECTRICAL_CONNECTION,
        frozen=True,
    )
    connection_type: ConnectionType = Field(
        default=ConnectionType.DIRECT,
        description="Type of electrical connection",
    )
    impedance: Impedance = Field(
        default_factory=Impedance,
        description="Electrical impedance parameters",
    )
    is_closed: bool = Field(
        default=True,
        description="Whether the connection is electrically closed",
    )
    through_switch_id: Optional[str] = Field(
        default=None,
        description="ID of the switch this connection passes through",
    )
    rating_mva: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Power rating in MVA",
    )
    voltage_level: Optional[str] = Field(
        default=None,
        description="Voltage level of the connection",
    )


class ContainsEdge(EdgeBase):
    """Containment relationship edge definition."""

    edge_type: EdgeTypeEnum = Field(
        default=EdgeTypeEnum.CONTAINS,
        frozen=True,
    )
    relation_type: ContainmentRelation = Field(
        default=ContainmentRelation.SUBSTATION_EQUIPMENT,
        description="Type of containment relationship",
    )
    hierarchy_level: int = Field(
        default=0,
        ge=0,
        description="Level in the containment hierarchy",
    )


class ControlsEdge(EdgeBase):
    """Control relationship edge definition."""

    edge_type: EdgeTypeEnum = Field(
        default=EdgeTypeEnum.CONTROLS,
        frozen=True,
    )
    control_type: str = Field(
        default="connectivity",
        description="Type of control (e.g., 'connectivity', 'tap_position')",
    )
    is_primary: bool = Field(
        default=True,
        description="Whether this is the primary control relationship",
    )
    affects_nodes: list[str] = Field(
        default_factory=list,
        description="List of node IDs affected by this control",
    )
