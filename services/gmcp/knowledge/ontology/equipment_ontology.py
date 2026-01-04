"""
Equipment ontology definitions for the power grid knowledge graph.

Provides enumeration types and schema definitions for representing
power system equipment nodes and relationships in Neo4j.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class NodeLabel(str, Enum):
    """Node labels for the knowledge graph."""

    # Equipment nodes
    SUBSTATION = "Substation"
    TRANSFORMER = "Transformer"
    LINE = "Line"
    BUSBAR = "Busbar"
    SWITCH = "Switch"
    LOAD = "Load"
    PROTECTION = "Protection"

    # Geographic nodes
    REGION = "Region"
    AREA = "Area"

    # Operational nodes
    FAULT = "Fault"
    ALARM = "Alarm"
    MAINTENANCE = "Maintenance"


class EquipmentLabel(str, Enum):
    """Equipment-specific labels."""

    SUBSTATION = "Substation"
    TRANSFORMER = "Transformer"
    LINE = "Line"
    BUSBAR = "Busbar"
    SWITCH = "Switch"
    LOAD = "Load"
    PROTECTION = "Protection"
    GENERATOR = "Generator"
    CAPACITOR = "Capacitor"
    REACTOR = "Reactor"


class RelationshipType(str, Enum):
    """Relationship types for the knowledge graph."""

    # Structural relationships
    BELONGS_TO = "BELONGS_TO"
    CONTAINS = "CONTAINS"
    LOCATED_AT = "LOCATED_AT"

    # Electrical relationships
    CONNECTS_TO = "CONNECTS_TO"
    SUPPLIES = "SUPPLIES"
    FEEDS = "FEEDS"

    # Protection relationships
    PROTECTS = "PROTECTS"
    PROTECTED_BY = "PROTECTED_BY"

    # Capacity relationships
    HAS_CAPACITY = "HAS_CAPACITY"
    LIMITS = "LIMITS"

    # Operational relationships
    MONITORS = "MONITORS"
    CONTROLS = "CONTROLS"

    # Event relationships
    HAS_FAULT = "HAS_FAULT"
    HAS_ALARM = "HAS_ALARM"
    CAUSED_BY = "CAUSED_BY"
    AFFECTS = "AFFECTS"


class EquipmentProperty(str, Enum):
    """Common equipment properties."""

    # Identity
    ID = "id"
    NAME = "name"
    DESCRIPTION = "description"
    ALIAS_NAME = "alias_name"

    # Status
    STATUS = "status"
    POSITION = "position"
    OPERATIONAL_STATE = "operational_state"

    # Ratings
    RATED_CAPACITY_MVA = "rated_capacity_mva"
    RATED_CURRENT_A = "rated_current_a"
    RATED_VOLTAGE_KV = "rated_voltage_kv"
    RATED_POWER_KW = "rated_power_kw"

    # Geographic
    LATITUDE = "latitude"
    LONGITUDE = "longitude"
    REGION = "region"
    AREA = "area"

    # Electrical
    VOLTAGE_LEVEL = "voltage_level"
    VOLTAGE_RATIO = "voltage_ratio"
    IMPEDANCE_R = "impedance_r"
    IMPEDANCE_X = "impedance_x"
    IMPEDANCE_B = "impedance_b"

    # Temporal
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    COMMISSIONED_DATE = "commissioned_date"

    # Metadata
    MANUFACTURER = "manufacturer"
    SERIAL_NUMBER = "serial_number"
    MODEL = "model"


@dataclass
class PropertyDefinition:
    """Property definition for schema."""

    name: str
    data_type: str  # "string", "integer", "float", "boolean", "date", "datetime"
    required: bool = False
    indexed: bool = False
    unique: bool = False
    description: str = ""
    default: Optional[Any] = None


@dataclass
class NodeSchema:
    """Schema definition for a node type."""

    label: str
    properties: List[PropertyDefinition] = field(default_factory=list)
    additional_labels: List[str] = field(default_factory=list)
    description: str = ""


@dataclass
class RelationshipSchema:
    """Schema definition for a relationship type."""

    type: str
    source_labels: List[str] = field(default_factory=list)
    target_labels: List[str] = field(default_factory=list)
    properties: List[PropertyDefinition] = field(default_factory=list)
    description: str = ""


@dataclass
class EquipmentSchema:
    """Complete equipment schema for the knowledge graph."""

    nodes: Dict[str, NodeSchema] = field(default_factory=dict)
    relationships: Dict[str, RelationshipSchema] = field(default_factory=dict)

    def get_all_labels(self) -> Set[str]:
        """Get all node labels in the schema."""
        labels = set(self.nodes.keys())
        for node in self.nodes.values():
            labels.update(node.additional_labels)
        return labels

    def get_all_relationship_types(self) -> Set[str]:
        """Get all relationship types in the schema."""
        return set(self.relationships.keys())


def get_equipment_schema() -> EquipmentSchema:
    """
    Get the complete equipment schema for the knowledge graph.

    Returns:
        EquipmentSchema with all node and relationship definitions
    """
    schema = EquipmentSchema()

    # Common properties
    id_prop = PropertyDefinition(
        name="id", data_type="string", required=True, unique=True
    )
    name_prop = PropertyDefinition(
        name="name", data_type="string", required=True, indexed=True
    )
    status_prop = PropertyDefinition(
        name="status", data_type="string", indexed=True, default="normal"
    )
    created_at_prop = PropertyDefinition(name="created_at", data_type="datetime")
    updated_at_prop = PropertyDefinition(name="updated_at", data_type="datetime")

    # Substation node
    schema.nodes["Substation"] = NodeSchema(
        label="Substation",
        description="Electrical substation facility",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(
                name="voltage_levels", data_type="string", description="Comma-separated"
            ),
            PropertyDefinition(name="region", data_type="string", indexed=True),
            PropertyDefinition(
                name="latitude", data_type="float", description="Latitude coordinate"
            ),
            PropertyDefinition(
                name="longitude", data_type="float", description="Longitude coordinate"
            ),
            PropertyDefinition(name="commissioned_date", data_type="date"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Transformer node
    schema.nodes["Transformer"] = NodeSchema(
        label="Transformer",
        description="Power transformer",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(
                name="rated_capacity_mva", data_type="float", indexed=True
            ),
            PropertyDefinition(name="voltage_ratio", data_type="string"),
            PropertyDefinition(name="winding_type", data_type="string"),
            PropertyDefinition(name="cooling_type", data_type="string"),
            PropertyDefinition(name="manufacturer", data_type="string"),
            PropertyDefinition(name="serial_number", data_type="string"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Line node
    schema.nodes["Line"] = NodeSchema(
        label="Line",
        description="Transmission or distribution line",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(name="voltage_level", data_type="string", indexed=True),
            PropertyDefinition(name="length_km", data_type="float"),
            PropertyDefinition(name="line_type", data_type="string"),
            PropertyDefinition(name="conductor_type", data_type="string"),
            PropertyDefinition(name="impedance_r", data_type="float"),
            PropertyDefinition(name="impedance_x", data_type="float"),
            PropertyDefinition(name="impedance_b", data_type="float"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Busbar node
    schema.nodes["Busbar"] = NodeSchema(
        label="Busbar",
        description="Bus bar for power distribution",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(name="voltage_level", data_type="string", indexed=True),
            PropertyDefinition(name="busbar_type", data_type="string"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Switch node
    schema.nodes["Switch"] = NodeSchema(
        label="Switch",
        description="Switch device (circuit breaker, disconnector, etc.)",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(name="switch_type", data_type="string", indexed=True),
            PropertyDefinition(
                name="position", data_type="string", indexed=True, default="closed"
            ),
            PropertyDefinition(name="controllable", data_type="boolean", default=True),
            PropertyDefinition(name="rated_current_a", data_type="float"),
            PropertyDefinition(name="rated_voltage_kv", data_type="float"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Load node
    schema.nodes["Load"] = NodeSchema(
        label="Load",
        description="Electrical load",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(name="load_type", data_type="string", indexed=True),
            PropertyDefinition(name="rated_power_kw", data_type="float"),
            PropertyDefinition(name="priority", data_type="integer", indexed=True),
            PropertyDefinition(name="area", data_type="string", indexed=True),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Protection node
    schema.nodes["Protection"] = NodeSchema(
        label="Protection",
        description="Protection relay or device",
        properties=[
            id_prop,
            name_prop,
            status_prop,
            PropertyDefinition(
                name="protection_type", data_type="string", indexed=True
            ),
            PropertyDefinition(name="zone", data_type="integer"),
            PropertyDefinition(name="setting_value", data_type="float"),
            PropertyDefinition(name="time_delay_ms", data_type="integer"),
            created_at_prop,
            updated_at_prop,
        ],
    )

    # Relationship definitions
    schema.relationships["BELONGS_TO"] = RelationshipSchema(
        type="BELONGS_TO",
        source_labels=["Transformer", "Line", "Busbar", "Switch", "Load", "Protection"],
        target_labels=["Substation"],
        description="Equipment belongs to a substation",
    )

    schema.relationships["CONNECTS_TO"] = RelationshipSchema(
        type="CONNECTS_TO",
        source_labels=["Busbar", "Switch", "Line", "Transformer"],
        target_labels=["Busbar", "Switch", "Line", "Transformer"],
        description="Electrical connection between equipment",
        properties=[
            PropertyDefinition(
                name="through", data_type="string", description="Through device ID"
            ),
            PropertyDefinition(name="impedance_r", data_type="float"),
            PropertyDefinition(name="impedance_x", data_type="float"),
        ],
    )

    schema.relationships["SUPPLIES"] = RelationshipSchema(
        type="SUPPLIES",
        source_labels=["Substation", "Transformer", "Line", "Busbar"],
        target_labels=["Load"],
        description="Power supply relationship",
    )

    schema.relationships["PROTECTS"] = RelationshipSchema(
        type="PROTECTS",
        source_labels=["Protection"],
        target_labels=["Line", "Transformer", "Busbar", "Switch"],
        description="Protection relationship",
        properties=[
            PropertyDefinition(name="zone", data_type="integer"),
            PropertyDefinition(name="setting_value", data_type="float"),
            PropertyDefinition(name="time_delay_ms", data_type="integer"),
        ],
    )

    schema.relationships["LOCATED_AT"] = RelationshipSchema(
        type="LOCATED_AT",
        source_labels=["Transformer", "Line", "Busbar", "Switch", "Load", "Protection"],
        target_labels=["Substation"],
        description="Physical location of equipment",
    )

    schema.relationships["HAS_CAPACITY"] = RelationshipSchema(
        type="HAS_CAPACITY",
        source_labels=["Line", "Transformer", "Busbar"],
        target_labels=["Line", "Transformer", "Busbar"],
        description="Capacity constraint relationship",
        properties=[
            PropertyDefinition(name="value", data_type="float"),
            PropertyDefinition(name="unit", data_type="string"),
        ],
    )

    return schema
