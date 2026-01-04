"""
Relation extraction for knowledge graph construction.

Extracts relationships between equipment entities for building
the power grid knowledge graph.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from ..ontology import RelationshipType

logger = logging.getLogger(__name__)


@dataclass
class ExtractedRelation:
    """Represents an extracted relationship for the knowledge graph."""

    source_id: str
    target_id: str
    relation_type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    source: str = ""  # Source of extraction
    confidence: float = 1.0  # Extraction confidence (0-1)

    def to_cypher_properties(self) -> str:
        """Convert properties to Cypher property string."""
        if not self.properties:
            return ""
        props = []
        for key, value in self.properties.items():
            if value is None:
                continue
            if isinstance(value, str):
                escaped = value.replace("'", "\\'")
                props.append(f"{key}: '{escaped}'")
            elif isinstance(value, bool):
                props.append(f"{key}: {str(value).lower()}")
            elif isinstance(value, (int, float)):
                props.append(f"{key}: {value}")
            elif isinstance(value, datetime):
                props.append(f"{key}: datetime('{value.isoformat()}')")
        return " {" + ", ".join(props) + "}" if props else ""


class RelationExtractor:
    """
    Extracts relationships between equipment entities.

    Supports extraction from:
    - Explicit relationship definitions
    - CIM connectivity data
    - Topology analysis results
    - Equipment hierarchy data
    """

    def __init__(self):
        """Initialize relation extractor."""
        self._valid_relations = set(rt.value for rt in RelationshipType)

    def extract_from_dict(
        self,
        data: Dict[str, Any],
        source: str = "json",
    ) -> Optional[ExtractedRelation]:
        """
        Extract relation from dictionary data.

        Args:
            data: Dictionary containing relationship data
            source: Source identifier

        Returns:
            ExtractedRelation or None if extraction fails
        """
        source_id = data.get("source_id") or data.get("from_id") or data.get("from")
        target_id = data.get("target_id") or data.get("to_id") or data.get("to")
        relation_type = (
            data.get("type")
            or data.get("relation_type")
            or data.get("relationship_type")
        )

        if not source_id or not target_id or not relation_type:
            logger.warning(f"Missing required fields in relationship data: {data}")
            return None

        # Normalize relation type
        relation_type = relation_type.upper().replace(" ", "_")
        if relation_type not in self._valid_relations:
            logger.warning(f"Unknown relation type: {relation_type}")
            # Try to map common variations
            relation_type = self._normalize_relation_type(relation_type)
            if not relation_type:
                return None

        # Extract properties
        properties = self._extract_properties(data, relation_type)

        return ExtractedRelation(
            source_id=source_id,
            target_id=target_id,
            relation_type=relation_type,
            properties=properties,
            source=source,
        )

    def extract_belongs_to(
        self,
        equipment_id: str,
        substation_id: str,
        source: str = "hierarchy",
    ) -> ExtractedRelation:
        """
        Create BELONGS_TO relationship.

        Args:
            equipment_id: Equipment entity ID
            substation_id: Substation entity ID
            source: Source identifier

        Returns:
            ExtractedRelation for BELONGS_TO
        """
        return ExtractedRelation(
            source_id=equipment_id,
            target_id=substation_id,
            relation_type=RelationshipType.BELONGS_TO.value,
            source=source,
        )

    def extract_connects_to(
        self,
        from_id: str,
        to_id: str,
        through: Optional[str] = None,
        impedance_r: Optional[float] = None,
        impedance_x: Optional[float] = None,
        source: str = "topology",
    ) -> ExtractedRelation:
        """
        Create CONNECTS_TO relationship.

        Args:
            from_id: Source equipment ID
            to_id: Target equipment ID
            through: Device through which connection is made
            impedance_r: Connection resistance
            impedance_x: Connection reactance
            source: Source identifier

        Returns:
            ExtractedRelation for CONNECTS_TO
        """
        properties = {}
        if through:
            properties["through"] = through
        if impedance_r is not None:
            properties["impedance_r"] = impedance_r
        if impedance_x is not None:
            properties["impedance_x"] = impedance_x

        return ExtractedRelation(
            source_id=from_id,
            target_id=to_id,
            relation_type=RelationshipType.CONNECTS_TO.value,
            properties=properties,
            source=source,
        )

    def extract_supplies(
        self,
        supplier_id: str,
        load_id: str,
        source: str = "topology",
    ) -> ExtractedRelation:
        """
        Create SUPPLIES relationship.

        Args:
            supplier_id: Power source equipment ID
            load_id: Load entity ID
            source: Source identifier

        Returns:
            ExtractedRelation for SUPPLIES
        """
        return ExtractedRelation(
            source_id=supplier_id,
            target_id=load_id,
            relation_type=RelationshipType.SUPPLIES.value,
            source=source,
        )

    def extract_protects(
        self,
        protection_id: str,
        protected_id: str,
        zone: Optional[int] = None,
        setting_value: Optional[float] = None,
        time_delay_ms: Optional[int] = None,
        source: str = "protection",
    ) -> ExtractedRelation:
        """
        Create PROTECTS relationship.

        Args:
            protection_id: Protection device ID
            protected_id: Protected equipment ID
            zone: Protection zone
            setting_value: Protection setting value
            time_delay_ms: Time delay in milliseconds
            source: Source identifier

        Returns:
            ExtractedRelation for PROTECTS
        """
        properties = {}
        if zone is not None:
            properties["zone"] = zone
        if setting_value is not None:
            properties["setting_value"] = setting_value
        if time_delay_ms is not None:
            properties["time_delay_ms"] = time_delay_ms

        return ExtractedRelation(
            source_id=protection_id,
            target_id=protected_id,
            relation_type=RelationshipType.PROTECTS.value,
            properties=properties,
            source=source,
        )

    def extract_located_at(
        self,
        equipment_id: str,
        location_id: str,
        source: str = "location",
    ) -> ExtractedRelation:
        """
        Create LOCATED_AT relationship.

        Args:
            equipment_id: Equipment entity ID
            location_id: Location (usually substation) ID
            source: Source identifier

        Returns:
            ExtractedRelation for LOCATED_AT
        """
        return ExtractedRelation(
            source_id=equipment_id,
            target_id=location_id,
            relation_type=RelationshipType.LOCATED_AT.value,
            source=source,
        )

    def extract_has_capacity(
        self,
        from_id: str,
        to_id: str,
        value: float,
        unit: str = "MVA",
        source: str = "capacity",
    ) -> ExtractedRelation:
        """
        Create HAS_CAPACITY relationship.

        Args:
            from_id: Source equipment ID
            to_id: Target equipment ID
            value: Capacity value
            unit: Capacity unit
            source: Source identifier

        Returns:
            ExtractedRelation for HAS_CAPACITY
        """
        return ExtractedRelation(
            source_id=from_id,
            target_id=to_id,
            relation_type=RelationshipType.HAS_CAPACITY.value,
            properties={"value": value, "unit": unit},
            source=source,
        )

    def extract_from_cim(
        self,
        cim_element: Dict[str, Any],
    ) -> List[ExtractedRelation]:
        """
        Extract relationships from CIM element.

        Args:
            cim_element: CIM element as dictionary

        Returns:
            List of extracted relationships
        """
        relations = []

        # Check for containment references
        container_ref = cim_element.get("Equipment.EquipmentContainer") or cim_element.get(
            "EquipmentContainer"
        )
        if container_ref:
            element_id = cim_element.get("mRID") or cim_element.get("@rdf:ID")
            if element_id:
                relations.append(
                    self.extract_belongs_to(element_id, container_ref, source="cim")
                )

        # Check for connectivity nodes
        terminals = cim_element.get("ConductingEquipment.Terminals") or []
        if isinstance(terminals, dict):
            terminals = [terminals]

        for terminal in terminals:
            connectivity_node = terminal.get("Terminal.ConnectivityNode")
            if connectivity_node:
                element_id = cim_element.get("mRID") or cim_element.get("@rdf:ID")
                if element_id:
                    # Create connection to connectivity node
                    relations.append(
                        self.extract_connects_to(
                            element_id, connectivity_node, source="cim"
                        )
                    )

        return relations

    def extract_batch(
        self,
        data_list: List[Dict[str, Any]],
        source: str = "batch",
    ) -> List[ExtractedRelation]:
        """
        Extract relationships from a batch of data.

        Args:
            data_list: List of relationship data dictionaries
            source: Source identifier

        Returns:
            List of extracted relationships
        """
        relations = []
        for data in data_list:
            relation = self.extract_from_dict(data, source)
            if relation:
                relations.append(relation)
        return relations

    def extract_from_topology(
        self,
        topology: Dict[str, Any],
    ) -> List[ExtractedRelation]:
        """
        Extract relationships from topology analysis results.

        Args:
            topology: Topology data containing nodes and edges

        Returns:
            List of extracted relationships
        """
        relations = []

        edges = topology.get("edges") or topology.get("connections") or []
        for edge in edges:
            from_id = edge.get("from_id") or edge.get("source")
            to_id = edge.get("to_id") or edge.get("target")

            if not from_id or not to_id:
                continue

            # Determine relationship type from edge type
            edge_type = edge.get("type") or edge.get("edge_type") or "CONNECTS_TO"
            rel_type = self._normalize_relation_type(edge_type.upper())

            if rel_type == RelationshipType.CONNECTS_TO.value:
                relation = self.extract_connects_to(
                    from_id,
                    to_id,
                    through=edge.get("through"),
                    impedance_r=edge.get("impedance_r"),
                    impedance_x=edge.get("impedance_x"),
                    source="topology",
                )
            else:
                relation = ExtractedRelation(
                    source_id=from_id,
                    target_id=to_id,
                    relation_type=rel_type,
                    source="topology",
                )

            relations.append(relation)

        return relations

    def _normalize_relation_type(self, rel_type: str) -> Optional[str]:
        """Normalize relationship type string."""
        # Direct match
        if rel_type in self._valid_relations:
            return rel_type

        # Common mappings
        mappings = {
            "CONTAINS": RelationshipType.BELONGS_TO.value,
            "HAS": RelationshipType.BELONGS_TO.value,
            "CONNECTED": RelationshipType.CONNECTS_TO.value,
            "CONNECTION": RelationshipType.CONNECTS_TO.value,
            "CONNECTED_TO": RelationshipType.CONNECTS_TO.value,
            "FEEDS": RelationshipType.SUPPLIES.value,
            "POWERS": RelationshipType.SUPPLIES.value,
            "PROTECTION": RelationshipType.PROTECTS.value,
            "LOCATED": RelationshipType.LOCATED_AT.value,
            "AT": RelationshipType.LOCATED_AT.value,
            "CAPACITY": RelationshipType.HAS_CAPACITY.value,
        }

        return mappings.get(rel_type)

    def _extract_properties(
        self,
        data: Dict[str, Any],
        relation_type: str,
    ) -> Dict[str, Any]:
        """Extract relationship properties."""
        properties = {}

        # Get properties field if exists
        props = data.get("properties") or {}
        if isinstance(props, dict):
            properties.update(props)

        # Relation-specific properties
        if relation_type == RelationshipType.CONNECTS_TO.value:
            for key in ["through", "impedance_r", "impedance_x"]:
                if key in data and data[key] is not None:
                    properties[key] = data[key]

        elif relation_type == RelationshipType.PROTECTS.value:
            for key in ["zone", "setting_value", "time_delay_ms"]:
                if key in data and data[key] is not None:
                    properties[key] = data[key]

        elif relation_type == RelationshipType.HAS_CAPACITY.value:
            for key in ["value", "unit"]:
                if key in data and data[key] is not None:
                    properties[key] = data[key]

        return properties
