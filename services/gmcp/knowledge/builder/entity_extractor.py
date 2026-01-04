"""
Entity extraction for knowledge graph construction.

Extracts equipment entities from various data sources and converts
them to graph nodes.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from ..ontology import EquipmentLabel, NodeLabel

logger = logging.getLogger(__name__)


@dataclass
class ExtractedEntity:
    """Represents an extracted entity for the knowledge graph."""

    id: str
    label: str
    properties: Dict[str, Any] = field(default_factory=dict)
    source: str = ""  # Source of extraction (e.g., "scada", "cim", "manual")
    confidence: float = 1.0  # Extraction confidence (0-1)
    additional_labels: List[str] = field(default_factory=list)

    def to_cypher_properties(self) -> str:
        """Convert properties to Cypher property string."""
        if not self.properties:
            return "{}"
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
            elif isinstance(value, list):
                # Handle list properties
                if all(isinstance(x, str) for x in value):
                    list_str = ", ".join(f"'{x}'" for x in value)
                    props.append(f"{key}: [{list_str}]")
                else:
                    list_str = ", ".join(str(x) for x in value)
                    props.append(f"{key}: [{list_str}]")
        return "{" + ", ".join(props) + "}"


class EntityExtractor:
    """
    Extracts entities from equipment data for knowledge graph construction.

    Supports extraction from:
    - CIM/XML data
    - SCADA measurements
    - CSV/JSON equipment lists
    - Manual entries
    """

    def __init__(self):
        """Initialize entity extractor."""
        self._label_patterns = self._build_label_patterns()
        self._voltage_patterns = self._build_voltage_patterns()

    def _build_label_patterns(self) -> Dict[str, re.Pattern]:
        """Build regex patterns for equipment type detection."""
        return {
            NodeLabel.SUBSTATION.value: re.compile(
                r"(变电站|substation|sub\s*st|ss)", re.IGNORECASE
            ),
            NodeLabel.TRANSFORMER.value: re.compile(
                r"(变压器|主变|transformer|trans|xfmr|tr)", re.IGNORECASE
            ),
            NodeLabel.LINE.value: re.compile(
                r"(线路|输电线|line|feeder|cable)", re.IGNORECASE
            ),
            NodeLabel.BUSBAR.value: re.compile(
                r"(母线|busbar|bus|bb)", re.IGNORECASE
            ),
            NodeLabel.SWITCH.value: re.compile(
                r"(开关|断路器|隔离开关|switch|breaker|cb|ds|sw)", re.IGNORECASE
            ),
            NodeLabel.LOAD.value: re.compile(
                r"(负荷|load|consumer)", re.IGNORECASE
            ),
            NodeLabel.PROTECTION.value: re.compile(
                r"(保护|继电器|protection|relay|prot)", re.IGNORECASE
            ),
        }

    def _build_voltage_patterns(self) -> List[re.Pattern]:
        """Build regex patterns for voltage level extraction."""
        return [
            re.compile(r"(\d+(?:\.\d+)?)\s*[kK][vV]"),
            re.compile(r"(\d+(?:\.\d+)?)\s*千伏"),
        ]

    def extract_from_dict(
        self,
        data: Dict[str, Any],
        source: str = "json",
    ) -> Optional[ExtractedEntity]:
        """
        Extract entity from dictionary data.

        Args:
            data: Dictionary containing entity data
            source: Source identifier

        Returns:
            ExtractedEntity or None if extraction fails
        """
        # Try to get or generate ID
        entity_id = data.get("id") or data.get("mRID") or str(uuid4())

        # Determine label from explicit type or infer from name
        label = self._determine_label(data)
        if not label:
            logger.warning(f"Could not determine label for entity: {data}")
            return None

        # Extract properties
        properties = self._extract_properties(data, label)
        properties["id"] = entity_id

        return ExtractedEntity(
            id=entity_id,
            label=label,
            properties=properties,
            source=source,
        )

    def extract_from_cim(
        self,
        cim_element: Dict[str, Any],
    ) -> Optional[ExtractedEntity]:
        """
        Extract entity from CIM XML element data.

        Args:
            cim_element: CIM element as dictionary

        Returns:
            ExtractedEntity or None if extraction fails
        """
        # Get CIM class type
        cim_type = cim_element.get("@type") or cim_element.get("type") or ""

        # Map CIM type to our label
        label = self._map_cim_type(cim_type)
        if not label:
            return None

        # Get ID (CIM uses mRID)
        entity_id = cim_element.get("mRID") or cim_element.get("@rdf:ID") or str(uuid4())

        # Extract CIM-specific properties
        properties = self._extract_cim_properties(cim_element, label)
        properties["id"] = entity_id

        return ExtractedEntity(
            id=entity_id,
            label=label,
            properties=properties,
            source="cim",
        )

    def extract_batch(
        self,
        data_list: List[Dict[str, Any]],
        source: str = "batch",
    ) -> List[ExtractedEntity]:
        """
        Extract entities from a batch of data.

        Args:
            data_list: List of entity data dictionaries
            source: Source identifier

        Returns:
            List of extracted entities
        """
        entities = []
        for data in data_list:
            entity = self.extract_from_dict(data, source)
            if entity:
                entities.append(entity)
        return entities

    def _determine_label(self, data: Dict[str, Any]) -> Optional[str]:
        """Determine entity label from data."""
        # Check explicit type field
        explicit_type = (
            data.get("type")
            or data.get("equipment_type")
            or data.get("class")
            or data.get("label")
        )

        if explicit_type:
            # Normalize type string
            explicit_type = explicit_type.strip()
            # Check if it matches any known label
            for label in NodeLabel:
                if explicit_type.lower() == label.value.lower():
                    return label.value
            # Try pattern matching
            for label, pattern in self._label_patterns.items():
                if pattern.search(explicit_type):
                    return label

        # Infer from name
        name = data.get("name") or data.get("alias_name") or ""
        for label, pattern in self._label_patterns.items():
            if pattern.search(name):
                return label

        return None

    def _map_cim_type(self, cim_type: str) -> Optional[str]:
        """Map CIM type to knowledge graph label."""
        cim_mappings = {
            "Substation": NodeLabel.SUBSTATION.value,
            "PowerTransformer": NodeLabel.TRANSFORMER.value,
            "TransformerWinding": NodeLabel.TRANSFORMER.value,
            "ACLineSegment": NodeLabel.LINE.value,
            "BusbarSection": NodeLabel.BUSBAR.value,
            "Breaker": NodeLabel.SWITCH.value,
            "Disconnector": NodeLabel.SWITCH.value,
            "LoadBreakSwitch": NodeLabel.SWITCH.value,
            "EnergyConsumer": NodeLabel.LOAD.value,
            "ProtectionEquipment": NodeLabel.PROTECTION.value,
            "CurrentRelay": NodeLabel.PROTECTION.value,
        }
        return cim_mappings.get(cim_type)

    def _extract_properties(
        self,
        data: Dict[str, Any],
        label: str,
    ) -> Dict[str, Any]:
        """Extract relevant properties based on label."""
        properties = {}

        # Common properties
        common_keys = [
            "name",
            "description",
            "alias_name",
            "status",
            "created_at",
            "updated_at",
        ]
        for key in common_keys:
            if key in data and data[key] is not None:
                properties[key] = data[key]

        # Label-specific properties
        if label == NodeLabel.SUBSTATION.value:
            self._extract_substation_props(data, properties)
        elif label == NodeLabel.TRANSFORMER.value:
            self._extract_transformer_props(data, properties)
        elif label == NodeLabel.LINE.value:
            self._extract_line_props(data, properties)
        elif label == NodeLabel.BUSBAR.value:
            self._extract_busbar_props(data, properties)
        elif label == NodeLabel.SWITCH.value:
            self._extract_switch_props(data, properties)
        elif label == NodeLabel.LOAD.value:
            self._extract_load_props(data, properties)
        elif label == NodeLabel.PROTECTION.value:
            self._extract_protection_props(data, properties)

        return properties

    def _extract_substation_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract substation-specific properties."""
        keys = [
            "voltage_levels",
            "region",
            "latitude",
            "longitude",
            "commissioned_date",
        ]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_transformer_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract transformer-specific properties."""
        keys = [
            "rated_capacity_mva",
            "voltage_ratio",
            "winding_type",
            "cooling_type",
            "manufacturer",
            "serial_number",
        ]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_line_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract line-specific properties."""
        keys = [
            "voltage_level",
            "length_km",
            "line_type",
            "conductor_type",
            "impedance_r",
            "impedance_x",
            "impedance_b",
        ]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_busbar_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract busbar-specific properties."""
        keys = ["voltage_level", "busbar_type"]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_switch_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract switch-specific properties."""
        keys = [
            "switch_type",
            "position",
            "controllable",
            "rated_current_a",
            "rated_voltage_kv",
        ]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_load_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract load-specific properties."""
        keys = ["load_type", "rated_power_kw", "priority", "area"]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_protection_props(
        self, data: Dict[str, Any], props: Dict[str, Any]
    ) -> None:
        """Extract protection-specific properties."""
        keys = ["protection_type", "zone", "setting_value", "time_delay_ms"]
        for key in keys:
            if key in data and data[key] is not None:
                props[key] = data[key]

    def _extract_cim_properties(
        self,
        element: Dict[str, Any],
        label: str,
    ) -> Dict[str, Any]:
        """Extract properties from CIM element."""
        properties = {}

        # CIM common properties
        cim_common = {
            "IdentifiedObject.name": "name",
            "IdentifiedObject.description": "description",
            "IdentifiedObject.aliasName": "alias_name",
        }

        for cim_key, prop_key in cim_common.items():
            if cim_key in element:
                properties[prop_key] = element[cim_key]

        # CIM-specific mappings
        if label == NodeLabel.TRANSFORMER.value:
            if "PowerTransformer.ratedS" in element:
                properties["rated_capacity_mva"] = element["PowerTransformer.ratedS"]

        if label == NodeLabel.LINE.value:
            if "Conductor.length" in element:
                properties["length_km"] = element["Conductor.length"]
            if "ACLineSegment.r" in element:
                properties["impedance_r"] = element["ACLineSegment.r"]
            if "ACLineSegment.x" in element:
                properties["impedance_x"] = element["ACLineSegment.x"]

        if label == NodeLabel.SWITCH.value:
            if "Switch.open" in element:
                properties["position"] = "open" if element["Switch.open"] else "closed"

        return properties

    def extract_voltage_level(self, text: str) -> Optional[str]:
        """
        Extract voltage level from text.

        Args:
            text: Text containing voltage information

        Returns:
            Normalized voltage level string (e.g., "110kV")
        """
        for pattern in self._voltage_patterns:
            match = pattern.search(text)
            if match:
                voltage = float(match.group(1))
                return f"{int(voltage) if voltage == int(voltage) else voltage}kV"
        return None
