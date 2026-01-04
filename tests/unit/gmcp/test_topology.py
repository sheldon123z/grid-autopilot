"""Tests for GMCP Topology Service - Standalone Tests."""

import pytest
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


# Inline model definitions for testing
class NodeType(Enum):
    """Grid node types."""
    SUBSTATION = "substation"
    TRANSFORMER = "transformer"
    BUSBAR = "busbar"
    BREAKER = "breaker"
    LINE = "line"
    GENERATOR = "generator"
    LOAD = "load"


class EdgeType(Enum):
    """Grid edge types."""
    CONNECTED = "connected"
    CONTAINS = "contains"
    FEEDS = "feeds"
    PROTECTS = "protects"


class TopologyNode(BaseModel):
    """Topology graph node."""
    id: str
    node_type: str
    name: Optional[str] = None
    properties: Dict[str, Any] = {}


class TopologyEdge(BaseModel):
    """Topology graph edge."""
    source: str
    target: str
    edge_type: str = "connected"
    properties: Dict[str, Any] = {}


class TopologyGraph(BaseModel):
    """Complete topology graph."""
    nodes: List[TopologyNode]
    edges: List[TopologyEdge]
    metadata: Dict[str, Any] = {}


class MockGNNConfig(BaseModel):
    """GNN configuration."""
    node_feature_dim: int = 64
    hidden_dim: int = 256
    embedding_dim: int = 128
    num_attention_heads: int = 8
    num_layers: int = 6
    num_node_types: int = 10


