"""
Topology models for Grid AutoPilot.

This module defines the power grid topology representation:
- TopologyNode: Node in the topology graph
- TopologyEdge: Edge connecting topology nodes
- TopologyGraph: Complete topology graph structure
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .base import GridBaseModel, VoltageLevel, generate_uuid


class NodeType(str, Enum):
    """Topology node type enumeration."""
    BUSBAR = "busbar"
    SUBSTATION = "substation"
    TRANSFORMER = "transformer"
    GENERATOR = "generator"
    LOAD = "load"
    CAPACITOR = "capacitor"
    REACTOR = "reactor"
    VIRTUAL = "virtual"


class EdgeType(str, Enum):
    """Topology edge type enumeration."""
    LINE = "line"
    TRANSFORMER = "transformer"
    SWITCH = "switch"
    VIRTUAL = "virtual"


class TopologyNode(GridBaseModel):
    """
    Node in the topology graph.

    Represents an electrical node in the power grid topology.
    """

    node_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the node",
    )
    name: str = Field(
        default="",
        max_length=255,
        description="Human-readable name of the node",
    )
    node_type: NodeType = Field(
        ...,
        description="Type of topology node",
    )
    voltage_level: Optional[VoltageLevel] = Field(
        default=None,
        description="Voltage level at this node",
    )
    substation_id: Optional[str] = Field(
        default=None,
        description="ID of the containing substation",
    )
    device_id: Optional[str] = Field(
        default=None,
        description="ID of the associated device",
    )
    island_id: Optional[str] = Field(
        default=None,
        description="ID of the electrical island this node belongs to",
    )
    is_energized: bool = Field(
        default=False,
        description="Whether the node is energized",
    )
    coordinates_x: Optional[float] = Field(
        default=None,
        description="X coordinate for visualization",
    )
    coordinates_y: Optional[float] = Field(
        default=None,
        description="Y coordinate for visualization",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional node properties",
    )


class TopologyEdge(GridBaseModel):
    """
    Edge in the topology graph.

    Represents an electrical connection between two topology nodes.
    """

    edge_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the edge",
    )
    source_id: str = Field(
        ...,
        min_length=1,
        description="ID of the source node",
    )
    target_id: str = Field(
        ...,
        min_length=1,
        description="ID of the target node",
    )
    edge_type: EdgeType = Field(
        ...,
        description="Type of topology edge",
    )
    device_id: Optional[str] = Field(
        default=None,
        description="ID of the associated device",
    )
    through_switch_id: Optional[str] = Field(
        default=None,
        description="ID of the switch this edge passes through",
    )
    is_closed: bool = Field(
        default=True,
        description="Whether the edge is electrically closed",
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
    rating_mva: float = Field(
        default=0.0,
        ge=0.0,
        description="Maximum power rating in MVA",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional edge properties",
    )

    @model_validator(mode="after")
    def validate_different_nodes(self) -> "TopologyEdge":
        """Ensure source and target are different nodes."""
        if self.source_id == self.target_id:
            raise ValueError("source_id and target_id must be different")
        return self


class TopologyIsland(BaseModel):
    """
    Electrical island in the topology.

    An island is a group of electrically connected nodes.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    island_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the island",
    )
    name: str = Field(
        default="",
        max_length=255,
        description="Human-readable name of the island",
    )
    node_ids: list[str] = Field(
        default_factory=list,
        description="List of node IDs in this island",
    )
    is_energized: bool = Field(
        default=False,
        description="Whether the island is energized",
    )
    voltage_level: Optional[VoltageLevel] = Field(
        default=None,
        description="Primary voltage level of the island",
    )
    generator_count: int = Field(
        default=0,
        ge=0,
        description="Number of generators in the island",
    )
    load_count: int = Field(
        default=0,
        ge=0,
        description="Number of loads in the island",
    )


class TopologyGraph(GridBaseModel):
    """
    Complete topology graph structure.

    Represents the entire power grid topology as a graph.
    """

    graph_id: str = Field(
        default_factory=generate_uuid,
        description="Unique identifier for the graph",
    )
    name: str = Field(
        default="",
        max_length=255,
        description="Human-readable name of the topology",
    )
    version: str = Field(
        default="1.0",
        description="Version of the topology",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp when the topology was generated",
    )
    nodes: list[TopologyNode] = Field(
        default_factory=list,
        description="List of nodes in the graph",
    )
    edges: list[TopologyEdge] = Field(
        default_factory=list,
        description="List of edges in the graph",
    )
    islands: list[TopologyIsland] = Field(
        default_factory=list,
        description="List of electrical islands",
    )
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional graph properties",
    )

    def get_node_by_id(self, node_id: str) -> Optional[TopologyNode]:
        """Find a node by its ID."""
        for node in self.nodes:
            if node.node_id == node_id:
                return node
        return None

    def get_edges_for_node(self, node_id: str) -> list[TopologyEdge]:
        """Get all edges connected to a node."""
        return [
            edge for edge in self.edges
            if edge.source_id == node_id or edge.target_id == node_id
        ]

    def get_adjacent_nodes(self, node_id: str) -> list[str]:
        """Get IDs of all nodes adjacent to a given node."""
        adjacent = set()
        for edge in self.edges:
            if edge.source_id == node_id:
                adjacent.add(edge.target_id)
            elif edge.target_id == node_id:
                adjacent.add(edge.source_id)
        return list(adjacent)

    def get_closed_edges(self) -> list[TopologyEdge]:
        """Get all edges that are electrically closed."""
        return [edge for edge in self.edges if edge.is_closed]

    def get_energized_nodes(self) -> list[TopologyNode]:
        """Get all energized nodes."""
        return [node for node in self.nodes if node.is_energized]

    def get_nodes_in_island(self, island_id: str) -> list[TopologyNode]:
        """Get all nodes in a specific island."""
        return [node for node in self.nodes if node.island_id == island_id]

    def node_count(self) -> int:
        """Return the number of nodes."""
        return len(self.nodes)

    def edge_count(self) -> int:
        """Return the number of edges."""
        return len(self.edges)

    def island_count(self) -> int:
        """Return the number of islands."""
        return len(self.islands)

    @field_validator("nodes", mode="after")
    @classmethod
    def validate_unique_node_ids(cls, v: list[TopologyNode]) -> list[TopologyNode]:
        """Ensure all node IDs are unique."""
        node_ids = [node.node_id for node in v]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("All node IDs must be unique")
        return v

    @field_validator("edges", mode="after")
    @classmethod
    def validate_unique_edge_ids(cls, v: list[TopologyEdge]) -> list[TopologyEdge]:
        """Ensure all edge IDs are unique."""
        edge_ids = [edge.edge_id for edge in v]
        if len(edge_ids) != len(set(edge_ids)):
            raise ValueError("All edge IDs must be unique")
        return v
