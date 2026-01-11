"""Query Topology Tool.

This tool queries the grid topology service to retrieve
equipment and connection information for scheduling.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field

from agent.tools.base import BaseTool, ToolInput, ToolResult, ToolStatus


class TopologyNode(BaseModel):
    """Represents a node in the grid topology.

    Attributes:
        id: Unique identifier of the node.
        name: Display name of the node.
        type: Type of equipment (transformer, breaker, bus, etc.).
        voltage_level: Voltage level in kV.
        status: Current operational status.
        location: Physical location identifier.
        attributes: Additional equipment attributes.
    """

    id: str = Field(description="Node unique identifier")
    name: str = Field(description="Display name")
    type: str = Field(description="Equipment type")
    voltage_level: float = Field(description="Voltage level in kV")
    status: str = Field(default="normal", description="Operational status")
    location: Optional[str] = Field(default=None, description="Location ID")
    attributes: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional attributes"
    )


class TopologyEdge(BaseModel):
    """Represents an edge (connection) in the grid topology.

    Attributes:
        id: Unique identifier of the edge.
        source: Source node ID.
        target: Target node ID.
        type: Connection type (line, cable, switch, etc.).
        status: Current connection status.
        impedance: Electrical impedance if applicable.
    """

    id: str = Field(description="Edge unique identifier")
    source: str = Field(description="Source node ID")
    target: str = Field(description="Target node ID")
    type: str = Field(description="Connection type")
    status: str = Field(default="closed", description="Connection status")
    impedance: Optional[float] = Field(
        default=None,
        description="Impedance value"
    )


class TopologyQueryInput(ToolInput):
    """Input parameters for topology query.

    Attributes:
        node_ids: Specific node IDs to query.
        node_types: Filter by node types.
        voltage_levels: Filter by voltage levels.
        include_edges: Whether to include edge information.
        max_depth: Maximum traversal depth from specified nodes.
        region: Filter by region/substation.
    """

    node_ids: Optional[list[str]] = Field(
        default=None,
        description="Specific node IDs to query"
    )
    node_types: Optional[list[str]] = Field(
        default=None,
        description="Filter by equipment types"
    )
    voltage_levels: Optional[list[float]] = Field(
        default=None,
        description="Filter by voltage levels (kV)"
    )
    include_edges: bool = Field(
        default=True,
        description="Include edge information"
    )
    max_depth: int = Field(
        default=2,
        ge=0,
        le=10,
        description="Maximum traversal depth"
    )
    region: Optional[str] = Field(
        default=None,
        description="Filter by region/substation"
    )


class TopologyQueryResult(BaseModel):
    """Result of a topology query.

    Attributes:
        nodes: List of topology nodes.
        edges: List of topology edges.
        total_nodes: Total number of nodes found.
        total_edges: Total number of edges found.
        query_scope: Description of the query scope.
    """

    nodes: list[TopologyNode] = Field(
        default_factory=list,
        description="Topology nodes"
    )
    edges: list[TopologyEdge] = Field(
        default_factory=list,
        description="Topology edges"
    )
    total_nodes: int = Field(default=0, description="Total nodes found")
    total_edges: int = Field(default=0, description="Total edges found")
    query_scope: str = Field(default="", description="Query scope description")


class QueryTopologyTool(BaseTool[TopologyQueryResult]):
    """Tool for querying grid topology information.

    This tool interfaces with the GMCP Topology service to retrieve
    equipment and connection information needed for scheduling decisions.
    """

    def __init__(self, topology_service_url: str = "http://gmcp-topology:8080"):
        """Initialize the topology query tool.

        Args:
            topology_service_url: URL of the topology service.
        """
        super().__init__(
            name="query_topology",
            description=(
                "Query the grid topology to get equipment and connection "
                "information. Use this to understand the grid structure "
                "before making scheduling decisions."
            ),
            version="1.0.0"
        )
        self.topology_service_url = topology_service_url

    async def execute(
        self,
        input_data: TopologyQueryInput
    ) -> ToolResult[TopologyQueryResult]:
        """Execute the topology query.

        In production, this would call the actual topology service.
        Currently returns mock data for development.

        Args:
            input_data: Query parameters.

        Returns:
            ToolResult containing topology data.
        """
        try:
            # Mock implementation - replace with actual service call
            result = await self._mock_query(input_data)
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data=result,
                metadata={
                    "service_url": self.topology_service_url,
                    "query_params": input_data.model_dump(exclude_none=True)
                }
            )
        except Exception as e:
            return ToolResult(
                status=ToolStatus.FAILURE,
                error=f"Topology query failed: {str(e)}",
                metadata={"exception_type": type(e).__name__}
            )

    async def _mock_query(
        self,
        input_data: TopologyQueryInput
    ) -> TopologyQueryResult:
        """Generate mock topology data for development.

        Args:
            input_data: Query parameters.

        Returns:
            Mock topology query result.
        """
        # Generate mock nodes
        mock_nodes = [
            TopologyNode(
                id="T1-220kV",
                name="220kV Main Transformer #1",
                type="transformer",
                voltage_level=220.0,
                status="normal",
                location="Substation-A",
                attributes={"capacity_mva": 180, "cooling": "ONAN/ONAF"}
            ),
            TopologyNode(
                id="B1-220kV",
                name="220kV Bus #1",
                type="bus",
                voltage_level=220.0,
                status="normal",
                location="Substation-A"
            ),
            TopologyNode(
                id="CB1-220kV",
                name="220kV Circuit Breaker #1",
                type="breaker",
                voltage_level=220.0,
                status="closed",
                location="Substation-A",
                attributes={"interrupting_capacity": "40kA"}
            ),
            TopologyNode(
                id="T2-110kV",
                name="110kV Transformer #2",
                type="transformer",
                voltage_level=110.0,
                status="normal",
                location="Substation-A",
                attributes={"capacity_mva": 63, "cooling": "ONAN"}
            ),
        ]

        # Filter nodes based on input
        filtered_nodes = mock_nodes
        if input_data.node_ids:
            filtered_nodes = [
                n for n in filtered_nodes if n.id in input_data.node_ids
            ]
        if input_data.node_types:
            filtered_nodes = [
                n for n in filtered_nodes if n.type in input_data.node_types
            ]
        if input_data.voltage_levels:
            filtered_nodes = [
                n for n in filtered_nodes
                if n.voltage_level in input_data.voltage_levels
            ]
        if input_data.region:
            filtered_nodes = [
                n for n in filtered_nodes
                if n.location == input_data.region
            ]

        # Generate mock edges if requested
        edges = []
        if input_data.include_edges:
            edges = [
                TopologyEdge(
                    id="E1",
                    source="T1-220kV",
                    target="B1-220kV",
                    type="connection",
                    status="closed"
                ),
                TopologyEdge(
                    id="E2",
                    source="B1-220kV",
                    target="CB1-220kV",
                    type="switch",
                    status="closed"
                ),
                TopologyEdge(
                    id="E3",
                    source="CB1-220kV",
                    target="T2-110kV",
                    type="connection",
                    status="closed"
                ),
            ]

        return TopologyQueryResult(
            nodes=filtered_nodes,
            edges=edges,
            total_nodes=len(filtered_nodes),
            total_edges=len(edges),
            query_scope=f"Region: {input_data.region or 'all'}, "
                       f"Depth: {input_data.max_depth}"
        )

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input parameter schema.

        Returns:
            Dictionary containing the input schema.
        """
        return {
            "type": "object",
            "properties": {
                "node_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Specific node IDs to query"
                },
                "node_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "enum": ["transformer", "breaker", "bus", "line", "reactor"],
                    "description": "Filter by equipment types"
                },
                "voltage_levels": {
                    "type": "array",
                    "items": {"type": "number"},
                    "description": "Filter by voltage levels (kV)"
                },
                "include_edges": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include edge information"
                },
                "max_depth": {
                    "type": "integer",
                    "default": 2,
                    "minimum": 0,
                    "maximum": 10,
                    "description": "Maximum traversal depth"
                },
                "region": {
                    "type": "string",
                    "description": "Filter by region/substation"
                }
            },
            "required": []
        }
