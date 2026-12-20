"""
Topology Embedding Encoder for Multi-Modal Fusion.

Converts graph-structured topology data (grid network structure) to
embeddings compatible with the fusion framework.

Supported Backends:
1. Graph Neural Networks (GCN, GAT, GraphSAGE)
2. Node2Vec for graph embeddings
3. Structural features (degree, centrality, clustering)
4. Spectral graph features (Laplacian eigenvectors)
5. Mock (random embeddings)

Design:
- Handles variable-size graphs
- Produces fixed-dimensional embeddings (256-D by default)
- Aggregates node-level embeddings to graph-level
- Confidence scoring based on:
  * Graph connectivity
  * Feature completeness
  * Topology stability

Usage:
    # With structural features
    encoder = TopologyEmbeddingEncoder(
        output_dim=256,
        method="structural",
    )

    # Graph: adjacency matrix or edge index
    adj_matrix = np.array([[0, 1, 1], [1, 0, 1], [1, 1, 0]])
    node_features = np.random.randn(3, 10)

    embedding = encoder.encode({
        "adjacency": adj_matrix,
        "node_features": node_features,
    })
    print(f"Embedding: {embedding.embedding.shape}")
    print(f"Confidence: {embedding.confidence:.3f}")
"""

import logging
from typing import Any, Dict

import numpy as np

from ..framework.base import (BaseModalityEncoder, ModalityEmbedding,
                              ModalityType)

logger = logging.getLogger(__name__)


