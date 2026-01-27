"""
Spatio-Temporal Graph Neural Network (ST-GNN)

This module provides both real PyTorch Geometric implementation and a mock fallback.
The real implementation uses GATv2Conv for spatial attention and TransformerConv
for temporal processing. Falls back to mock when PyTorch Geometric is unavailable.
"""

import logging
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

# Fix: Ensure local config.py is found before shared/config package
sys.path.insert(0, str(Path(__file__).parent.resolve()))

from config import STGNNConfig

logger = logging.getLogger(__name__)

# Try to import PyTorch Geometric
_TORCH_AVAILABLE = False
_PYG_AVAILABLE = False

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    _TORCH_AVAILABLE = True

    try:
        from torch_geometric.data import Data as PyGData  # noqa: F401
        from torch_geometric.nn import GATv2Conv, LayerNorm, TransformerConv  # noqa: F401

        _PYG_AVAILABLE = True
        logger.info("PyTorch Geometric loaded successfully")
    except ImportError:
        logger.warning("PyTorch Geometric not available, using mock implementation")
except ImportError:
    logger.warning("PyTorch not available, using mock implementation")


@dataclass
class GraphData:
    """Graph structure and features"""

    node_features: np.ndarray  # Shape: (num_nodes, feature_dim)
    edge_index: np.ndarray  # Shape: (2, num_edges)
    edge_features: Optional[np.ndarray] = None  # Shape: (num_edges, edge_feature_dim)
    temporal_features: Optional[np.ndarray] = (
        None  # Shape: (num_nodes, temporal_window, feature_dim)
    )


class BaseSTGNN(ABC):
    """Abstract base class for ST-GNN implementations"""

    @abstractmethod
    def forward(
        self, graph_data: GraphData, return_attention: bool = False
    ) -> Dict[str, np.ndarray]:
        """Forward pass through the ST-GNN"""
        pass

    @abstractmethod
    def predict_risk(self, node_embeddings: np.ndarray) -> np.ndarray:
        """Predict risk scores from node embeddings"""
        pass

    @abstractmethod
    def predict_future(self, graph_data: GraphData, steps_ahead: int) -> np.ndarray:
        """Predict future risk scores"""
        pass


# =============================================================================
# PyTorch Geometric Implementation
# =============================================================================

