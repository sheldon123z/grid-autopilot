"""
Schema definitions for GMCP Topology Service.

Provides Pydantic schemas for API request/response validation
and internal data representation.
"""

from .edge_types import (ContainsEdge, ControlsEdge, EdgeBase, EdgeTypeEnum,
                         ElectricalConnectionEdge, Impedance)
from .node_types import (BusbarNode, BusbarType, Coordinates, LineSegmentNode,
                         LineType, NodeBase, NodeStatus, NodeTypeEnum,
                         SubstationNode, SwitchNode, SwitchStatus, SwitchType,
                         TransformerNode, WindingType)
from .topology_schema import (AnomalyResponse, GraphMetadata,
                              LinkPredictionRequest, LinkPredictionResponse,
                              TopologyGraphRequest, TopologyGraphResponse,
                              TopologyNodeResponse)

__all__ = [
    # Node types
    "NodeTypeEnum",
    "NodeStatus",
    "NodeBase",
    "SubstationNode",
    "BusbarNode",
    "BusbarType",
    "SwitchNode",
    "SwitchType",
    "SwitchStatus",
    "TransformerNode",
    "WindingType",
    "LineSegmentNode",
    "LineType",
    "Coordinates",
    # Edge types
    "EdgeTypeEnum",
    "EdgeBase",
    "ElectricalConnectionEdge",
    "ContainsEdge",
    "ControlsEdge",
    "Impedance",
    # Topology schema
    "TopologyGraphRequest",
    "TopologyGraphResponse",
    "TopologyNodeResponse",
    "GraphMetadata",
    "LinkPredictionRequest",
    "LinkPredictionResponse",
    "AnomalyResponse",
]
