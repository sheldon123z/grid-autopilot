"""Tests for GMCP Consistency Service - Standalone Tests."""

from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from difflib import SequenceMatcher


# Inline model definitions for testing
class DiscrepancyType(Enum):
    """Types of discrepancies."""

    MISSING_NODE = "missing_node"
    EXTRA_NODE = "extra_node"
    MISSING_EDGE = "missing_edge"
    EXTRA_EDGE = "extra_edge"
    LABEL_MISMATCH = "label_mismatch"
    TYPE_MISMATCH = "type_mismatch"


class DiscrepancySeverity(Enum):
    """Severity levels."""

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class GraphNode(BaseModel):
    """Graph node model."""

    id: str
    type: str
    label: Optional[str] = None
    properties: Dict[str, Any] = {}


class GraphEdge(BaseModel):
    """Graph edge model."""

    source: str
    target: str
    type: str = "connected"


class Discrepancy(BaseModel):
    """Discrepancy model."""

    discrepancy_id: str
    discrepancy_type: DiscrepancyType
    severity: DiscrepancySeverity
    source: str
    description: str
    affected_entities: List[str]
    suggested_fix: Optional[str] = None


class ValidationResult(BaseModel):
    """Validation result model."""

    is_consistent: bool
    consistency_score: float
    discrepancies: List[Discrepancy]
    matched_nodes: int
    matched_edges: int
    processing_time_ms: float


def compute_label_similarity(label1: Optional[str], label2: Optional[str]) -> float:
    """Compute similarity between two labels."""
    if label1 is None and label2 is None:
        return 1.0
    if label1 is None or label2 is None:
        return 0.0
    return SequenceMatcher(None, label1.lower(), label2.lower()).ratio()


def validate_graphs(
    graph_nodes: List[GraphNode],
    graph_edges: List[GraphEdge],
    diagram_nodes: List[GraphNode],
    diagram_edges: List[GraphEdge],
) -> tuple:
    """Validate graphs and find discrepancies."""
    discrepancies = []

    # Build ID sets
    graph_node_ids = {n.id for n in graph_nodes}
    diagram_node_ids = {n.id for n in diagram_nodes}

    # Build type maps
    graph_node_types = {n.id: n.type for n in graph_nodes}
    diagram_node_types = {n.id: n.type for n in diagram_nodes}

    # Check for missing nodes
    for node_id in graph_node_ids - diagram_node_ids:
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{len(discrepancies):03d}",
                discrepancy_type=DiscrepancyType.MISSING_NODE,
                severity=DiscrepancySeverity.MAJOR,
                source="diagram",
                description=f"Node {node_id} missing in diagram",
                affected_entities=[node_id],
            )
        )

    # Check for extra nodes
    for node_id in diagram_node_ids - graph_node_ids:
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{len(discrepancies):03d}",
                discrepancy_type=DiscrepancyType.EXTRA_NODE,
                severity=DiscrepancySeverity.MINOR,
                source="diagram",
                description=f"Extra node {node_id} in diagram",
                affected_entities=[node_id],
            )
        )

    # Check for type mismatches
    common_ids = graph_node_ids & diagram_node_ids
    for node_id in common_ids:
        if graph_node_types[node_id] != diagram_node_types[node_id]:
            discrepancies.append(
                Discrepancy(
                    discrepancy_id=f"disc_{len(discrepancies):03d}",
                    discrepancy_type=DiscrepancyType.TYPE_MISMATCH,
                    severity=DiscrepancySeverity.MAJOR,
                    source="both",
                    description=f"Type mismatch for {node_id}",
                    affected_entities=[node_id],
                )
            )

    # Check edges
    graph_edge_set = {(e.source, e.target) for e in graph_edges}
    diagram_edge_set = {(e.source, e.target) for e in diagram_edges}

    for edge in graph_edge_set - diagram_edge_set:
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{len(discrepancies):03d}",
                discrepancy_type=DiscrepancyType.MISSING_EDGE,
                severity=DiscrepancySeverity.MAJOR,
                source="diagram",
                description=f"Missing edge {edge[0]}->{edge[1]}",
                affected_entities=[edge[0], edge[1]],
            )
        )

    matched_nodes = len(common_ids)
    matched_edges = len(graph_edge_set & diagram_edge_set)

    return discrepancies, matched_nodes, matched_edges


class TestDiscrepancyTypes:
    """Test discrepancy type enumeration."""

    def test_discrepancy_types_exist(self):
        """Test all discrepancy types are defined."""
        assert DiscrepancyType.MISSING_NODE.value == "missing_node"
        assert DiscrepancyType.EXTRA_NODE.value == "extra_node"
        assert DiscrepancyType.MISSING_EDGE.value == "missing_edge"
        assert DiscrepancyType.EXTRA_EDGE.value == "extra_edge"
        assert DiscrepancyType.LABEL_MISMATCH.value == "label_mismatch"
        assert DiscrepancyType.TYPE_MISMATCH.value == "type_mismatch"

    def test_severity_levels(self):
        """Test severity levels."""
        assert DiscrepancySeverity.CRITICAL.value == "critical"
        assert DiscrepancySeverity.MAJOR.value == "major"
        assert DiscrepancySeverity.MINOR.value == "minor"


