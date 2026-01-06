"""Tests for ST-GNN model"""

import pytest
import numpy as np

from ..config import STGNNConfig
from ..stgnn import MockSTGNN, GraphData


@pytest.fixture
def stgnn_config():
    """Create test ST-GNN configuration"""
    return STGNNConfig(
        hidden_dim=64,
        num_layers=2,
        temporal_window=6,
        num_heads=4,
        dropout=0.1
    )


@pytest.fixture
def stgnn_model(stgnn_config):
    """Create test ST-GNN model"""
    return MockSTGNN(stgnn_config)


@pytest.fixture
def sample_graph_data():
    """Create sample graph data"""
    num_nodes = 5
    num_edges = 8
    feature_dim = 10

    node_features = np.random.randn(num_nodes, feature_dim)
    edge_index = np.array([
        [0, 1, 1, 2, 2, 3, 3, 4],
        [1, 0, 2, 1, 3, 2, 4, 3]
    ])

    return GraphData(
        node_features=node_features,
        edge_index=edge_index
    )


@pytest.fixture
def temporal_graph_data(sample_graph_data):
    """Create graph data with temporal features"""
    num_nodes = sample_graph_data.node_features.shape[0]
    temporal_window = 6
    feature_dim = sample_graph_data.node_features.shape[1]

    temporal_features = np.random.randn(num_nodes, temporal_window, feature_dim)

    return GraphData(
        node_features=sample_graph_data.node_features,
        edge_index=sample_graph_data.edge_index,
        temporal_features=temporal_features
    )


class TestMockSTGNN:
    """Test cases for MockSTGNN"""

    def test_initialization(self, stgnn_model, stgnn_config):
        """Test model initialization"""
        assert stgnn_model.hidden_dim == stgnn_config.hidden_dim
        assert stgnn_model.num_layers == stgnn_config.num_layers
        assert stgnn_model.temporal_window == stgnn_config.temporal_window
        assert stgnn_model.num_heads == stgnn_config.num_heads

        # Check mock parameters are initialized
        assert len(stgnn_model.spatial_weights) == stgnn_config.num_layers
        assert "query" in stgnn_model.temporal_weights
        assert "key" in stgnn_model.temporal_weights
        assert "value" in stgnn_model.temporal_weights

    def test_forward_pass_basic(self, stgnn_model, sample_graph_data):
        """Test basic forward pass without temporal features"""
        result = stgnn_model.forward(sample_graph_data)

        # Check output structure
        assert "node_embeddings" in result
        assert isinstance(result["node_embeddings"], np.ndarray)

        # Check output shape
        num_nodes = sample_graph_data.node_features.shape[0]
        assert result["node_embeddings"].shape == (num_nodes, stgnn_model.hidden_dim)

    def test_forward_pass_with_temporal(self, stgnn_model, temporal_graph_data):
        """Test forward pass with temporal features"""
        result = stgnn_model.forward(temporal_graph_data, return_attention=True)

        # Check output structure
        assert "node_embeddings" in result
        assert "spatial_attention" in result
        assert "temporal_attention" in result

        # Check shapes
        num_nodes = temporal_graph_data.node_features.shape[0]
        assert result["node_embeddings"].shape == (num_nodes, stgnn_model.hidden_dim)

        # Check attention shapes
        assert isinstance(result["spatial_attention"], list)
        assert len(result["spatial_attention"]) == stgnn_model.num_layers

        temporal_attention = result["temporal_attention"]
        assert temporal_attention.shape[0] == num_nodes
        assert temporal_attention.shape[1] == temporal_graph_data.temporal_features.shape[1]

    def test_risk_prediction(self, stgnn_model, sample_graph_data):
        """Test risk score prediction"""
        # Forward pass
        result = stgnn_model.forward(sample_graph_data)
        embeddings = result["node_embeddings"]

        # Predict risk
        risk_scores = stgnn_model.predict_risk(embeddings)

        # Check output
        assert isinstance(risk_scores, np.ndarray)
        assert risk_scores.shape == (embeddings.shape[0],)

        # Check risk scores are in valid range [0, 1]
        assert np.all(risk_scores >= 0.0)
        assert np.all(risk_scores <= 1.0)

    def test_future_prediction(self, stgnn_model, temporal_graph_data):
        """Test future risk prediction"""
        steps_ahead = 3

        future_risks = stgnn_model.predict_future(
            temporal_graph_data,
            steps_ahead
        )

        # Check output shape
        num_nodes = temporal_graph_data.node_features.shape[0]
        assert future_risks.shape == (steps_ahead, num_nodes)

        # Check risk scores are in valid range
        assert np.all(future_risks >= 0.0)
        assert np.all(future_risks <= 1.0)

    def test_empty_graph(self, stgnn_model):
        """Test handling of empty graph"""
        # Create graph with no edges
        graph_data = GraphData(
            node_features=np.random.randn(3, 10),
            edge_index=np.zeros((2, 0), dtype=np.int64)
        )

        result = stgnn_model.forward(graph_data)

        # Should still produce valid embeddings
        assert "node_embeddings" in result
        assert result["node_embeddings"].shape == (3, stgnn_model.hidden_dim)

    def test_single_node_graph(self, stgnn_model):
        """Test handling of single node graph"""
        graph_data = GraphData(
            node_features=np.random.randn(1, 10),
            edge_index=np.zeros((2, 0), dtype=np.int64)
        )

        result = stgnn_model.forward(graph_data)

        # Should produce valid single node embedding
        assert result["node_embeddings"].shape == (1, stgnn_model.hidden_dim)

    def test_deterministic_behavior(self, stgnn_model, sample_graph_data):
        """Test that model produces consistent results with same input"""
        # Set random seed
        np.random.seed(123)
        result1 = stgnn_model.forward(sample_graph_data)

        np.random.seed(123)
        result2 = stgnn_model.forward(sample_graph_data)

        # Results should be identical with same seed
        np.testing.assert_array_almost_equal(
            result1["node_embeddings"],
            result2["node_embeddings"],
            decimal=5
        )

    def test_temporal_attention_mechanism(self, stgnn_model, temporal_graph_data):
        """Test temporal attention mechanism"""
        result = stgnn_model.forward(temporal_graph_data, return_attention=True)
        temporal_attention = result["temporal_attention"]

        num_nodes = temporal_graph_data.node_features.shape[0]
        temporal_window = temporal_graph_data.temporal_features.shape[1]

        # Check attention weights sum to 1 (softmax normalized)
        for i in range(num_nodes):
            attention_sum = np.sum(temporal_attention[i])
            assert abs(attention_sum - 1.0) < 1e-5, f"Attention weights don't sum to 1: {attention_sum}"

        # Check all attention weights are non-negative
        assert np.all(temporal_attention >= 0.0)

    def test_spatial_attention_mechanism(self, stgnn_model, sample_graph_data):
        """Test spatial attention mechanism"""
        result = stgnn_model.forward(sample_graph_data, return_attention=True)
        spatial_attention = result["spatial_attention"]

        num_nodes = sample_graph_data.node_features.shape[0]

        # Check attention for each layer
        for layer_idx, layer_attention in enumerate(spatial_attention):
            # Shape should be (num_nodes, num_nodes)
            assert layer_attention.shape == (num_nodes, num_nodes)

            # Attention values should be non-negative
            assert np.all(layer_attention >= 0.0)

    def test_different_feature_dimensions(self, stgnn_config):
        """Test model with different input feature dimensions"""
        model = MockSTGNN(stgnn_config)

        # Test with different feature dimensions
        for feature_dim in [5, 10, 20, 50]:
            graph_data = GraphData(
                node_features=np.random.randn(4, feature_dim),
                edge_index=np.array([[0, 1], [1, 0]])
            )

            result = model.forward(graph_data)

            # Should always project to hidden_dim
            assert result["node_embeddings"].shape == (4, stgnn_config.hidden_dim)