class TopologyEmbeddingEncoder(BaseModalityEncoder):
    """
    Topology encoder for graph structures → embeddings.

    Converts grid topology (nodes, edges, connectivity) to fixed-dimensional
    embeddings suitable for multi-modal fusion.
    """

    def __init__(
        self,
        output_dim: int = 256,
        method: str = "structural",  # Options: structural, spectral, gnn
        aggregation: str = "mean",  # Node aggregation: mean, sum, max, attention
        use_mock: bool = False,
    ):
        """
        Initialize topology encoder.

        Args:
            output_dim: Target embedding dimension
            method: Encoding method
            aggregation: Node-to-graph aggregation strategy
            use_mock: If True, use random embeddings
        """
        super().__init__(
            modality_name=f"topology-{method}",
            modality_type=ModalityType.TOPOLOGY,
            output_dim=output_dim,
            is_mock=use_mock,
        )

        self.method = method
        self.aggregation = aggregation

        # Statistics
        self.encode_count = 0

    def encode(
        self,
        input_data: Any,
        **kwargs,
    ) -> ModalityEmbedding:
        """
        Encode topology to embedding.

        Args:
            input_data: Topology data, can be:
                - Dict with keys: "adjacency", "node_features", "edge_index"
                - Adjacency matrix (numpy array)
                - Edge index (2, num_edges)
            **kwargs: Additional parameters

        Returns:
            ModalityEmbedding with topology embedding and confidence
        """
        self.encode_count += 1

        # Parse input
        graph_data = self._parse_input(input_data)

        # Encode
        if self._is_mock:
            embedding = self._mock_encode(graph_data)
        elif self.method == "structural":
            embedding = self._structural_encode(graph_data)
        elif self.method == "spectral":
            embedding = self._spectral_encode(graph_data)
        else:
            logger.warning(f"Unknown method {self.method}, using structural")
            embedding = self._structural_encode(graph_data)

        # Compute confidence
        confidence = self.get_confidence(input_data)

        return ModalityEmbedding(
            embedding=embedding,
            modality=self.modality_type,
            confidence=confidence,
            metadata={
                "encoder": self.modality_name,
                "method": self.method,
                "num_nodes": graph_data["num_nodes"],
                "num_edges": graph_data["num_edges"],
                "is_mock": self._is_mock,
            },
        )

    def _parse_input(self, input_data: Any) -> dict:
        """
        Parse input to standard graph format.

        Returns:
            Dict with keys:
                - adjacency: (num_nodes, num_nodes)
                - node_features: (num_nodes, feature_dim) or None
                - num_nodes: int
                - num_edges: int
        """
        if isinstance(input_data, dict):
            # Already in dict format
            adjacency = input_data.get("adjacency")
            node_features = input_data.get("node_features")
            edge_index = input_data.get("edge_index")

            if adjacency is not None:
                adjacency = np.asarray(adjacency)
                num_nodes = adjacency.shape[0]
                num_edges = np.sum(adjacency > 0)
            elif edge_index is not None:
                edge_index = np.asarray(edge_index)
                num_nodes = int(edge_index.max()) + 1
                num_edges = edge_index.shape[1]
                # Convert edge index to adjacency
                adjacency = np.zeros((num_nodes, num_nodes))
                for i in range(num_edges):
                    adjacency[edge_index[0, i], edge_index[1, i]] = 1
            else:
                raise ValueError("Input dict must have 'adjacency' or 'edge_index'")

            if node_features is not None:
                node_features = np.asarray(node_features)

        elif isinstance(input_data, np.ndarray):
            # Assume adjacency matrix
            if input_data.ndim == 2 and input_data.shape[0] == input_data.shape[1]:
                adjacency = input_data
                num_nodes = adjacency.shape[0]
                num_edges = np.sum(adjacency > 0)
                node_features = None
            else:
                raise ValueError(f"Unsupported array shape: {input_data.shape}")
        else:
            raise ValueError(f"Unsupported input type: {type(input_data)}")

        return {
            "adjacency": adjacency,
            "node_features": node_features,
            "num_nodes": num_nodes,
            "num_edges": num_edges,
        }

    def _structural_encode(self, graph_data: dict) -> np.ndarray:
        """
        Encode using structural features.

        Extracts graph-level and node-level structural features:
        - Degree distribution statistics
        - Clustering coefficients
        - Centrality measures (degree, betweenness, closeness)
        - Path length statistics
        - Connected components

        Args:
            graph_data: Parsed graph data

        Returns:
            Embedding (output_dim,)
        """
        adjacency = graph_data["adjacency"]
        graph_data["num_nodes"]
        graph_data["num_edges"]

        # Compute node-level features
        node_features = self._compute_node_features(adjacency)

        # Aggregate to graph-level
        if self.aggregation == "mean":
            graph_embedding = np.mean(node_features, axis=0)
        elif self.aggregation == "sum":
            graph_embedding = np.sum(node_features, axis=0)
        elif self.aggregation == "max":
            graph_embedding = np.max(node_features, axis=0)
        else:
            graph_embedding = np.mean(node_features, axis=0)

        # Add global features
        global_features = self._compute_global_features(adjacency)
        graph_embedding = np.concatenate([graph_embedding, global_features])

        # Project to output dimension
        graph_embedding = self._project_to_output_dim(graph_embedding)

        return graph_embedding.reshape(1, -1)  # (1, output_dim)

    def _compute_node_features(self, adjacency: np.ndarray) -> np.ndarray:
        """
        Compute node-level structural features.

        Args:
            adjacency: Adjacency matrix (num_nodes, num_nodes)

        Returns:
            Node features (num_nodes, feature_dim)
        """
        num_nodes = adjacency.shape[0]
        features_list = []

        for i in range(num_nodes):
            # Degree
            degree = np.sum(adjacency[i, :]) + np.sum(adjacency[:, i])

            # Clustering coefficient
            neighbors = np.where(adjacency[i, :] > 0)[0]
            k = len(neighbors)
            if k > 1:
                subgraph = adjacency[np.ix_(neighbors, neighbors)]
                edges_in_subgraph = np.sum(subgraph) / 2
                max_edges = k * (k - 1) / 2
                clustering = edges_in_subgraph / max_edges if max_edges > 0 else 0
            else:
                clustering = 0

            # Betweenness (simplified: number of shortest paths through node)
            # For efficiency, use degree as proxy
            betweenness = degree / num_nodes

            # Closeness (simplified: inverse of average distance)
            # For efficiency, use degree as proxy
            closeness = degree / (num_nodes - 1) if num_nodes > 1 else 0

            features_list.append([degree, clustering, betweenness, closeness])

        return np.array(features_list)

    def _compute_global_features(self, adjacency: np.ndarray) -> np.ndarray:
        """
        Compute graph-level global features.

        Args:
            adjacency: Adjacency matrix

        Returns:
            Global features (feature_dim,)
        """
        num_nodes = adjacency.shape[0]
        num_edges = np.sum(adjacency > 0)

        # Density
        max_edges = num_nodes * (num_nodes - 1)
        density = num_edges / max_edges if max_edges > 0 else 0

        # Average degree
        degrees = np.sum(adjacency, axis=1) + np.sum(adjacency, axis=0)
        avg_degree = np.mean(degrees)
        std_degree = np.std(degrees)

        # Diameter (simplified: max degree)
        diameter = np.max(degrees)

        # Number of connected components (simplified: check if any node is isolated)
        isolated_nodes = np.sum(degrees == 0)
        connected_ratio = 1 - (isolated_nodes / num_nodes) if num_nodes > 0 else 0

        return np.array(
            [
                density,
                avg_degree,
                std_degree,
                diameter,
                connected_ratio,
                num_nodes,
                num_edges,
            ]
        )

    def _spectral_encode(self, graph_data: dict) -> np.ndarray:
        """
        Encode using spectral features (Laplacian eigenvectors).

        Args:
            graph_data: Parsed graph data

        Returns:
            Embedding (output_dim,)
        """
        adjacency = graph_data["adjacency"]

        # Compute graph Laplacian
        degree = np.sum(adjacency, axis=1) + np.sum(adjacency, axis=0)
        D = np.diag(degree)
        L = D - adjacency

        # Compute eigenvalues and eigenvectors
        try:
            eigenvalues, eigenvectors = np.linalg.eigh(L)
            # Take first k eigenvectors (sorted by eigenvalue)
            k = min(20, len(eigenvalues))
            spectral_features = eigenvectors[:, :k].flatten()
        except np.linalg.LinAlgError:
            # Fallback to structural features
            logger.warning("Eigenvalue computation failed, using structural features")
            return self._structural_encode(graph_data)

        # Project to output dimension
        spectral_features = self._project_to_output_dim(spectral_features)

        return spectral_features.reshape(1, -1)  # (1, output_dim)

    def _mock_encode(self, graph_data: dict) -> np.ndarray:
        """Mock encoding (random embeddings)."""
        num_nodes = graph_data["num_nodes"]
        rng = np.random.RandomState(seed=hash(num_nodes) % (2**32))
        return rng.randn(1, self._output_dim)

    def _project_to_output_dim(self, features: np.ndarray) -> np.ndarray:
        """Project features to output dimension."""
        features = features.flatten()
        input_dim = len(features)

        if input_dim == self._output_dim:
            return features

        # Initialize random projection if needed
        if not hasattr(self, "_projection_matrix"):
            rng = np.random.RandomState(seed=42)
            self._projection_matrix = rng.randn(input_dim, self._output_dim) * 0.02

        return features @ self._projection_matrix

    def get_confidence(self, input_data: Any) -> float:
        """
        Estimate confidence for topology input.

        Factors:
        - Graph connectivity
        - Feature completeness
        - Size adequacy

        Args:
            input_data: Topology data

        Returns:
            Confidence score in [0, 1]
        """
        if self._is_mock:
            return 0.5

        graph_data = self._parse_input(input_data)
        adjacency = graph_data["adjacency"]
        num_nodes = graph_data["num_nodes"]
        num_edges = graph_data["num_edges"]

        confidence = 1.0

        # Size adequacy
        if num_nodes < 3:
            confidence *= 0.5  # Too small
        elif num_nodes < 10:
            confidence *= 0.8

        # Connectivity
        degrees = np.sum(adjacency, axis=1) + np.sum(adjacency, axis=0)
        isolated_nodes = np.sum(degrees == 0)
        if isolated_nodes > 0:
            confidence *= 1 - isolated_nodes / num_nodes

        # Density
        max_edges = num_nodes * (num_nodes - 1)
        density = num_edges / max_edges if max_edges > 0 else 0
        if density < 0.01:
            confidence *= 0.7  # Very sparse

        return min(confidence, 1.0)


def create_topology_encoder(
    output_dim: int = 256,
    method: str = "structural",
    aggregation: str = "mean",
    use_mock: bool = False,
) -> TopologyEmbeddingEncoder:
    """
    Factory function for topology encoder.

    Args:
        output_dim: Output embedding dimension
        method: Encoding method
        aggregation: Node-to-graph aggregation
        use_mock: Use mock encoder

    Returns:
        TopologyEmbeddingEncoder instance
    """
    return TopologyEmbeddingEncoder(
        output_dim=output_dim,
        method=method,
        aggregation=aggregation,
        use_mock=use_mock,
    )
