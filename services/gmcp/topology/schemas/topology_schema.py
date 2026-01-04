"""
Topology graph schema definitions for API requests and responses.

Defines the complete graph structure and API schemas for:
- Topology queries and responses
- Link prediction
- Anomaly detection
"""

from datetime import datetime
from typing import Any, Optional

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .edge_types import EdgeBase, EdgeTypeEnum
from .node_types import NodeBase, NodeTypeEnum


class GraphMetadata(BaseModel):
    """Metadata about a topology graph."""

    model_config = ConfigDict(frozen=True)

    total_nodes: int = Field(..., ge=0, description="Total number of nodes")
    total_edges: int = Field(..., ge=0, description="Total number of edges")
    embedding_dim: int = Field(default=128, ge=1, description="Node embedding dimension")
    node_type_counts: dict[str, int] = Field(
        default_factory=dict,
        description="Count of each node type",
    )
    edge_type_counts: dict[str, int] = Field(
        default_factory=dict,
        description="Count of each edge type",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the topology snapshot",
    )
    version: str = Field(default="1.0", description="Topology version")


class TopologyNodeResponse(BaseModel):
    """Extended node response with embedding information."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    id: str = Field(..., description="Node identifier")
    name: str = Field(default="", description="Node display name")
    node_type: NodeTypeEnum = Field(..., description="Type of the node")
    properties: dict[str, Any] = Field(default_factory=dict, description="Node properties")
    embedding: Optional[list[float]] = Field(
        default=None,
        description="Node embedding vector",
    )

    @field_validator("embedding", mode="before")
    @classmethod
    def convert_ndarray_to_list(cls, v: Any) -> Optional[list[float]]:
        """Convert numpy array to list if needed."""
        if v is None:
            return None
        if isinstance(v, np.ndarray):
            return v.tolist()
        return v


class TopologyGraphRequest(BaseModel):
    """Request for topology graph retrieval."""

    model_config = ConfigDict(populate_by_name=True)

    region: Optional[str] = Field(default=None, description="Filter by region")
    voltage_level: Optional[str] = Field(default=None, description="Filter by voltage level")
    include_embeddings: bool = Field(
        default=True,
        description="Whether to include node embeddings",
    )
    max_nodes: Optional[int] = Field(
        default=None,
        ge=1,
        le=100000,
        description="Maximum number of nodes to return",
    )
    node_types: Optional[list[NodeTypeEnum]] = Field(
        default=None,
        description="Filter by node types",
    )
    substation_ids: Optional[list[str]] = Field(
        default=None,
        description="Filter by substation IDs",
    )


class TopologyEdgeResponse(BaseModel):
    """Edge response for API."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    id: str = Field(..., description="Edge identifier")
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    edge_type: EdgeTypeEnum = Field(..., description="Type of the edge")
    properties: dict[str, Any] = Field(default_factory=dict, description="Edge properties")


class TopologyGraphResponse(BaseModel):
    """Response containing the topology graph."""

    model_config = ConfigDict(populate_by_name=True)

    nodes: list[TopologyNodeResponse] = Field(
        default_factory=list,
        description="List of nodes in the graph",
    )
    edges: list[TopologyEdgeResponse] = Field(
        default_factory=list,
        description="List of edges in the graph",
    )
    metadata: GraphMetadata = Field(..., description="Graph metadata")


class LinkPredictionRequest(BaseModel):
    """Request for link prediction between two nodes."""

    model_config = ConfigDict(populate_by_name=True)

    node_a_id: str = Field(..., min_length=1, description="First node ID")
    node_b_id: str = Field(..., min_length=1, description="Second node ID")
    include_explanation: bool = Field(
        default=False,
        description="Whether to include prediction explanation",
    )


class LinkPredictionResponse(BaseModel):
    """Response for link prediction."""

    model_config = ConfigDict(populate_by_name=True)

    node_a: str = Field(..., description="First node ID")
    node_b: str = Field(..., description="Second node ID")
    probability: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Probability of connection existing",
    )
    predicted: bool = Field(..., description="Whether connection is predicted to exist")
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence level of the prediction",
    )
    explanation: Optional[str] = Field(
        default=None,
        description="Human-readable explanation of the prediction",
    )


class AnomalySeverity(str):
    """Anomaly severity levels."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AnomalyResponse(BaseModel):
    """Response for topology anomaly detection."""

    model_config = ConfigDict(populate_by_name=True)

    anomaly_type: str = Field(..., description="Type of anomaly detected")
    node_id: Optional[str] = Field(default=None, description="Affected node ID")
    edge_id: Optional[str] = Field(default=None, description="Affected edge ID")
    severity: str = Field(default="warning", description="Anomaly severity level")
    description: str = Field(..., description="Human-readable description")
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence level of the detection",
    )
    recommended_action: Optional[str] = Field(
        default=None,
        description="Recommended corrective action",
    )
    detected_at: datetime = Field(
        default_factory=datetime.now,
        description="When the anomaly was detected",
    )


class ChangeDetectionRequest(BaseModel):
    """Request for topology change detection."""

    model_config = ConfigDict(populate_by_name=True)

    start_time: datetime = Field(..., description="Start of time window")
    end_time: datetime = Field(..., description="End of time window")
    region: Optional[str] = Field(default=None, description="Filter by region")
    include_minor_changes: bool = Field(
        default=False,
        description="Whether to include minor changes",
    )


class TopologyChange(BaseModel):
    """Detected topology change."""

    model_config = ConfigDict(populate_by_name=True)

    change_type: str = Field(..., description="Type of change detected")
    timestamp: datetime = Field(..., description="When the change occurred")
    affected_nodes: list[str] = Field(
        default_factory=list,
        description="Node IDs affected by the change",
    )
    affected_edges: list[str] = Field(
        default_factory=list,
        description="Edge IDs affected by the change",
    )
    severity: str = Field(default="info", description="Change severity")
    description: str = Field(default="", description="Change description")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Detection confidence")


class ChangeDetectionResponse(BaseModel):
    """Response for topology change detection."""

    model_config = ConfigDict(populate_by_name=True)

    changes: list[TopologyChange] = Field(
        default_factory=list,
        description="List of detected changes",
    )
    total_changes: int = Field(default=0, ge=0, description="Total number of changes")
    time_range: dict[str, datetime] = Field(
        default_factory=dict,
        description="Analyzed time range",
    )
