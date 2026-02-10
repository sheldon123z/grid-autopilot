"""
Client for gmcp-topology service.

Provides topology graph data for scene construction and equipment relationships.
"""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class TopologyNode(BaseModel):
    """Node from topology service."""

    id: str = Field(..., description="Node identifier")
    type: str = Field(..., description="Node type (substation, busbar, switch, etc.)")
    name: str = Field(default="", description="Node name")
    properties: dict[str, Any] = Field(default_factory=dict)


class TopologyEdge(BaseModel):
    """Edge from topology service."""

    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    type: str = Field(default="connected", description="Edge type")
    properties: dict[str, Any] = Field(default_factory=dict)


class TopologyGraph(BaseModel):
    """Topology graph response."""

    nodes: list[TopologyNode] = Field(default_factory=list)
    edges: list[TopologyEdge] = Field(default_factory=list)
    graph_embedding: list[float] | None = None


class TopologyClientConfig(BaseModel):
    """Topology client configuration."""

    base_url: str = "http://gmcp-topology:8005"
    timeout_seconds: float = 10.0


class TopologyClient:
    """HTTP client for topology service."""

    def __init__(self, config: TopologyClientConfig | None = None):
        self.config = config or TopologyClientConfig()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.config.base_url,
                timeout=self.config.timeout_seconds,
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check if topology service is healthy."""
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Topology service health check failed: {e}")
            return False

    async def get_topology(
        self,
        region: str | None = None,
        voltage_level: str | None = None,
    ) -> TopologyGraph:
        """
        Get topology graph for a region/voltage level.

        Args:
            region: Filter by grid region
            voltage_level: Filter by voltage level

        Returns:
            Topology graph with nodes and edges
        """
        client = await self._get_client()
        params = {}
        if region:
            params["region"] = region
        if voltage_level:
            params["voltage_level"] = voltage_level

        try:
            response = await client.get("/api/v1/graph", params=params)
            response.raise_for_status()
            data = response.json()
            return TopologyGraph(
                nodes=[TopologyNode(**n) for n in data.get("nodes", [])],
                edges=[TopologyEdge(**e) for e in data.get("edges", [])],
                graph_embedding=data.get("graph_embedding"),
            )
        except httpx.HTTPStatusError as e:
            logger.error(f"Topology service error: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Failed to get topology: {e}")
            raise

    async def get_node(self, node_id: str) -> TopologyNode | None:
        """
        Get a single node by ID.

        Args:
            node_id: Node identifier

        Returns:
            Node data or None if not found
        """
        client = await self._get_client()
        try:
            response = await client.get(f"/api/v1/nodes/{node_id}")
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return TopologyNode(**response.json())
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
        except Exception as e:
            logger.error(f"Failed to get node {node_id}: {e}")
            raise

    async def get_connected_nodes(
        self,
        node_id: str,
        max_depth: int = 1,
    ) -> list[TopologyNode]:
        """
        Get nodes connected to a given node.

        Args:
            node_id: Starting node ID
            max_depth: Maximum traversal depth

        Returns:
            List of connected nodes
        """
        client = await self._get_client()
        try:
            response = await client.get(
                f"/api/v1/nodes/{node_id}/connected",
                params={"max_depth": max_depth},
            )
            response.raise_for_status()
            data = response.json()
            return [TopologyNode(**n) for n in data.get("nodes", [])]
        except Exception as e:
            logger.error(f"Failed to get connected nodes for {node_id}: {e}")
            raise

    async def get_subgraph(
        self,
        node_ids: list[str],
        include_edges: bool = True,
    ) -> TopologyGraph:
        """
        Get subgraph containing specified nodes.

        Args:
            node_ids: List of node IDs to include
            include_edges: Whether to include edges between nodes

        Returns:
            Subgraph containing the specified nodes
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/api/v1/subgraph",
                json={
                    "node_ids": node_ids,
                    "include_edges": include_edges,
                },
            )
            response.raise_for_status()
            data = response.json()
            return TopologyGraph(
                nodes=[TopologyNode(**n) for n in data.get("nodes", [])],
                edges=[TopologyEdge(**e) for e in data.get("edges", [])],
            )
        except Exception as e:
            logger.error(f"Failed to get subgraph: {e}")
            raise

    async def get_node_types(self) -> dict[str, int]:
        """
        Get available node types with their indices.

        Returns:
            Mapping of node type names to indices
        """
        client = await self._get_client()
        try:
            response = await client.get("/api/v1/node-types")
            response.raise_for_status()
            return response.json().get("node_types", {})
        except Exception as e:
            logger.error(f"Failed to get node types: {e}")
            raise
