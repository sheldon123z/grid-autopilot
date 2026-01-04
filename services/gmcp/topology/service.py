"""
Topology service layer for graph operations.

Provides high-level operations for topology graph management,
embedding computation, and change detection.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import torch
from torch_geometric.data import Data

from config import ServiceConfig, get_config
from models.gnn import GridTopologyGNN
from models.link_predictor import LinkPredictor
from models.change_detector import TopologyChangeDetector

logger = logging.getLogger(__name__)


@dataclass
class TopologyNode:
    """Represents a node in the topology graph."""
    id: str
    node_type: str
    name: str = ""
    features: list[float] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "node_type": self.node_type,
            "name": self.name,
            "features": self.features,
            "properties": self.properties,
        }


@dataclass
class TopologyEdge:
    """Represents an edge in the topology graph."""
    source_id: str
    target_id: str
    edge_type: str = "connected"
    properties: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "edge_type": self.edge_type,
            "properties": self.properties,
        }


@dataclass
class EmbeddingResult:
    """Result of embedding computation."""
    node_embeddings: dict[str, list[float]]
    graph_embedding: list[float]
    attention_weights: dict[str, float] | None = None
    computation_time_ms: float = 0.0


@dataclass
class LinkPredictionResult:
    """Result of link prediction."""
    source_id: str
    target_id: str
    probability: float
    predicted_type: str = "unknown"


@dataclass
class ChangeDetectionResult:
    """Result of change detection."""
    change_type: str
    affected_nodes: list[str]
    affected_edges: list[tuple[str, str]]
    confidence: float
    timestamp: datetime = field(default_factory=datetime.now)


class TopologyService:
    """
    Service for topology graph operations.

    Provides:
    - Graph construction from nodes and edges
    - Embedding computation using GNN
    - Link prediction
    - Change detection
    """

    def __init__(self, config: ServiceConfig | None = None):
        self.config = config or get_config()
        self._gnn_model: GridTopologyGNN | None = None
        self._link_predictor: LinkPredictor | None = None
        self._change_detector: TopologyChangeDetector | None = None
        self._device = torch.device(self.config.model.device)
        self._node_type_map = self.config.node_type_map
        self._models_loaded = False

    async def initialize(self) -> None:
        """Initialize models and resources."""
        if self._models_loaded:
            return

        try:
            # Initialize GNN model
            gnn_config = self.config.get_gnn_config_dict()
            self._gnn_model = GridTopologyGNN(gnn_config)
            self._gnn_model.to(self._device)
            self._gnn_model.eval()

            # Initialize link predictor
            self._link_predictor = LinkPredictor(
                embedding_dim=self.config.gnn.embedding_dim
            )
            self._link_predictor.to(self._device)
            self._link_predictor.eval()

            # Initialize change detector
            self._change_detector = TopologyChangeDetector(
                embedding_dim=self.config.gnn.embedding_dim,
                num_change_types=self.config.num_change_types,
            )
            self._change_detector.to(self._device)
            self._change_detector.eval()

            self._models_loaded = True
            logger.info("Topology models initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            raise

    def _build_pyg_data(
        self, nodes: list[TopologyNode], edges: list[TopologyEdge]
    ) -> Data:
        """Convert nodes and edges to PyTorch Geometric Data object."""
        # Create node ID to index mapping
        node_id_to_idx = {node.id: i for i, node in enumerate(nodes)}

        # Build node features
        feature_dim = self.config.gnn.node_feature_dim
        node_features = torch.zeros(len(nodes), feature_dim)

        for i, node in enumerate(nodes):
            if node.features:
                # Use provided features
                feat_len = min(len(node.features), feature_dim)
                node_features[i, :feat_len] = torch.tensor(node.features[:feat_len])

        # Build node types
        node_types = torch.zeros(len(nodes), dtype=torch.long)
        for i, node in enumerate(nodes):
            node_types[i] = self._node_type_map.get(node.node_type.lower(), 0)

        # Build edge index
        edge_index = torch.zeros(2, len(edges), dtype=torch.long)
        for i, edge in enumerate(edges):
            src_idx = node_id_to_idx.get(edge.source_id, 0)
            tgt_idx = node_id_to_idx.get(edge.target_id, 0)
            edge_index[0, i] = src_idx
            edge_index[1, i] = tgt_idx

        return Data(
            x=node_features.to(self._device),
            edge_index=edge_index.to(self._device),
            node_types=node_types.to(self._device),
        )

    async def compute_embeddings(
        self,
        nodes: list[TopologyNode],
        edges: list[TopologyEdge],
        return_attention: bool = False,
    ) -> EmbeddingResult:
        """
        Compute node and graph embeddings for the topology.

        Args:
            nodes: List of topology nodes
            edges: List of topology edges
            return_attention: Whether to return attention weights

        Returns:
            EmbeddingResult with node and graph embeddings
        """
        await self.initialize()

        start_time = datetime.now()

        # Build PyG data
        data = self._build_pyg_data(nodes, edges)

        # Add batch for single graph
        data.batch = torch.zeros(len(nodes), dtype=torch.long, device=self._device)

        # Forward pass
        with torch.no_grad():
            result = self._gnn_model(
                x=data.x,
                edge_index=data.edge_index,
                node_types=data.node_types,
                batch=data.batch,
            )

        # Convert to lists
        node_embeddings = {}
        embeddings = result["node_embeddings"].cpu().numpy()
        for i, node in enumerate(nodes):
            node_embeddings[node.id] = embeddings[i].tolist()

        graph_embedding = result["graph_embedding"].cpu().numpy()[0].tolist()

        # Get attention weights if requested
        attention_weights = None
        if return_attention and "attention_weights" in result:
            attn = result["attention_weights"].cpu().numpy()
            attention_weights = {"mean_attention": float(attn.mean())}

        computation_time = (datetime.now() - start_time).total_seconds() * 1000

        return EmbeddingResult(
            node_embeddings=node_embeddings,
            graph_embedding=graph_embedding,
            attention_weights=attention_weights,
            computation_time_ms=computation_time,
        )

    async def predict_links(
        self,
        nodes: list[TopologyNode],
        edges: list[TopologyEdge],
        threshold: float = 0.5,
        top_k: int = 10,
    ) -> list[LinkPredictionResult]:
        """
        Predict potential links in the topology.

        Args:
            nodes: List of topology nodes
            edges: List of topology edges
            threshold: Probability threshold for predictions
            top_k: Maximum number of predictions to return

        Returns:
            List of link predictions sorted by probability
        """
        await self.initialize()

        # Get embeddings first
        embedding_result = await self.compute_embeddings(nodes, edges)

        # Get existing edges as set
        existing_edges = set()
        for edge in edges:
            existing_edges.add((edge.source_id, edge.target_id))
            existing_edges.add((edge.target_id, edge.source_id))

        # Predict links for non-existing edges
        predictions = []

        with torch.no_grad():
            for i, node1 in enumerate(nodes):
                for node2 in nodes[i + 1:]:
                    if (node1.id, node2.id) not in existing_edges:
                        # Get embeddings
                        emb1 = torch.tensor(
                            embedding_result.node_embeddings[node1.id],
                            device=self._device,
                        )
                        emb2 = torch.tensor(
                            embedding_result.node_embeddings[node2.id],
                            device=self._device,
                        )

                        # Predict
                        prob = self._link_predictor(emb1.unsqueeze(0), emb2.unsqueeze(0))
                        prob_value = prob.item()

                        if prob_value >= threshold:
                            predictions.append(
                                LinkPredictionResult(
                                    source_id=node1.id,
                                    target_id=node2.id,
                                    probability=prob_value,
                                    predicted_type="connected",
                                )
                            )

        # Sort by probability and return top_k
        predictions.sort(key=lambda x: x.probability, reverse=True)
        return predictions[:top_k]

    async def detect_changes(
        self,
        current_nodes: list[TopologyNode],
        current_edges: list[TopologyEdge],
        previous_graph_embedding: list[float] | None = None,
    ) -> list[ChangeDetectionResult]:
        """
        Detect topology changes compared to previous state.

        Args:
            current_nodes: Current topology nodes
            current_edges: Current topology edges
            previous_graph_embedding: Optional previous graph embedding for comparison

        Returns:
            List of detected changes
        """
        await self.initialize()

        changes = []

        # Get current embedding
        current_result = await self.compute_embeddings(current_nodes, current_edges)

        if previous_graph_embedding is None:
            return changes

        # Compare embeddings
        current_emb = torch.tensor(
            current_result.graph_embedding, device=self._device
        )
        prev_emb = torch.tensor(previous_graph_embedding, device=self._device)

        with torch.no_grad():
            change_probs = self._change_detector(
                current_emb.unsqueeze(0), prev_emb.unsqueeze(0)
            )

        # Process change probabilities
        change_types = ["addition", "removal", "modification", "split", "merge"]
        probs = change_probs.cpu().numpy()[0]

        for i, prob in enumerate(probs):
            if prob > 0.5:
                changes.append(
                    ChangeDetectionResult(
                        change_type=change_types[i] if i < len(change_types) else "unknown",
                        affected_nodes=[],
                        affected_edges=[],
                        confidence=float(prob),
                    )
                )

        return changes

    @property
    def is_initialized(self) -> bool:
        """Check if service is initialized."""
        return self._models_loaded

    def get_stats(self) -> dict[str, Any]:
        """Get service statistics."""
        if not self._gnn_model:
            return {"initialized": False}

        return {
            "initialized": True,
            "model_parameters": self._gnn_model.count_parameters(),
            "embedding_dim": self._gnn_model.embedding_dim,
            "device": str(self._device),
        }
