"""
Spatio-Temporal Graph Neural Network (Mock Implementation)

This is a mock implementation that simulates ST-GNN behavior without requiring PyTorch.
In production, this would use PyTorch Geometric with real graph convolution layers.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from .config import STGNNConfig


@dataclass
class GraphData:
    """Graph structure and features"""

    node_features: np.ndarray  # Shape: (num_nodes, feature_dim)
    edge_index: np.ndarray  # Shape: (2, num_edges)
    edge_features: Optional[np.ndarray] = None  # Shape: (num_edges, edge_feature_dim)
    temporal_features: Optional[np.ndarray] = None  # Shape: (num_nodes, temporal_window, feature_dim)


class MockSTGNN:
    """
    Mock Spatio-Temporal Graph Neural Network

    Simulates the behavior of a real ST-GNN model for testing purposes.
    In production, this would be replaced with a PyTorch-based implementation.
    """

    def __init__(self, config: STGNNConfig):
        self.config = config
        self.hidden_dim = config.hidden_dim
        self.num_layers = config.num_layers
        self.temporal_window = config.temporal_window
        self.num_heads = config.num_heads
        self.dropout = config.dropout

        # Initialize mock model parameters
        self._initialize_mock_parameters()

    def _initialize_mock_parameters(self):
        """Initialize mock model parameters with random values"""
        np.random.seed(42)  # For reproducibility in testing

        # Mock spatial attention weights
        self.spatial_weights = {
            f"layer_{i}": np.random.randn(self.hidden_dim, self.hidden_dim) * 0.01
            for i in range(self.num_layers)
        }

        # Mock temporal attention weights
        self.temporal_weights = {
            "query": np.random.randn(self.hidden_dim, self.config.temporal_hidden_dim) * 0.01,
            "key": np.random.randn(self.hidden_dim, self.config.temporal_hidden_dim) * 0.01,
            "value": np.random.randn(self.hidden_dim, self.hidden_dim) * 0.01,
        }

        # Mock output projection
        self.output_projection = np.random.randn(self.hidden_dim, self.hidden_dim) * 0.01

    def forward(
        self,
        graph_data: GraphData,
        return_attention: bool = False
    ) -> Dict[str, np.ndarray]:
        """
        Forward pass through the ST-GNN

        Args:
            graph_data: Input graph structure and features
            return_attention: Whether to return attention weights

        Returns:
            Dictionary containing:
                - node_embeddings: Final node embeddings
                - spatial_attention: Spatial attention weights (if return_attention=True)
                - temporal_attention: Temporal attention weights (if return_attention=True)
        """
        node_features = graph_data.node_features
        num_nodes = node_features.shape[0]

        # Initialize embeddings
        embeddings = self._project_to_hidden(node_features)

        # Process temporal information if available
        temporal_attention_weights = None
        if graph_data.temporal_features is not None:
            embeddings, temporal_attention_weights = self._temporal_attention(
                embeddings,
                graph_data.temporal_features
            )

        # Process spatial information through GNN layers
        spatial_attention_weights = []
        for layer_idx in range(self.num_layers):
            embeddings, layer_attention = self._spatial_layer(
                embeddings,
                graph_data.edge_index,
                layer_idx
            )
            spatial_attention_weights.append(layer_attention)

        # Final projection
        node_embeddings = self._output_projection(embeddings)

        result = {"node_embeddings": node_embeddings}

        if return_attention:
            result["spatial_attention"] = spatial_attention_weights
            result["temporal_attention"] = temporal_attention_weights

        return result

    def _project_to_hidden(self, features: np.ndarray) -> np.ndarray:
        """Project input features to hidden dimension"""
        # Mock projection: use simple linear transformation with noise
        projected = np.zeros((features.shape[0], self.hidden_dim))

        # Fill with normalized features + small random noise
        for i in range(features.shape[0]):
            feature_norm = np.linalg.norm(features[i]) + 1e-8
            base = np.tile(features[i][:min(len(features[i]), self.hidden_dim)],
                          (self.hidden_dim // min(len(features[i]), self.hidden_dim) + 1))[:self.hidden_dim]
            projected[i] = base / feature_norm + np.random.randn(self.hidden_dim) * 0.01

        return projected

    def _temporal_attention(
        self,
        current_embeddings: np.ndarray,
        temporal_features: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply temporal attention mechanism

        Args:
            current_embeddings: Current node embeddings (num_nodes, hidden_dim)
            temporal_features: Historical features (num_nodes, temporal_window, feature_dim)

        Returns:
            Updated embeddings and attention weights
        """
        num_nodes = current_embeddings.shape[0]
        temporal_window = temporal_features.shape[1]

        # Mock attention computation
        # In real implementation, this would use multi-head self-attention
        attention_weights = np.zeros((num_nodes, temporal_window))

        for i in range(num_nodes):
            # Compute mock attention scores based on feature similarity
            scores = np.zeros(temporal_window)
            for t in range(temporal_window):
                # Simulate attention score as decay over time with some noise
                decay = np.exp(-0.1 * (temporal_window - t - 1))
                noise = np.random.rand() * 0.1
                scores[t] = decay + noise

            # Softmax normalization
            exp_scores = np.exp(scores - np.max(scores))
            attention_weights[i] = exp_scores / np.sum(exp_scores)

        # Apply attention to aggregate temporal information
        temporal_context = np.zeros_like(current_embeddings)
        for i in range(num_nodes):
            # Weighted sum of temporal features
            for t in range(temporal_window):
                temporal_feat = temporal_features[i, t]
                # Project temporal feature to hidden dimension
                projected = self._project_to_hidden(temporal_feat.reshape(1, -1))[0]
                temporal_context[i] += attention_weights[i, t] * projected

        # Combine current and temporal context
        updated_embeddings = current_embeddings + temporal_context

        return updated_embeddings, attention_weights

    def _spatial_layer(
        self,
        embeddings: np.ndarray,
        edge_index: np.ndarray,
        layer_idx: int
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Apply spatial graph convolution layer

        Args:
            embeddings: Current node embeddings
            edge_index: Graph edge connectivity
            layer_idx: Current layer index

        Returns:
            Updated embeddings and attention weights
        """
        num_nodes = embeddings.shape[0]
        num_edges = edge_index.shape[1] if edge_index.size > 0 else 0

        # Create adjacency-based attention
        attention_matrix = np.zeros((num_nodes, num_nodes))

        if num_edges > 0:
            # Compute attention scores for each edge
            for e in range(num_edges):
                src, dst = edge_index[0, e], edge_index[1, e]

                # Mock attention: similarity-based scoring
                similarity = np.dot(embeddings[src], embeddings[dst]) / (
                    np.linalg.norm(embeddings[src]) * np.linalg.norm(embeddings[dst]) + 1e-8
                )
                attention_matrix[src, dst] = max(0, similarity)  # ReLU-like activation

            # Normalize attention (row-wise softmax)
            for i in range(num_nodes):
                row_sum = np.sum(attention_matrix[i])
                if row_sum > 0:
                    attention_matrix[i] /= row_sum

        # Apply graph convolution with attention
        new_embeddings = np.zeros_like(embeddings)

        for i in range(num_nodes):
            # Self-connection
            new_embeddings[i] = embeddings[i].copy()

            # Aggregate from neighbors
            for j in range(num_nodes):
                if attention_matrix[i, j] > 0:
                    new_embeddings[i] += attention_matrix[i, j] * embeddings[j]

            # Apply layer transformation (mock)
            layer_weight = self.spatial_weights[f"layer_{layer_idx}"]
            new_embeddings[i] = np.tanh(new_embeddings[i] @ layer_weight.T)

        # Apply dropout (mock - randomly zero out some dimensions)
        if self.dropout > 0:
            mask = np.random.rand(*new_embeddings.shape) > self.dropout
            new_embeddings = new_embeddings * mask

        return new_embeddings, attention_matrix

    def _output_projection(self, embeddings: np.ndarray) -> np.ndarray:
        """Project embeddings to output space"""
        # Apply final linear transformation
        output = embeddings @ self.output_projection.T

        # Layer normalization (mock)
        mean = np.mean(output, axis=-1, keepdims=True)
        std = np.std(output, axis=-1, keepdims=True) + 1e-8
        normalized = (output - mean) / std

        return normalized

    def predict_risk(self, node_embeddings: np.ndarray) -> np.ndarray:
        """
        Predict risk scores from node embeddings

        Args:
            node_embeddings: Node embeddings from forward pass

        Returns:
            Risk scores for each node (0-1 range)
        """
        # Mock risk prediction: use embedding norm and specific features
        risk_scores = np.zeros(node_embeddings.shape[0])

        for i in range(node_embeddings.shape[0]):
            # Combine multiple factors
            norm = np.linalg.norm(node_embeddings[i])
            mean_val = np.mean(np.abs(node_embeddings[i]))
            max_val = np.max(np.abs(node_embeddings[i]))

            # Weighted combination
            raw_score = 0.4 * (norm / self.hidden_dim) + 0.3 * mean_val + 0.3 * max_val

            # Sigmoid to get 0-1 range
            risk_scores[i] = 1 / (1 + np.exp(-5 * (raw_score - 0.5)))

        return risk_scores

    def predict_future(
        self,
        graph_data: GraphData,
        steps_ahead: int
    ) -> np.ndarray:
        """
        Predict future risk scores

        Args:
            graph_data: Current graph state
            steps_ahead: Number of time steps to predict ahead

        Returns:
            Predicted risk scores for future time steps
        """
        # Forward pass to get current embeddings
        result = self.forward(graph_data)
        current_embeddings = result["node_embeddings"]

        # Mock future prediction with increasing uncertainty
        future_risks = []

        for step in range(steps_ahead):
            # Add temporal evolution (mock)
            # In real model, this would use recurrent or autoregressive prediction
            evolution_factor = 1.0 + 0.05 * step  # Slight increase over time
            uncertainty = np.random.randn(*current_embeddings.shape) * 0.02 * (step + 1)

            evolved_embeddings = current_embeddings * evolution_factor + uncertainty
            risk_scores = self.predict_risk(evolved_embeddings)

            future_risks.append(risk_scores)

        return np.array(future_risks)