class TestGraphModels:
    """Test graph data models."""

    def test_graph_node_creation(self):
        """Test creating a graph node."""
        node = GraphNode(
            id="n1",
            type="transformer",
            label="Main Transformer #1",
            properties={"capacity": "180MVA"},
        )

        assert node.id == "n1"
        assert node.type == "transformer"
        assert node.properties["capacity"] == "180MVA"

    def test_graph_edge_creation(self):
        """Test creating a graph edge."""
        edge = GraphEdge(
            source="n1",
            target="n2",
            type="connected",
        )

        assert edge.source == "n1"
        assert edge.target == "n2"


class TestDiscrepancy:
    """Test discrepancy model."""

    def test_discrepancy_creation(self):
        """Test creating a discrepancy."""
        discrepancy = Discrepancy(
            discrepancy_id="disc_001",
            discrepancy_type=DiscrepancyType.MISSING_NODE,
            severity=DiscrepancySeverity.MAJOR,
            source="diagram",
            description="Node n1 missing in diagram",
            affected_entities=["n1"],
            suggested_fix="Add node n1 to diagram",
        )

        assert discrepancy.discrepancy_id == "disc_001"
        assert discrepancy.severity == DiscrepancySeverity.MAJOR
        assert "n1" in discrepancy.affected_entities


class TestLabelSimilarity:
    """Test label similarity computation."""

    def test_identical_labels(self):
        """Test similarity of identical labels."""
        similarity = compute_label_similarity("Transformer", "Transformer")
        assert similarity == 1.0

    def test_different_labels(self):
        """Test similarity of different labels."""
        similarity = compute_label_similarity("Transformer", "Breaker")
        assert 0 <= similarity < 1

    def test_none_labels(self):
        """Test similarity with None labels."""
        assert compute_label_similarity(None, None) == 1.0
        assert compute_label_similarity("Label", None) == 0.0
        assert compute_label_similarity(None, "Label") == 0.0


class TestGraphValidation:
    """Test graph validation functionality."""

    def test_identical_graphs(self):
        """Test validation of identical graphs."""
        nodes = [
            GraphNode(id="n1", type="transformer"),
            GraphNode(id="n2", type="busbar"),
        ]
        edges = [
            GraphEdge(source="n1", target="n2"),
        ]

        discrepancies, matched_nodes, matched_edges = validate_graphs(nodes, edges, nodes, edges)

        assert len(discrepancies) == 0
        assert matched_nodes == 2
        assert matched_edges == 1

    def test_missing_node_detection(self):
        """Test detection of missing nodes."""
        graph_nodes = [
            GraphNode(id="n1", type="transformer"),
            GraphNode(id="n2", type="busbar"),
        ]
        diagram_nodes = [
            GraphNode(id="n1", type="transformer"),
        ]

        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [])

        missing = [d for d in discrepancies if d.discrepancy_type == DiscrepancyType.MISSING_NODE]
        assert len(missing) == 1
        assert "n2" in missing[0].affected_entities

    def test_extra_node_detection(self):
        """Test detection of extra nodes."""
        graph_nodes = [
            GraphNode(id="n1", type="transformer"),
        ]
        diagram_nodes = [
            GraphNode(id="n1", type="transformer"),
            GraphNode(id="n2", type="busbar"),
        ]

        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [])

        extra = [d for d in discrepancies if d.discrepancy_type == DiscrepancyType.EXTRA_NODE]
        assert len(extra) == 1

    def test_type_mismatch_detection(self):
        """Test detection of type mismatches."""
        graph_nodes = [
            GraphNode(id="n1", type="transformer"),
        ]
        diagram_nodes = [
            GraphNode(id="n1", type="breaker"),
        ]

        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [])

        mismatches = [
            d for d in discrepancies if d.discrepancy_type == DiscrepancyType.TYPE_MISMATCH
        ]
        assert len(mismatches) == 1

    def test_missing_edge_detection(self):
        """Test detection of missing edges."""
        nodes = [
            GraphNode(id="n1", type="transformer"),
            GraphNode(id="n2", type="busbar"),
        ]
        graph_edges = [
            GraphEdge(source="n1", target="n2"),
        ]
        diagram_edges = []

        discrepancies, _, _ = validate_graphs(nodes, graph_edges, nodes, diagram_edges)

        missing = [d for d in discrepancies if d.discrepancy_type == DiscrepancyType.MISSING_EDGE]
        assert len(missing) == 1


class TestValidationResult:
    """Test validation result model."""

    def test_result_creation(self):
        """Test creating a validation result."""
        result = ValidationResult(
            is_consistent=False,
            consistency_score=0.85,
            discrepancies=[
                Discrepancy(
                    discrepancy_id="d1",
                    discrepancy_type=DiscrepancyType.MISSING_NODE,
                    severity=DiscrepancySeverity.MINOR,
                    source="diagram",
                    description="Test",
                    affected_entities=["n1"],
                )
            ],
            matched_nodes=5,
            matched_edges=10,
            processing_time_ms=25.5,
        )

        assert not result.is_consistent
        assert result.consistency_score == 0.85
        assert len(result.discrepancies) == 1

    def test_consistent_result(self):
        """Test consistent validation result."""
        result = ValidationResult(
            is_consistent=True,
            consistency_score=1.0,
            discrepancies=[],
            matched_nodes=10,
            matched_edges=15,
            processing_time_ms=10.0,
        )

        assert result.is_consistent
        assert result.consistency_score == 1.0
        assert len(result.discrepancies) == 0
