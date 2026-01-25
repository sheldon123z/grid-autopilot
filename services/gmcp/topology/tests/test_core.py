"""Tests for topology core business logic."""

import sys
from pathlib import Path

import pytest

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGraphEmbedding:
    """Test graph embedding functions."""

    def test_generate_node_embedding(self):
        """Test node embedding generation."""
        from main import generate_mock_embedding

        embedding = generate_mock_embedding(128)

        assert isinstance(embedding, list)
        assert len(embedding) == 128
        assert all(isinstance(x, float) for x in embedding)

    def test_embedding_dimension_parameter(self):
        """Test different embedding dimensions."""
        from main import generate_mock_embedding

        for dim in [64, 128, 256]:
            embedding = generate_mock_embedding(dim)
            assert len(embedding) == dim


class TestLinkPrediction:
    """Test link prediction logic."""

    def test_predict_missing_links(self, sample_graph):
        """Test link prediction for missing connections."""
        # Would test actual GNN-based link prediction
        # For now, verify structure
        assert len(sample_graph["nodes"]) >= 2
        assert len(sample_graph["edges"]) >= 1


class TestChangeDetection:
    """Test topology change detection."""

    def test_detect_node_addition(self):
        """Test detection of added nodes."""
        # Placeholder for change detection logic
        assert True

    def test_detect_edge_removal(self):
        """Test detection of removed edges."""
        # Placeholder for change detection logic
        assert True