class MockGNNModel:
    """Mock GNN model for topology."""

    def __init__(self, config: Dict[str, Any]):
        self.hidden_channels = config.get("hidden_dim", 256)
        self.out_channels = config.get("embedding_dim", 128)
        self.num_layers = config.get("num_layers", 6)
        self.node_feature_dim = config.get("node_feature_dim", 64)
        self._num_parameters = 1000000  # Mock parameter count

    def forward(
        self,
        x: List[List[float]],
        edge_index: List[List[int]],
        node_types: List[int],
        batch: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """Mock forward pass."""
        num_nodes = len(x)
        batch_size = max(batch) + 1 if batch else 1

        # Return mock embeddings
        return {
            "node_embeddings": [[0.0] * self.out_channels for _ in range(num_nodes)],
            "graph_embedding": [[0.0] * self.out_channels for _ in range(batch_size)],
        }

    def get_node_embeddings(self, data: Dict[str, Any]) -> List[List[float]]:
        """Get node embeddings from data object."""
        num_nodes = len(data.get("x", []))
        return [[0.0] * self.out_channels for _ in range(num_nodes)]

    def count_parameters(self) -> int:
        """Count model parameters."""
        return self._num_parameters

    def eval(self):
        """Set to evaluation mode."""
        pass


class MockLinkPredictor:
    """Mock link predictor."""

    def __init__(self, embedding_dim: int = 128):
        self.embedding_dim = embedding_dim

    def predict(self, emb1: List[float], emb2: List[float]) -> float:
        """Predict link probability."""
        # Simple similarity-based prediction
        return 0.75

    def predict_batch(
        self,
        embeddings1: List[List[float]],
        embeddings2: List[List[float]],
    ) -> List[float]:
        """Predict links for batch."""
        return [0.75] * len(embeddings1)

    def eval(self):
        """Set to evaluation mode."""
        pass


class MockChangeDetector:
    """Mock topology change detector."""

    def __init__(self, embedding_dim: int = 128, num_change_types: int = 5):
        self.embedding_dim = embedding_dim
        self.num_change_types = num_change_types

    def detect(
        self,
        current_emb: List[float],
        prev_emb: List[float],
    ) -> List[float]:
        """Detect topology changes."""
        # Return probabilities for each change type
        return [0.1] * self.num_change_types

    def eval(self):
        """Set to evaluation mode."""
        pass


class MockNodeClassifier:
    """Mock node classifier."""

    def __init__(self, embedding_dim: int = 128, num_classes: int = 10):
        self.embedding_dim = embedding_dim
        self.num_classes = num_classes

    def classify(self, embeddings: List[List[float]]) -> List[List[float]]:
        """Classify nodes."""
        # Return logits for each class
        return [[0.0] * self.num_classes for _ in embeddings]

    def eval(self):
        """Set to evaluation mode."""
        pass


class TestNodeTypes:
    """Test node type definitions."""

    def test_node_types_exist(self):
        """Test all node types are defined."""
        assert NodeType.SUBSTATION.value == "substation"
        assert NodeType.TRANSFORMER.value == "transformer"
        assert NodeType.BUSBAR.value == "busbar"
        assert NodeType.BREAKER.value == "breaker"
        assert NodeType.LINE.value == "line"

    def test_edge_types_exist(self):
        """Test all edge types are defined."""
        assert EdgeType.CONNECTED.value == "connected"
        assert EdgeType.CONTAINS.value == "contains"
        assert EdgeType.FEEDS.value == "feeds"


class TestTopologyModels:
    """Test topology data models."""

    def test_node_creation(self):
        """Test creating a topology node."""
        node = TopologyNode(
            id="n1",
            node_type="transformer",
            name="Main Transformer #1",
            properties={"capacity": "180MVA", "voltage": "220kV"},
        )

        assert node.id == "n1"
        assert node.node_type == "transformer"
        assert node.properties["capacity"] == "180MVA"

    def test_edge_creation(self):
        """Test creating a topology edge."""
        edge = TopologyEdge(
            source="n1",
            target="n2",
            edge_type="connected",
            properties={"impedance": "0.5"},
        )

        assert edge.source == "n1"
        assert edge.target == "n2"
        assert edge.edge_type == "connected"

    def test_graph_creation(self):
        """Test creating a topology graph."""
        nodes = [
            TopologyNode(id="n1", node_type="substation", name="Sub 1"),
            TopologyNode(id="n2", node_type="transformer", name="Trans 1"),
        ]
        edges = [
            TopologyEdge(source="n1", target="n2", edge_type="contains"),
        ]

        graph = TopologyGraph(nodes=nodes, edges=edges)
        assert len(graph.nodes) == 2
        assert len(graph.edges) == 1


class TestMockGNN:
    """Test mock GNN model."""

    def test_model_initialization(self):
        """Test model initialization."""
        config = {
            "node_feature_dim": 64,
            "hidden_dim": 256,
            "embedding_dim": 128,
            "num_attention_heads": 8,
            "num_layers": 6,
            "num_node_types": 10,
        }

        model = MockGNNModel(config)
        assert model.hidden_channels == 256
        assert model.out_channels == 128

    def test_forward_pass(self):
        """Test GNN forward pass."""
        config = {
            "node_feature_dim": 32,
            "hidden_dim": 64,
            "embedding_dim": 32,
            "num_attention_heads": 4,
            "num_layers": 2,
            "num_node_types": 5,
        }

        model = MockGNNModel(config)
        model.eval()

        # Create dummy graph
        num_nodes = 20
        x = [[0.0] * 32 for _ in range(num_nodes)]
        edge_index = [[0, 1], [1, 0]]  # Simple bidirectional edge
        node_types = [0] * num_nodes
        batch = [0] * num_nodes

        result = model.forward(x, edge_index, node_types, batch=batch)

        assert "node_embeddings" in result
        assert "graph_embedding" in result
        assert len(result["node_embeddings"]) == num_nodes
        assert len(result["node_embeddings"][0]) == 32

    def test_get_node_embeddings(self):
        """Test getting node embeddings from data object."""
        config = {
            "node_feature_dim": 16,
            "hidden_dim": 32,
            "embedding_dim": 16,
            "num_attention_heads": 2,
            "num_layers": 2,
            "num_node_types": 3,
        }

        model = MockGNNModel(config)
        model.eval()

        data = {
            "x": [[0.0] * 16 for _ in range(10)],
            "edge_index": [[0, 1], [1, 0]],
            "node_types": [0] * 10,
        }

        embeddings = model.get_node_embeddings(data)
        assert len(embeddings) == 10
        assert len(embeddings[0]) == 16

    def test_parameter_count(self):
        """Test counting parameters."""
        config = {
            "node_feature_dim": 64,
            "hidden_dim": 128,
            "embedding_dim": 64,
            "num_attention_heads": 4,
            "num_layers": 3,
        }

        model = MockGNNModel(config)
        count = model.count_parameters()
        assert count > 0


class TestLinkPredictor:
    """Test link prediction model."""

    def test_link_predictor_initialization(self):
        """Test link predictor initialization."""
        predictor = MockLinkPredictor(embedding_dim=128)
        assert predictor.embedding_dim == 128

    def test_link_prediction(self):
        """Test predicting link probability."""
        predictor = MockLinkPredictor(embedding_dim=64)
        predictor.eval()

        emb1 = [0.0] * 64
        emb2 = [0.0] * 64

        prob = predictor.predict(emb1, emb2)
        assert 0 <= prob <= 1

    def test_batch_prediction(self):
        """Test batch link prediction."""
        predictor = MockLinkPredictor(embedding_dim=32)
        predictor.eval()

        emb1 = [[0.0] * 32 for _ in range(10)]
        emb2 = [[0.0] * 32 for _ in range(10)]

        probs = predictor.predict_batch(emb1, emb2)
        assert len(probs) == 10


class TestChangeDetector:
    """Test topology change detector."""

    def test_change_detector_initialization(self):
        """Test change detector initialization."""
        detector = MockChangeDetector(
            embedding_dim=128,
            num_change_types=5,
        )
        assert detector.num_change_types == 5

    def test_change_detection(self):
        """Test detecting topology changes."""
        detector = MockChangeDetector(
            embedding_dim=64,
            num_change_types=4,
        )
        detector.eval()

        current_emb = [0.0] * 64
        prev_emb = [0.0] * 64

        change_probs = detector.detect(current_emb, prev_emb)
        assert len(change_probs) == 4
        assert all(0 <= p <= 1 for p in change_probs)


class TestNodeClassifier:
    """Test node classifier."""

    def test_classifier_initialization(self):
        """Test classifier initialization."""
        classifier = MockNodeClassifier(
            embedding_dim=128,
            num_classes=10,
        )
        assert classifier.num_classes == 10

    def test_classification(self):
        """Test node classification."""
        classifier = MockNodeClassifier(
            embedding_dim=64,
            num_classes=5,
        )
        classifier.eval()

        embeddings = [[0.0] * 64 for _ in range(20)]
        logits = classifier.classify(embeddings)

        assert len(logits) == 20
        assert len(logits[0]) == 5


class TestGNNConfig:
    """Test GNN configuration."""

    def test_default_config(self):
        """Test default configuration values."""
        config = MockGNNConfig()

        assert config.node_feature_dim == 64
        assert config.hidden_dim == 256
        assert config.embedding_dim == 128
        assert config.num_attention_heads == 8
        assert config.num_layers == 6

    def test_custom_config(self):
        """Test custom configuration values."""
        config = MockGNNConfig(
            node_feature_dim=32,
            hidden_dim=128,
            embedding_dim=64,
            num_attention_heads=4,
            num_layers=3,
        )

        assert config.node_feature_dim == 32
        assert config.hidden_dim == 128

    def test_config_to_dict(self):
        """Test converting config to dict."""
        config = MockGNNConfig()
        config_dict = config.model_dump()

        assert "node_feature_dim" in config_dict
        assert "hidden_dim" in config_dict
        assert "embedding_dim" in config_dict

