"""
Knowledge graph builder for constructing the power grid graph.

Provides high-level interface for building and updating the knowledge
graph from extracted entities and relationships.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

_CYPHER_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_]\w*$")


def _sanitize_cypher_identifier(name: str) -> str:
    """Sanitize a string for safe use as a Neo4j Cypher label or relationship type."""
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    if not sanitized or not sanitized[0].isalpha() and sanitized[0] != "_":
        sanitized = f"_{sanitized}"
    if not _CYPHER_IDENTIFIER_RE.match(sanitized):
        raise ValueError(f"Invalid Cypher identifier after sanitization: {name!r}")
    return sanitized


from ..neo4j_client import AsyncNeo4jClient, Neo4jClient
from .entity_extractor import EntityExtractor, ExtractedEntity
from .relation_extractor import ExtractedRelation, RelationExtractor

logger = logging.getLogger(__name__)


@dataclass
class GraphBuildResult:
    """Result of a graph build operation."""

    nodes_created: int = 0
    nodes_updated: int = 0
    nodes_deleted: int = 0
    relationships_created: int = 0
    relationships_updated: int = 0
    relationships_deleted: int = 0
    errors: list[str] = field(default_factory=list)
    duration_ms: float = 0.0

    def is_success(self) -> bool:
        """Check if the build was successful."""
        return len(self.errors) == 0

    def merge(self, other: "GraphBuildResult") -> "GraphBuildResult":
        """Merge another result into this one."""
        return GraphBuildResult(
            nodes_created=self.nodes_created + other.nodes_created,
            nodes_updated=self.nodes_updated + other.nodes_updated,
            nodes_deleted=self.nodes_deleted + other.nodes_deleted,
            relationships_created=self.relationships_created + other.relationships_created,
            relationships_updated=self.relationships_updated + other.relationships_updated,
            relationships_deleted=self.relationships_deleted + other.relationships_deleted,
            errors=self.errors + other.errors,
            duration_ms=self.duration_ms + other.duration_ms,
        )


class GraphBuilder:
    """
    Builds and maintains the power grid knowledge graph.

    Provides methods for:
    - Creating/updating nodes from entities
    - Creating/updating relationships
    - Batch operations
    - Schema management
    """

    def __init__(self, client: Neo4jClient):
        """
        Initialize graph builder.

        Args:
            client: Neo4j client instance
        """
        self.client = client
        self.entity_extractor = EntityExtractor()
        self.relation_extractor = RelationExtractor()

    def create_node(
        self,
        entity: ExtractedEntity,
        merge: bool = True,
    ) -> GraphBuildResult:
        """
        Create or merge a node in the graph.

        Args:
            entity: Entity to create
            merge: If True, merge with existing node

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        try:
            labels = [
                _sanitize_cypher_identifier(l) for l in [entity.label] + entity.additional_labels
            ]
            labels_str = ":".join(labels)

            if merge:
                query = f"""
                MERGE (n:{labels_str} {{id: $id}})
                SET n += $properties
                RETURN n
                """
            else:
                query = f"""
                CREATE (n:{labels_str})
                SET n = $properties
                RETURN n
                """

            props = dict(entity.properties)
            props["updated_at"] = datetime.now().isoformat()
            if not merge:
                props["created_at"] = datetime.now().isoformat()

            summary = self.client.execute_write(
                query,
                {"id": entity.id, "properties": props},
            )

            result.nodes_created = summary.get("nodes_created", 0)
            if result.nodes_created == 0 and merge:
                result.nodes_updated = 1

        except Exception as e:
            logger.error(f"Failed to create node {entity.id}: {e}")
            result.errors.append(f"Node {entity.id}: {str(e)}")

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    def create_relationship(
        self,
        relation: ExtractedRelation,
        merge: bool = True,
    ) -> GraphBuildResult:
        """
        Create or merge a relationship in the graph.

        Args:
            relation: Relationship to create
            merge: If True, merge with existing relationship

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        try:
            relation.to_cypher_properties()
            safe_rel_type = _sanitize_cypher_identifier(relation.relation_type)

            if merge:
                query = f"""
                MATCH (source {{id: $source_id}})
                MATCH (target {{id: $target_id}})
                MERGE (source)-[r:{safe_rel_type}]->(target)
                SET r += $properties
                RETURN r
                """
            else:
                query = f"""
                MATCH (source {{id: $source_id}})
                MATCH (target {{id: $target_id}})
                CREATE (source)-[r:{safe_rel_type}]->(target)
                SET r = $properties
                RETURN r
                """

            props = dict(relation.properties)
            props["updated_at"] = datetime.now().isoformat()

            summary = self.client.execute_write(
                query,
                {
                    "source_id": relation.source_id,
                    "target_id": relation.target_id,
                    "properties": props,
                },
            )

            result.relationships_created = summary.get("relationships_created", 0)
            if result.relationships_created == 0 and merge:
                result.relationships_updated = 1

        except Exception as e:
            logger.error(
                f"Failed to create relationship {relation.source_id}->" f"{relation.target_id}: {e}"
            )
            result.errors.append(
                f"Relationship {relation.source_id}->{relation.target_id}: {str(e)}"
            )

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    def build_from_entities(
        self,
        entities: list[ExtractedEntity],
        relations: list[ExtractedRelation] | None = None,
        batch_size: int = 100,
    ) -> GraphBuildResult:
        """
        Build graph from extracted entities and relations.

        Args:
            entities: List of entities to add
            relations: Optional list of relationships to add
            batch_size: Batch size for bulk operations

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        # Create nodes in batches
        for i in range(0, len(entities), batch_size):
            batch = entities[i : i + batch_size]
            batch_result = self._create_nodes_batch(batch)
            result = result.merge(batch_result)

        # Create relationships in batches
        if relations:
            for i in range(0, len(relations), batch_size):
                batch = relations[i : i + batch_size]
                batch_result = self._create_relationships_batch(batch)
                result = result.merge(batch_result)

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    def build_from_data(
        self,
        nodes_data: list[dict[str, Any]],
        relations_data: list[dict[str, Any]] | None = None,
        source: str = "data",
    ) -> GraphBuildResult:
        """
        Build graph from raw data dictionaries.

        Args:
            nodes_data: List of node data dictionaries
            relations_data: Optional list of relationship data dictionaries
            source: Source identifier

        Returns:
            GraphBuildResult
        """
        # Extract entities
        entities = self.entity_extractor.extract_batch(nodes_data, source)

        # Extract relations
        relations = None
        if relations_data:
            relations = self.relation_extractor.extract_batch(relations_data, source)

        return self.build_from_entities(entities, relations)

    def _create_nodes_batch(
        self,
        entities: list[ExtractedEntity],
    ) -> GraphBuildResult:
        """Create nodes in a batch using UNWIND."""
        result = GraphBuildResult()

        if not entities:
            return result

        try:
            # Group entities by label
            by_label: dict[str, list[ExtractedEntity]] = {}
            for entity in entities:
                if entity.label not in by_label:
                    by_label[entity.label] = []
                by_label[entity.label].append(entity)

            # Process each label group
            for label, label_entities in by_label.items():
                nodes_data = []
                for entity in label_entities:
                    props = dict(entity.properties)
                    props["id"] = entity.id
                    props["updated_at"] = datetime.now().isoformat()
                    nodes_data.append(props)

                query = f"""
                UNWIND $nodes AS node
                MERGE (n:{label} {{id: node.id}})
                SET n += node
                RETURN count(n) as count
                """

                summary = self.client.execute_write(query, {"nodes": nodes_data})
                result.nodes_created += summary.get("nodes_created", 0)
                result.nodes_updated += len(label_entities) - summary.get("nodes_created", 0)

        except Exception as e:
            logger.error(f"Failed to create nodes batch: {e}")
            result.errors.append(f"Batch nodes: {str(e)}")

        return result

    def _create_relationships_batch(
        self,
        relations: list[ExtractedRelation],
    ) -> GraphBuildResult:
        """Create relationships in a batch using UNWIND."""
        result = GraphBuildResult()

        if not relations:
            return result

        try:
            # Group relations by type
            by_type: dict[str, list[ExtractedRelation]] = {}
            for rel in relations:
                if rel.relation_type not in by_type:
                    by_type[rel.relation_type] = []
                by_type[rel.relation_type].append(rel)

            # Process each type group
            for rel_type, type_relations in by_type.items():
                rels_data = []
                for rel in type_relations:
                    rel_data = {
                        "source_id": rel.source_id,
                        "target_id": rel.target_id,
                        "properties": rel.properties,
                    }
                    rel_data["properties"]["updated_at"] = datetime.now().isoformat()
                    rels_data.append(rel_data)

                query = f"""
                UNWIND $rels AS rel
                MATCH (source {{id: rel.source_id}})
                MATCH (target {{id: rel.target_id}})
                MERGE (source)-[r:{rel_type}]->(target)
                SET r += rel.properties
                RETURN count(r) as count
                """

                summary = self.client.execute_write(query, {"rels": rels_data})
                result.relationships_created += summary.get("relationships_created", 0)
                result.relationships_updated += len(type_relations) - summary.get(
                    "relationships_created", 0
                )

        except Exception as e:
            logger.error(f"Failed to create relationships batch: {e}")
            result.errors.append(f"Batch relationships: {str(e)}")

        return result

    def delete_node(self, node_id: str) -> GraphBuildResult:
        """
        Delete a node and its relationships.

        Args:
            node_id: Node ID to delete

        Returns:
            GraphBuildResult
        """
        result = GraphBuildResult()

        try:
            query = """
            MATCH (n {id: $id})
            DETACH DELETE n
            RETURN count(n) as count
            """
            summary = self.client.execute_write(query, {"id": node_id})
            result.nodes_deleted = summary.get("nodes_deleted", 0)
            result.relationships_deleted = summary.get("relationships_deleted", 0)

        except Exception as e:
            logger.error(f"Failed to delete node {node_id}: {e}")
            result.errors.append(f"Delete node {node_id}: {str(e)}")

        return result

    def delete_relationship(
        self,
        source_id: str,
        target_id: str,
        relation_type: str | None = None,
    ) -> GraphBuildResult:
        """
        Delete a relationship.

        Args:
            source_id: Source node ID
            target_id: Target node ID
            relation_type: Optional relationship type filter

        Returns:
            GraphBuildResult
        """
        result = GraphBuildResult()

        try:
            if relation_type:
                safe_rel_type = _sanitize_cypher_identifier(relation_type)
                query = f"""
                MATCH (source {{id: $source_id}})-[r:{safe_rel_type}]->(target {{id: $target_id}})
                DELETE r
                RETURN count(r) as count
                """
            else:
                query = """
                MATCH (source {id: $source_id})-[r]->(target {id: $target_id})
                DELETE r
                RETURN count(r) as count
                """

            summary = self.client.execute_write(
                query, {"source_id": source_id, "target_id": target_id}
            )
            result.relationships_deleted = summary.get("relationships_deleted", 0)

        except Exception as e:
            logger.error(f"Failed to delete relationship {source_id}->{target_id}: {e}")
            result.errors.append(f"Delete relationship: {str(e)}")

        return result

    def clear_graph(self) -> GraphBuildResult:
        """
        Clear all nodes and relationships from the graph.

        WARNING: This deletes all data!

        Returns:
            GraphBuildResult
        """
        result = GraphBuildResult()

        try:
            query = """
            MATCH (n)
            DETACH DELETE n
            RETURN count(n) as count
            """
            summary = self.client.execute_write(query, {})
            result.nodes_deleted = summary.get("nodes_deleted", 0)
            result.relationships_deleted = summary.get("relationships_deleted", 0)
            logger.warning("Cleared all data from knowledge graph")

        except Exception as e:
            logger.error(f"Failed to clear graph: {e}")
            result.errors.append(f"Clear graph: {str(e)}")

        return result


