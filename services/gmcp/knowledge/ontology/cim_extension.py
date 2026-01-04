"""
CIM (Common Information Model) extension for power grid knowledge graph.

Provides CIM-based class definitions and relationships for representing
power system equipment and topology in the knowledge graph.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class CIMDataType(str, Enum):
    """CIM data types."""

    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    URI = "uri"


@dataclass
class CIMProperty:
    """CIM property definition."""

    name: str
    data_type: CIMDataType
    description: str = ""
    required: bool = False
    indexed: bool = False
    unique: bool = False
    default: Optional[Any] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    pattern: Optional[str] = None

    def to_neo4j_constraint(self, label: str) -> Optional[str]:
        """Generate Neo4j constraint for this property."""
        if self.unique:
            return (
                f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) "
                f"REQUIRE n.{self.name} IS UNIQUE"
            )
        return None

    def to_neo4j_index(self, label: str) -> Optional[str]:
        """Generate Neo4j index for this property."""
        if self.indexed and not self.unique:
            return (
                f"CREATE INDEX IF NOT EXISTS FOR (n:{label}) "
                f"ON (n.{self.name})"
            )
        return None


@dataclass
class CIMRelationship:
    """CIM relationship definition."""

    name: str
    source_class: str
    target_class: str
    description: str = ""
    cardinality: str = "0..*"  # UML style: "1", "0..1", "1..*", "0..*"
    inverse_name: Optional[str] = None
    properties: List[CIMProperty] = field(default_factory=list)

    def to_neo4j_type(self) -> str:
        """Get Neo4j relationship type name."""
        return self.name.upper().replace(" ", "_")


@dataclass
class CIMClass:
    """CIM class definition."""

    name: str
    description: str = ""
    parent_class: Optional[str] = None
    is_abstract: bool = False
    properties: List[CIMProperty] = field(default_factory=list)
    relationships: List[CIMRelationship] = field(default_factory=list)

    def to_neo4j_label(self) -> str:
        """Get Neo4j label name."""
        return self.name

    def get_all_properties(self, schema: "CIMSchema") -> List[CIMProperty]:
        """Get all properties including inherited ones."""
        props = list(self.properties)
        if self.parent_class and self.parent_class in schema.classes:
            parent = schema.classes[self.parent_class]
            props = parent.get_all_properties(schema) + props
        return props


@dataclass
class CIMSchema:
    """CIM schema containing all class and relationship definitions."""

    classes: Dict[str, CIMClass] = field(default_factory=dict)
    relationships: Dict[str, CIMRelationship] = field(default_factory=dict)

    def add_class(self, cls: CIMClass) -> None:
        """Add a class to the schema."""
        self.classes[cls.name] = cls

    def add_relationship(self, rel: CIMRelationship) -> None:
        """Add a relationship to the schema."""
        self.relationships[rel.name] = rel

    def get_constraints(self) -> List[str]:
        """Generate all Neo4j constraints."""
        constraints = []
        for cls in self.classes.values():
            if cls.is_abstract:
                continue
            for prop in cls.properties:
                constraint = prop.to_neo4j_constraint(cls.name)
                if constraint:
                    constraints.append(constraint)
        return constraints

    def get_indexes(self) -> List[str]:
        """Generate all Neo4j indexes."""
        indexes = []
        for cls in self.classes.values():
            if cls.is_abstract:
                continue
            for prop in cls.properties:
                index = prop.to_neo4j_index(cls.name)
                if index:
                    indexes.append(index)
        return indexes


def get_cim_schema() -> CIMSchema:
    """
    Get the CIM schema for power system equipment.

    Returns:
        CIMSchema with all class and relationship definitions
    """
    schema = CIMSchema()

    # Base classes
    schema.add_class(
        CIMClass(
            name="IdentifiedObject",
            description="Base class for all objects with identity",
            is_abstract=True,
            properties=[
                CIMProperty(
                    name="id",
                    data_type=CIMDataType.STRING,
                    description="Unique identifier",
                    required=True,
                    unique=True,
                ),
                CIMProperty(
                    name="name",
                    data_type=CIMDataType.STRING,
                    description="Human-readable name",
                    required=True,
                    indexed=True,
                ),
                CIMProperty(
                    name="description",
                    data_type=CIMDataType.STRING,
                    description="Description",
                ),
                CIMProperty(
                    name="alias_name",
                    data_type=CIMDataType.STRING,
                    description="Alternative name",
                ),
            ],
        )
    )

    schema.add_class(
        CIMClass(
            name="PowerSystemResource",
            description="Base class for power system resources",
            parent_class="IdentifiedObject",
            is_abstract=True,
            properties=[
                CIMProperty(
                    name="status",
                    data_type=CIMDataType.STRING,
                    description="Operational status",
                    indexed=True,
                ),
            ],
        )
    )

    # Substation
    schema.add_class(
        CIMClass(
            name="Substation",
            description="A facility with one or more voltage levels",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="voltage_levels",
                    data_type=CIMDataType.STRING,
                    description="Comma-separated voltage levels",
                ),
                CIMProperty(
                    name="region",
                    data_type=CIMDataType.STRING,
                    description="Geographic region",
                    indexed=True,
                ),
                CIMProperty(
                    name="latitude",
                    data_type=CIMDataType.FLOAT,
                    description="Latitude coordinate",
                    min_value=-90.0,
                    max_value=90.0,
                ),
                CIMProperty(
                    name="longitude",
                    data_type=CIMDataType.FLOAT,
                    description="Longitude coordinate",
                    min_value=-180.0,
                    max_value=180.0,
                ),
                CIMProperty(
                    name="commissioned_date",
                    data_type=CIMDataType.DATE,
                    description="Date commissioned",
                ),
            ],
        )
    )

    # Transformer
    schema.add_class(
        CIMClass(
            name="Transformer",
            description="Power transformer",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="rated_capacity_mva",
                    data_type=CIMDataType.FLOAT,
                    description="Rated capacity in MVA",
                    min_value=0.0,
                    indexed=True,
                ),
                CIMProperty(
                    name="voltage_ratio",
                    data_type=CIMDataType.STRING,
                    description="Voltage ratio (e.g., '110/10.5kV')",
                ),
                CIMProperty(
                    name="winding_type",
                    data_type=CIMDataType.STRING,
                    description="Winding configuration type",
                ),
                CIMProperty(
                    name="cooling_type",
                    data_type=CIMDataType.STRING,
                    description="Cooling method",
                ),
                CIMProperty(
                    name="manufacturer",
                    data_type=CIMDataType.STRING,
                    description="Manufacturer name",
                ),
                CIMProperty(
                    name="serial_number",
                    data_type=CIMDataType.STRING,
                    description="Serial number",
                ),
            ],
        )
    )

    # Line
    schema.add_class(
        CIMClass(
            name="Line",
            description="Transmission or distribution line",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="voltage_level",
                    data_type=CIMDataType.STRING,
                    description="Voltage level",
                    indexed=True,
                ),
                CIMProperty(
                    name="length_km",
                    data_type=CIMDataType.FLOAT,
                    description="Line length in km",
                    min_value=0.0,
                ),
                CIMProperty(
                    name="line_type",
                    data_type=CIMDataType.STRING,
                    description="Line type (overhead/underground/submarine)",
                ),
                CIMProperty(
                    name="conductor_type",
                    data_type=CIMDataType.STRING,
                    description="Conductor type",
                ),
                CIMProperty(
                    name="impedance_r",
                    data_type=CIMDataType.FLOAT,
                    description="Resistance in Ohms",
                ),
                CIMProperty(
                    name="impedance_x",
                    data_type=CIMDataType.FLOAT,
                    description="Reactance in Ohms",
                ),
                CIMProperty(
                    name="impedance_b",
                    data_type=CIMDataType.FLOAT,
                    description="Susceptance in Siemens",
                ),
            ],
        )
    )

    # Busbar
    schema.add_class(
        CIMClass(
            name="Busbar",
            description="Bus bar for power distribution",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="voltage_level",
                    data_type=CIMDataType.STRING,
                    description="Voltage level",
                    indexed=True,
                ),
                CIMProperty(
                    name="busbar_type",
                    data_type=CIMDataType.STRING,
                    description="Busbar configuration type",
                ),
            ],
        )
    )

    # Switch
    schema.add_class(
        CIMClass(
            name="Switch",
            description="Switch device (circuit breaker or disconnector)",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="switch_type",
                    data_type=CIMDataType.STRING,
                    description="Type of switch",
                    indexed=True,
                ),
                CIMProperty(
                    name="position",
                    data_type=CIMDataType.STRING,
                    description="Current switch position (open/closed)",
                    indexed=True,
                ),
                CIMProperty(
                    name="controllable",
                    data_type=CIMDataType.BOOLEAN,
                    description="Whether remotely controllable",
                ),
                CIMProperty(
                    name="rated_current_a",
                    data_type=CIMDataType.FLOAT,
                    description="Rated current in Amperes",
                ),
                CIMProperty(
                    name="rated_voltage_kv",
                    data_type=CIMDataType.FLOAT,
                    description="Rated voltage in kV",
                ),
            ],
        )
    )

    # Load
    schema.add_class(
        CIMClass(
            name="Load",
            description="Electrical load",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="load_type",
                    data_type=CIMDataType.STRING,
                    description="Type of load",
                    indexed=True,
                ),
                CIMProperty(
                    name="rated_power_kw",
                    data_type=CIMDataType.FLOAT,
                    description="Rated power in kW",
                ),
                CIMProperty(
                    name="priority",
                    data_type=CIMDataType.INTEGER,
                    description="Load priority (1=highest)",
                    indexed=True,
                ),
                CIMProperty(
                    name="area",
                    data_type=CIMDataType.STRING,
                    description="Service area",
                    indexed=True,
                ),
            ],
        )
    )

    # Protection
    schema.add_class(
        CIMClass(
            name="Protection",
            description="Protection relay or device",
            parent_class="PowerSystemResource",
            properties=[
                CIMProperty(
                    name="protection_type",
                    data_type=CIMDataType.STRING,
                    description="Type of protection",
                    indexed=True,
                ),
                CIMProperty(
                    name="zone",
                    data_type=CIMDataType.INTEGER,
                    description="Protection zone",
                ),
                CIMProperty(
                    name="setting_value",
                    data_type=CIMDataType.FLOAT,
                    description="Protection setting value",
                ),
                CIMProperty(
                    name="time_delay_ms",
                    data_type=CIMDataType.INTEGER,
                    description="Time delay in milliseconds",
                ),
            ],
        )
    )

    # Define relationships
    schema.add_relationship(
        CIMRelationship(
            name="BELONGS_TO",
            source_class="PowerSystemResource",
            target_class="Substation",
            description="Equipment belongs to a substation",
            cardinality="0..1",
        )
    )

    schema.add_relationship(
        CIMRelationship(
            name="CONNECTS_TO",
            source_class="PowerSystemResource",
            target_class="PowerSystemResource",
            description="Electrical connection between equipment",
            properties=[
                CIMProperty(
                    name="through",
                    data_type=CIMDataType.STRING,
                    description="Through which device (e.g., switch ID)",
                ),
                CIMProperty(
                    name="impedance_r",
                    data_type=CIMDataType.FLOAT,
                    description="Connection resistance",
                ),
                CIMProperty(
                    name="impedance_x",
                    data_type=CIMDataType.FLOAT,
                    description="Connection reactance",
                ),
            ],
        )
    )

    schema.add_relationship(
        CIMRelationship(
            name="SUPPLIES",
            source_class="PowerSystemResource",
            target_class="Load",
            description="Power supply relationship",
        )
    )

    schema.add_relationship(
        CIMRelationship(
            name="PROTECTS",
            source_class="Protection",
            target_class="PowerSystemResource",
            description="Protection relationship",
            properties=[
                CIMProperty(
                    name="zone",
                    data_type=CIMDataType.INTEGER,
                    description="Protection zone",
                ),
                CIMProperty(
                    name="setting_value",
                    data_type=CIMDataType.FLOAT,
                    description="Setting value",
                ),
                CIMProperty(
                    name="time_delay_ms",
                    data_type=CIMDataType.INTEGER,
                    description="Time delay in ms",
                ),
            ],
        )
    )

    schema.add_relationship(
        CIMRelationship(
            name="LOCATED_AT",
            source_class="PowerSystemResource",
            target_class="Substation",
            description="Physical location of equipment",
        )
    )

    schema.add_relationship(
        CIMRelationship(
            name="HAS_CAPACITY",
            source_class="PowerSystemResource",
            target_class="PowerSystemResource",
            description="Capacity constraint relationship",
            properties=[
                CIMProperty(
                    name="value",
                    data_type=CIMDataType.FLOAT,
                    description="Capacity value",
                ),
                CIMProperty(
                    name="unit",
                    data_type=CIMDataType.STRING,
                    description="Capacity unit",
                ),
            ],
        )
    )

    return schema
