"""
Client for gmcp-knowledge service.

Provides knowledge graph data for equipment metadata and relationships.
"""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class Entity(BaseModel):
    """Entity from knowledge graph."""

    entity_id: str
    entity_type: str
    name: str
    properties: dict[str, Any] = Field(default_factory=dict)


class Relation(BaseModel):
    """Relation from knowledge graph."""

    source_id: str
    target_id: str
    relation_type: str
    properties: dict[str, Any] = Field(default_factory=dict)


class QueryResult(BaseModel):
    """Result from knowledge graph query."""

    results: list[dict[str, Any]]
    count: int
    execution_time_ms: float


class ReasoningResult(BaseModel):
    """Result from knowledge graph reasoning."""

    paths: list[list[dict[str, Any]]]
    insights: list[str]
    confidence: float
    execution_time_ms: float


class KnowledgeClientConfig(BaseModel):
    """Knowledge client configuration."""

    base_url: str = "http://gmcp-knowledge:8007"
    timeout_seconds: float = 10.0


class KnowledgeClient:
    """HTTP client for knowledge graph service."""

    def __init__(self, config: KnowledgeClientConfig | None = None):
        self.config = config or KnowledgeClientConfig()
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
        """Check if knowledge service is healthy."""
        try:
            client = await self._get_client()
            response = await client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Knowledge service health check failed: {e}")
            return False

    async def get_entity(self, entity_id: str) -> Entity | None:
        """
        Get entity by ID.

        Args:
            entity_id: Entity identifier

        Returns:
            Entity data or None if not found
        """
        client = await self._get_client()
        try:
            response = await client.get(f"/api/v1/entities/{entity_id}")
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return Entity(**response.json())
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise
        except Exception as e:
            logger.error(f"Failed to get entity {entity_id}: {e}")
            raise

    async def get_equipment_metadata(self, equipment_id: str) -> dict[str, Any]:
        """
        Get equipment metadata from knowledge graph.

        Args:
            equipment_id: Equipment identifier

        Returns:
            Equipment metadata dictionary
        """
        entity = await self.get_entity(equipment_id)
        if entity:
            return {
                "entity_type": entity.entity_type,
                "name": entity.name,
                **entity.properties,
            }
        return {}

    async def query(
        self,
        query: str,
        is_cypher: bool = True,
        parameters: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> QueryResult:
        """
        Execute a knowledge graph query.

        Args:
            query: Cypher query or natural language query
            is_cypher: Whether the query is Cypher
            parameters: Query parameters
            limit: Maximum results

        Returns:
            Query results
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/api/v1/query",
                json={
                    "query": query,
                    "is_cypher": is_cypher,
                    "parameters": parameters or {},
                    "limit": limit,
                },
            )
            response.raise_for_status()
            return QueryResult(**response.json())
        except Exception as e:
            logger.error(f"Knowledge query failed: {e}")
            raise

    async def reason(
        self,
        start_entity_id: str,
        reasoning_type: str = "path",
        max_depth: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> ReasoningResult:
        """
        Execute reasoning/inference on the knowledge graph.

        Args:
            start_entity_id: Starting entity for reasoning
            reasoning_type: Type of reasoning (path, impact, cause)
            max_depth: Maximum traversal depth
            filters: Additional filters

        Returns:
            Reasoning results with paths and insights
        """
        client = await self._get_client()
        try:
            response = await client.post(
                "/api/v1/reason",
                json={
                    "start_entity_id": start_entity_id,
                    "reasoning_type": reasoning_type,
                    "max_depth": max_depth,
                    "filters": filters or {},
                },
            )
            response.raise_for_status()
            return ReasoningResult(**response.json())
        except Exception as e:
            logger.error(f"Knowledge reasoning failed: {e}")
            raise

    async def get_ontology(self) -> dict[str, list[str]]:
        """
        Get knowledge graph ontology.

        Returns:
            Dictionary with entity_types and relation_types
        """
        client = await self._get_client()
        try:
            response = await client.get("/api/v1/ontology")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get ontology: {e}")
            raise

    async def get_equipment_relations(
        self,
        equipment_id: str,
        relation_types: list[str] | None = None,
    ) -> list[Relation]:
        """
        Get relations for an equipment entity.

        Args:
            equipment_id: Equipment identifier
            relation_types: Filter by relation types

        Returns:
            List of relations
        """
        # Build Cypher query
        if relation_types:
            type_filter = "|".join(relation_types)
            query = f"""
            MATCH (e {{entity_id: $entity_id}})-[r:{type_filter}]-(other)
            RETURN e, r, other
            """
        else:
            query = """
            MATCH (e {entity_id: $entity_id})-[r]-(other)
            RETURN e, r, other
            """

        result = await self.query(
            query=query,
            parameters={"entity_id": equipment_id},
            limit=100,
        )

        # Parse relations from results
        relations = []
        for row in result.results:
            if "r" in row:
                relations.append(
                    Relation(
                        source_id=row.get("e", {}).get("entity_id", ""),
                        target_id=row.get("other", {}).get("entity_id", ""),
                        relation_type=row.get("r", {}).get("type", ""),
                        properties=row.get("r", {}).get("properties", {}),
                    )
                )

        return relations