class AsyncGraphBuilder:
    """
    Async version of the knowledge graph builder.

    Provides async methods for building and updating the knowledge graph.
    """

    def __init__(self, client: AsyncNeo4jClient):
        """
        Initialize async graph builder.

        Args:
            client: Async Neo4j client instance
        """
        self.client = client
        self.entity_extractor = EntityExtractor()
        self.relation_extractor = RelationExtractor()

    async def create_node(
        self,
        entity: ExtractedEntity,
        merge: bool = True,
    ) -> GraphBuildResult:
        """
        Create or merge a node in the graph.

        Args:
            entity: Entity to create
            merge: If True, merge with existing node

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        try:
            labels = [
                _sanitize_cypher_identifier(l) for l in [entity.label] + entity.additional_labels
            ]
            labels_str = ":".join(labels)

            if merge:
                query = f"""
                MERGE (n:{labels_str} {{id: $id}})
                SET n += $properties
                RETURN n
                """
            else:
                query = f"""
                CREATE (n:{labels_str})
                SET n = $properties
                RETURN n
                """

            props = dict(entity.properties)
            props["updated_at"] = datetime.now().isoformat()
            if not merge:
                props["created_at"] = datetime.now().isoformat()

            summary = await self.client.execute_write(
                query,
                {"id": entity.id, "properties": props},
            )

            result.nodes_created = summary.get("nodes_created", 0)
            if result.nodes_created == 0 and merge:
                result.nodes_updated = 1

        except Exception as e:
            logger.error(f"Failed to create node {entity.id}: {e}")
            result.errors.append(f"Node {entity.id}: {str(e)}")

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    async def create_relationship(
        self,
        relation: ExtractedRelation,
        merge: bool = True,
    ) -> GraphBuildResult:
        """
        Create or merge a relationship in the graph.

        Args:
            relation: Relationship to create
            merge: If True, merge with existing relationship

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        try:
            safe_rel_type = _sanitize_cypher_identifier(relation.relation_type)
            if merge:
                query = f"""
                MATCH (source {{id: $source_id}})
                MATCH (target {{id: $target_id}})
                MERGE (source)-[r:{safe_rel_type}]->(target)
                SET r += $properties
                RETURN r
                """
            else:
                query = f"""
                MATCH (source {{id: $source_id}})
                MATCH (target {{id: $target_id}})
                CREATE (source)-[r:{safe_rel_type}]->(target)
                SET r = $properties
                RETURN r
                """

            props = dict(relation.properties)
            props["updated_at"] = datetime.now().isoformat()

            summary = await self.client.execute_write(
                query,
                {
                    "source_id": relation.source_id,
                    "target_id": relation.target_id,
                    "properties": props,
                },
            )

            result.relationships_created = summary.get("relationships_created", 0)
            if result.relationships_created == 0 and merge:
                result.relationships_updated = 1

        except Exception as e:
            logger.error(
                f"Failed to create relationship {relation.source_id}->" f"{relation.target_id}: {e}"
            )
            result.errors.append(
                f"Relationship {relation.source_id}->{relation.target_id}: {str(e)}"
            )

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    async def build_from_entities(
        self,
        entities: list[ExtractedEntity],
        relations: list[ExtractedRelation] | None = None,
        batch_size: int = 100,
    ) -> GraphBuildResult:
        """
        Build graph from extracted entities and relations.

        Args:
            entities: List of entities to add
            relations: Optional list of relationships to add
            batch_size: Batch size for bulk operations

        Returns:
            GraphBuildResult
        """
        start_time = datetime.now()
        result = GraphBuildResult()

        # Create nodes in batches
        for i in range(0, len(entities), batch_size):
            batch = entities[i : i + batch_size]
            batch_result = await self._create_nodes_batch(batch)
            result = result.merge(batch_result)

        # Create relationships in batches
        if relations:
            for i in range(0, len(relations), batch_size):
                batch = relations[i : i + batch_size]
                batch_result = await self._create_relationships_batch(batch)
                result = result.merge(batch_result)

        result.duration_ms = (datetime.now() - start_time).total_seconds() * 1000
        return result

    async def _create_nodes_batch(
        self,
        entities: list[ExtractedEntity],
    ) -> GraphBuildResult:
        """Create nodes in a batch using UNWIND."""
        result = GraphBuildResult()

        if not entities:
            return result

        try:
            # Group entities by label
            by_label: dict[str, list[ExtractedEntity]] = {}
            for entity in entities:
                if entity.label not in by_label:
                    by_label[entity.label] = []
                by_label[entity.label].append(entity)

            # Process each label group
            for label, label_entities in by_label.items():
                nodes_data = []
                for entity in label_entities:
                    props = dict(entity.properties)
                    props["id"] = entity.id
                    props["updated_at"] = datetime.now().isoformat()
                    nodes_data.append(props)

                query = f"""
                UNWIND $nodes AS node
                MERGE (n:{label} {{id: node.id}})
                SET n += node
                RETURN count(n) as count
                """

                summary = await self.client.execute_write(query, {"nodes": nodes_data})
                result.nodes_created += summary.get("nodes_created", 0)
                result.nodes_updated += len(label_entities) - summary.get("nodes_created", 0)

        except Exception as e:
            logger.error(f"Failed to create nodes batch: {e}")
            result.errors.append(f"Batch nodes: {str(e)}")

        return result

    async def _create_relationships_batch(
        self,
        relations: list[ExtractedRelation],
    ) -> GraphBuildResult:
        """Create relationships in a batch using UNWIND."""
        result = GraphBuildResult()

        if not relations:
            return result

        try:
            # Group relations by type
            by_type: dict[str, list[ExtractedRelation]] = {}
            for rel in relations:
                if rel.relation_type not in by_type:
                    by_type[rel.relation_type] = []
                by_type[rel.relation_type].append(rel)

            # Process each type group
            for rel_type, type_relations in by_type.items():
                rels_data = []
                for rel in type_relations:
                    rel_data = {
                        "source_id": rel.source_id,
                        "target_id": rel.target_id,
                        "properties": rel.properties,
                    }
                    rel_data["properties"]["updated_at"] = datetime.now().isoformat()
                    rels_data.append(rel_data)

                query = f"""
                UNWIND $rels AS rel
                MATCH (source {{id: rel.source_id}})
                MATCH (target {{id: rel.target_id}})
                MERGE (source)-[r:{rel_type}]->(target)
                SET r += rel.properties
                RETURN count(r) as count
                """

                summary = await self.client.execute_write(query, {"rels": rels_data})
                result.relationships_created += summary.get("relationships_created", 0)
                result.relationships_updated += len(type_relations) - summary.get(
                    "relationships_created", 0
                )

        except Exception as e:
            logger.error(f"Failed to create relationships batch: {e}")
            result.errors.append(f"Batch relationships: {str(e)}")

        return result