class TestGraphData:
    """Test cases for GraphData dataclass"""

    def test_basic_graph_data(self):
        """Test basic graph data creation"""
        node_features = np.random.randn(5, 10)
        edge_index = np.array([[0, 1], [1, 0]])

        graph_data = GraphData(
            node_features=node_features,
            edge_index=edge_index
        )

        assert graph_data.node_features.shape == (5, 10)
        assert graph_data.edge_index.shape == (2, 2)
        assert graph_data.edge_features is None
        assert graph_data.temporal_features is None

    def test_graph_data_with_edge_features(self):
        """Test graph data with edge features"""
        node_features = np.random.randn(5, 10)
        edge_index = np.array([[0, 1, 2], [1, 2, 3]])
        edge_features = np.random.randn(3, 5)

        graph_data = GraphData(
            node_features=node_features,
            edge_index=edge_index,
            edge_features=edge_features
        )

        assert graph_data.edge_features.shape == (3, 5)

    def test_graph_data_with_temporal_features(self):
        """Test graph data with temporal features"""
        num_nodes = 5
        temporal_window = 6
        feature_dim = 10

        node_features = np.random.randn(num_nodes, feature_dim)
        edge_index = np.array([[0, 1], [1, 0]])
        temporal_features = np.random.randn(num_nodes, temporal_window, feature_dim)

        graph_data = GraphData(
            node_features=node_features,
            edge_index=edge_index,
            temporal_features=temporal_features
        )

        assert graph_data.temporal_features.shape == (num_nodes, temporal_window, feature_dim)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
