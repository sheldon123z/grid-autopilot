"""
Ontology definitions for the GMCP Knowledge Graph.

This module provides CIM-based ontology extensions and equipment
type definitions for the electrical grid knowledge graph.
"""

from .cim_extension import (CIMClass, CIMProperty, CIMRelationship,
                            get_cim_schema)
from .equipment_ontology import (EquipmentLabel, EquipmentProperty, NodeLabel,
                                 RelationshipType, get_equipment_schema)

__all__ = [
    # CIM extension
    "CIMClass",
    "CIMProperty",
    "CIMRelationship",
    "get_cim_schema",
    # Equipment ontology
    "EquipmentLabel",
    "EquipmentProperty",
    "NodeLabel",
    "RelationshipType",
    "get_equipment_schema",
]