if _PYG_AVAILABLE:

    class TemporalAttention(nn.Module):
        """Multi-head temporal attention for time series features"""

        def __init__(
            self,
            hidden_dim: int,
            temporal_hidden_dim: int,
            num_heads: int = 4,
            dropout: float = 0.1,
        ):
            super().__init__()
            self.hidden_dim = hidden_dim
            self.num_heads = num_heads
            self.head_dim = temporal_hidden_dim // num_heads

            self.query = nn.Linear(hidden_dim, temporal_hidden_dim)
            self.key = nn.Linear(hidden_dim, temporal_hidden_dim)
            self.value = nn.Linear(hidden_dim, hidden_dim)
            self.output_proj = nn.Linear(hidden_dim, hidden_dim)
            self.dropout = nn.Dropout(dropout)
            self.layer_norm = nn.LayerNorm(hidden_dim)

        def forward(
            self, current_embeddings: torch.Tensor, temporal_features: torch.Tensor
        ) -> Tuple[torch.Tensor, torch.Tensor]:
            """
            Apply temporal attention mechanism

            Args:
                current_embeddings: Current node embeddings (num_nodes, hidden_dim)
                temporal_features: Historical features (num_nodes, temporal_window, hidden_dim)

            Returns:
                Updated embeddings and attention weights
            """
            num_nodes, temporal_window, _ = temporal_features.shape

            # Project queries from current embeddings
            Q = self.query(current_embeddings)  # (num_nodes, temporal_hidden_dim)

            # Project keys and values from temporal features
            K = self.key(temporal_features)  # (num_nodes, temporal_window, temporal_hidden_dim)
            V = self.value(temporal_features)  # (num_nodes, temporal_window, hidden_dim)

            # Reshape for multi-head attention
            Q = Q.view(num_nodes, 1, self.num_heads, self.head_dim).transpose(1, 2)  # (N, H, 1, D)
            K = K.view(num_nodes, temporal_window, self.num_heads, self.head_dim).transpose(
                1, 2
            )  # (N, H, T, D)
            V_reshaped = V.view(num_nodes, temporal_window, -1)

            # Compute attention scores
            scale = float(self.head_dim) ** -0.5
            attention_scores = torch.matmul(Q, K.transpose(-2, -1)) * scale  # (N, H, 1, T)
            attention_weights = F.softmax(attention_scores, dim=-1)
            attention_weights = self.dropout(attention_weights)

            # Apply attention to values (simplified for output)
            attention_collapsed = attention_weights.squeeze(2).mean(dim=1)  # (N, T)
            context = torch.einsum("nt,ntd->nd", attention_collapsed, V_reshaped)

            # Output projection
            output = self.output_proj(context)

            # Residual connection and layer normalization
            output = self.layer_norm(current_embeddings + output)

            return output, attention_collapsed.detach().cpu().numpy()

    class SpatialGATBlock(nn.Module):
        """Spatial Graph Attention block using GATv2Conv"""

        def __init__(
            self,
            in_channels: int,
            out_channels: int,
            heads: int = 4,
            dropout: float = 0.1,
            add_self_loops: bool = True,
        ):
            super().__init__()
            self.conv = GATv2Conv(
                in_channels,
                out_channels // heads,
                heads=heads,
                dropout=dropout,
                add_self_loops=add_self_loops,
                concat=True,
            )
            self.layer_norm = LayerNorm(out_channels)
            self.dropout = nn.Dropout(dropout)

            # For residual connection when dimensions match
            self.residual = (
                nn.Identity()
                if in_channels == out_channels
                else nn.Linear(in_channels, out_channels)
            )

        def forward(
            self, x: torch.Tensor, edge_index: torch.Tensor, return_attention: bool = False
        ) -> Tuple[torch.Tensor, Optional[torch.Tensor]]:
            """
            Apply spatial graph attention

            Args:
                x: Node features (num_nodes, in_channels)
                edge_index: Graph connectivity (2, num_edges)
                return_attention: Whether to return attention weights

            Returns:
                Updated node features and optional attention weights
            """
            identity = self.residual(x)

            if return_attention:
                out, (edge_idx, attention) = self.conv(x, edge_index, return_attention_weights=True)
            else:
                out = self.conv(x, edge_index)
                attention = None

            out = self.dropout(out)
            out = self.layer_norm(out + identity)
            out = F.elu(out)

            return out, attention

    class RealSTGNN(nn.Module, BaseSTGNN):
        """
        Real Spatio-Temporal Graph Neural Network using PyTorch Geometric

        Architecture:
        - Input projection layer
        - Temporal attention for historical features
        - Multiple spatial GATv2Conv layers
        - Output projection for risk prediction
        """

        def __init__(self, config: STGNNConfig):
            super().__init__()
            self.config = config
            self.hidden_dim = config.hidden_dim
            self.num_layers = config.num_layers
            self.temporal_window = config.temporal_window
            self.num_heads = config.num_heads
            self.dropout = config.dropout

            # Input projection (will be dynamically created based on input dim)
            self._input_proj = None
            self._input_dim = None

            # Temporal attention
            self.temporal_attention = TemporalAttention(
                hidden_dim=config.hidden_dim,
                temporal_hidden_dim=config.temporal_hidden_dim,
                num_heads=config.num_heads,
                dropout=config.dropout,
            )

            # Spatial GNN layers
            self.spatial_layers = nn.ModuleList()
            for i in range(config.num_layers):
                self.spatial_layers.append(
                    SpatialGATBlock(
                        in_channels=config.hidden_dim,
                        out_channels=config.hidden_dim,
                        heads=config.num_heads,
                        dropout=config.dropout,
                    )
                )

            # Output projection for risk prediction
            self.risk_head = nn.Sequential(
                nn.Linear(config.hidden_dim, config.hidden_dim // 2),
                nn.ReLU(),
                nn.Dropout(config.dropout),
                nn.Linear(config.hidden_dim // 2, 1),
                nn.Sigmoid(),
            )

            # Layer normalization for output
            self.output_norm = nn.LayerNorm(config.hidden_dim)

        def _get_input_proj(self, input_dim: int) -> nn.Module:
            """Get or create input projection layer"""
            if self._input_proj is None or self._input_dim != input_dim:
                self._input_dim = input_dim
                self._input_proj = nn.Sequential(
                    nn.Linear(input_dim, self.hidden_dim),
                    nn.LayerNorm(self.hidden_dim),
                    nn.ReLU(),
                    nn.Dropout(self.dropout),
                ).to(next(self.parameters()).device if len(list(self.parameters())) > 0 else "cpu")
            return self._input_proj

        def _to_tensor(self, data: np.ndarray) -> torch.Tensor:
            """Convert numpy array to tensor"""
            device = next(self.parameters()).device if len(list(self.parameters())) > 0 else "cpu"
            return torch.tensor(data, dtype=torch.float32, device=device)

        def _to_numpy(self, tensor: torch.Tensor) -> np.ndarray:
            """Convert tensor to numpy array"""
            return tensor.detach().cpu().numpy()

        def forward(
            self, graph_data: GraphData, return_attention: bool = False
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
            # Convert to tensors
            node_features = self._to_tensor(graph_data.node_features)
            edge_index = torch.tensor(
                graph_data.edge_index, dtype=torch.long, device=node_features.device
            )

            # Input projection
            input_proj = self._get_input_proj(node_features.shape[1])
            embeddings = input_proj(node_features)

            # Process temporal features if available
            temporal_attention_weights = None
            if graph_data.temporal_features is not None:
                temporal_features = self._to_tensor(graph_data.temporal_features)
                # Project temporal features to hidden dim
                temporal_proj = input_proj.to(temporal_features.device)
                batch_size, temporal_window, feat_dim = temporal_features.shape
                temporal_features_flat = temporal_features.view(-1, feat_dim)
                temporal_features_proj = temporal_proj(temporal_features_flat)
                temporal_features_proj = temporal_features_proj.view(
                    batch_size, temporal_window, -1
                )

                embeddings, temporal_attention_weights = self.temporal_attention(
                    embeddings, temporal_features_proj
                )

            # Spatial GNN layers
            spatial_attention_weights = []
            for layer in self.spatial_layers:
                embeddings, attention = layer(
                    embeddings, edge_index, return_attention=return_attention
                )
                if return_attention and attention is not None:
                    # Convert attention to dense matrix
                    num_nodes = embeddings.shape[0]
                    attention_matrix = np.zeros((num_nodes, num_nodes))
                    edge_idx_np = edge_index.cpu().numpy()
                    attention_np = attention.mean(dim=-1).cpu().numpy()
                    for i, (src, dst) in enumerate(zip(edge_idx_np[0], edge_idx_np[1])):
                        attention_matrix[src, dst] = attention_np[i]
                    spatial_attention_weights.append(attention_matrix)

            # Output normalization
            embeddings = self.output_norm(embeddings)

            result = {"node_embeddings": self._to_numpy(embeddings)}

            if return_attention:
                result["spatial_attention"] = (
                    spatial_attention_weights if spatial_attention_weights else None
                )
                result["temporal_attention"] = temporal_attention_weights

            return result

        def predict_risk(self, node_embeddings: np.ndarray) -> np.ndarray:
            """
            Predict risk scores from node embeddings

            Args:
                node_embeddings: Node embeddings from forward pass

            Returns:
                Risk scores for each node (0-1 range)
            """
            embeddings = self._to_tensor(node_embeddings)
            with torch.no_grad():
                risk_scores = self.risk_head(embeddings).squeeze(-1)
            return self._to_numpy(risk_scores)

        def predict_future(self, graph_data: GraphData, steps_ahead: int) -> np.ndarray:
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

            # For future prediction, we simulate temporal evolution
            # In a more sophisticated model, this would use an autoregressive decoder
            future_risks = []
            embeddings_tensor = self._to_tensor(current_embeddings)

            with torch.no_grad():
                for step in range(steps_ahead):
                    # Add temporal evolution with increasing uncertainty
                    noise_scale = 0.02 * (step + 1)
                    noise = torch.randn_like(embeddings_tensor) * noise_scale
                    evolved_embeddings = embeddings_tensor + noise

                    risk_scores = self.risk_head(evolved_embeddings).squeeze(-1)
                    future_risks.append(self._to_numpy(risk_scores))

            return np.array(future_risks)


# =============================================================================
# Mock Implementation (Fallback)
# =============================================================================


class MockSTGNN(BaseSTGNN):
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
        self, graph_data: GraphData, return_attention: bool = False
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
        node_features.shape[0]

        # Initialize embeddings
        embeddings = self._project_to_hidden(node_features)

        # Process temporal information if available
        temporal_attention_weights = None
        if graph_data.temporal_features is not None:
            embeddings, temporal_attention_weights = self._temporal_attention(
                embeddings, graph_data.temporal_features
            )

        # Process spatial information through GNN layers
        spatial_attention_weights = []
        for layer_idx in range(self.num_layers):
            embeddings, layer_attention = self._spatial_layer(
                embeddings, graph_data.edge_index, layer_idx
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
            base = np.tile(
                features[i][: min(len(features[i]), self.hidden_dim)],
                (self.hidden_dim // min(len(features[i]), self.hidden_dim) + 1),
            )[: self.hidden_dim]
            projected[i] = base / feature_norm + np.random.randn(self.hidden_dim) * 0.01

        return projected

    def _temporal_attention(
        self, current_embeddings: np.ndarray, temporal_features: np.ndarray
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
        self, embeddings: np.ndarray, edge_index: np.ndarray, layer_idx: int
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

    def predict_future(self, graph_data: GraphData, steps_ahead: int) -> np.ndarray:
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


# =============================================================================
# Factory Function
# =============================================================================


class STGNN:
    """
    Factory class for ST-GNN that automatically selects implementation

    Uses PyTorch Geometric implementation if available, otherwise falls back to mock.
    """

    def __init__(self, config: STGNNConfig, force_mock: bool = False):
        """
        Initialize ST-GNN

        Args:
            config: ST-GNN configuration
            force_mock: If True, always use mock implementation
        """
        self.config = config
        self._is_mock = True

        if force_mock or not _PYG_AVAILABLE:
            if not _PYG_AVAILABLE and not force_mock:
                logger.info("PyTorch Geometric not available, using mock ST-GNN")
            self._impl = MockSTGNN(config)
            self._is_mock = True
        else:
            try:
                self._impl = RealSTGNN(config)
                self._is_mock = False
                logger.info("Using PyTorch Geometric ST-GNN implementation")
            except Exception as e:
                logger.warning(f"Failed to initialize real ST-GNN: {e}, falling back to mock")
                self._impl = MockSTGNN(config)
                self._is_mock = True

    @property
    def is_mock(self) -> bool:
        """Check if using mock implementation"""
        return self._is_mock

    @property
    def hidden_dim(self) -> int:
        """Get hidden dimension"""
        return self._impl.hidden_dim

    @property
    def num_layers(self) -> int:
        """Get number of layers"""
        return self._impl.num_layers

    @property
    def temporal_window(self) -> int:
        """Get temporal window size"""
        return self._impl.temporal_window

    @property
    def num_heads(self) -> int:
        """Get number of attention heads"""
        return self._impl.num_heads

    @property
    def dropout(self) -> float:
        """Get dropout rate"""
        return self._impl.dropout

    # For MockSTGNN compatibility
    @property
    def spatial_weights(self):
        """Get spatial weights (mock only)"""
        if hasattr(self._impl, "spatial_weights"):
            return self._impl.spatial_weights
        return None

    @property
    def temporal_weights(self):
        """Get temporal weights (mock only)"""
        if hasattr(self._impl, "temporal_weights"):
            return self._impl.temporal_weights
        return None

    def forward(
        self, graph_data: GraphData, return_attention: bool = False
    ) -> Dict[str, np.ndarray]:
        """Forward pass through the ST-GNN"""
        return self._impl.forward(graph_data, return_attention)

    def predict_risk(self, node_embeddings: np.ndarray) -> np.ndarray:
        """Predict risk scores from node embeddings"""
        return self._impl.predict_risk(node_embeddings)

    def predict_future(self, graph_data: GraphData, steps_ahead: int) -> np.ndarray:
        """Predict future risk scores"""
        return self._impl.predict_future(graph_data, steps_ahead)
