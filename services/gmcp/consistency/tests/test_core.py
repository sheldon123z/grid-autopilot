"""Tests for consistency core business logic."""

import sys
from pathlib import Path

import pytest

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestLabelSimilarity:
    """Test label similarity computation."""

    def test_identical_labels(self):
        """Test similarity of identical labels."""
        from main import compute_label_similarity

        similarity = compute_label_similarity("变压器", "变压器")
        assert similarity == 1.0

    def test_different_labels(self):
        """Test similarity of different labels."""
        from main import compute_label_similarity

        similarity = compute_label_similarity("变压器", "断路器")
        assert 0.0 <= similarity < 1.0

    def test_none_labels(self):
        """Test similarity with None labels."""
        from main import compute_label_similarity

        assert compute_label_similarity(None, None) == 1.0
        assert compute_label_similarity(None, "text") == 0.0
        assert compute_label_similarity("text", None) == 0.0


class TestGraphValidation:
    """Test graph validation logic."""

    def test_validate_matching_graphs(self):
        """Test validation of matching graphs."""
        from main import GraphEdge, GraphNode, validate_graphs

        nodes = [
            GraphNode(id="n1", type="substation", label="变电站1"),
            GraphNode(id="n2", type="transformer", label="主变1"),
        ]

        edges = [GraphEdge(source="n1", target="n2")]

        discrepancies, matched_nodes, matched_edges = validate_graphs(
            nodes, edges, nodes, edges, False
        )

        assert len(discrepancies) == 0
        assert matched_nodes == 2
        assert matched_edges == 1

    def test_validate_missing_node(self):
        """Test validation with missing node."""
        from main import GraphEdge, GraphNode, validate_graphs

        graph_nodes = [
            GraphNode(id="n1", type="substation", label="变电站1"),
            GraphNode(id="n2", type="transformer", label="主变1"),
        ]

        diagram_nodes = [GraphNode(id="n1", type="substation", label="变电站1")]

        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [], False)

        assert len(discrepancies) > 0
        assert any(d.discrepancy_type.value == "missing_node" for d in discrepancies)

    def test_validate_type_mismatch(self):
        """Test validation with type mismatch."""
        from main import GraphNode, validate_graphs

        graph_nodes = [GraphNode(id="n1", type="substation", label="变电站1")]
        diagram_nodes = [GraphNode(id="n1", type="transformer", label="变电站1")]

        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [], False)

        assert len(discrepancies) > 0
        assert any(d.discrepancy_type.value == "type_mismatch" for d in discrepancies)

    def test_validate_missing_edge(self):
        """Test validation with missing edge."""
        from main import GraphEdge, GraphNode, validate_graphs

        nodes = [
            GraphNode(id="n1", type="substation"),
            GraphNode(id="n2", type="transformer"),
        ]

        graph_edges = [GraphEdge(source="n1", target="n2")]
        diagram_edges = []

        discrepancies, _, _ = validate_graphs(nodes, graph_edges, nodes, diagram_edges, False)

        assert len(discrepancies) > 0
        assert any(d.discrepancy_type.value == "missing_edge" for d in discrepancies)


class TestStrictMode:
    """Test strict mode validation."""

    def test_strict_mode_label_check(self):
        """Test strict mode label similarity checking."""
        from main import GraphNode, validate_graphs

        graph_nodes = [GraphNode(id="n1", type="substation", label="变电站A")]
        diagram_nodes = [GraphNode(id="n1", type="substation", label="变电站B")]

        # Strict mode should catch label differences
        discrepancies, _, _ = validate_graphs(graph_nodes, [], diagram_nodes, [], strict_mode=True)

        # Should have label mismatch in strict mode
        assert any(d.discrepancy_type.value == "label_mismatch" for d in discrepancies)
