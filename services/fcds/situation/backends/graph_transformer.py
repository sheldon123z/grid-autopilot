"""
Graph Transformer Backend for Situation Awareness.

Implements SituationAwarenessModel using Graph Transformer architecture
with full self-attention over graph nodes.
"""

from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from ..framework.base import (
    AttentionWeights,
    BaseSituationAwarenessModel,
    NodeEmbeddings,
    RiskScores,
    Trajectories,
)

# =============================================================================
# Graph Transformer Architecture
# =============================================================================


class GraphTransformerLayer(nn.Module):
    """
    Single Graph Transformer layer with multi-head self-attention.

    Differences from standard Transformer:
    - Incorporates graph structure through edge-aware attention
    - Spatial positional encoding for graph nodes
    - Optional edge features in attention computation
    """

    def __init__(
        self,
        hidden_dim: int,
        num_heads: int = 8,
        dropout: float = 0.1,
        use_edge_features: bool = False,
    ):
        super().__init__()

        assert hidden_dim % num_heads == 0, "hidden_dim must be divisible by num_heads"

        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads
        self.use_edge_features = use_edge_features

        # Multi-head attention
        self.q_proj = nn.Linear(hidden_dim, hidden_dim)
        self.k_proj = nn.Linear(hidden_dim, hidden_dim)
        self.v_proj = nn.Linear(hidden_dim, hidden_dim)
        self.out_proj = nn.Linear(hidden_dim, hidden_dim)

        # Edge feature projection (if used)
        if use_edge_features:
            self.edge_proj = nn.Linear(hidden_dim, num_heads)

        # Feed-forward network
        self.ffn = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim * 4, hidden_dim),
            nn.Dropout(dropout),
        )

        # Layer norms
        self.norm1 = nn.LayerNorm(hidden_dim)
        self.norm2 = nn.LayerNorm(hidden_dim)

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: Optional[torch.Tensor] = None,
        edge_features: Optional[torch.Tensor] = None,
        return_attention: bool = False,
    ):
        """
        Forward pass through transformer layer.

        Args:
            x: Node features [num_nodes, hidden_dim]
            edge_index: Edge connectivity [2, num_edges] (optional mask)
            edge_features: Edge features [num_edges, hidden_dim] (optional)
            return_attention: Whether to return attention weights

        Returns:
            h: Updated node features
            attention_weights: Attention matrix (if requested)
        """
        num_nodes = x.size(0)

        # Self-attention with residual
        residual = x
        x = self.norm1(x)

        # Compute Q, K, V
        q = self.q_proj(x).view(num_nodes, self.num_heads, self.head_dim)
        k = self.k_proj(x).view(num_nodes, self.num_heads, self.head_dim)
        v = self.v_proj(x).view(num_nodes, self.num_heads, self.head_dim)

        # Scaled dot-product attention
        scores = torch.einsum("nhd,mhd->nmh", q, k) / (self.head_dim**0.5)

        # Apply graph structure mask (if provided)
        if edge_index is not None:
            mask = torch.full((num_nodes, num_nodes), float("-inf"), device=x.device)
            mask[edge_index[0], edge_index[1]] = 0  # Allow attention on edges
            mask = mask.unsqueeze(-1)  # [num_nodes, num_nodes, 1]
            scores = scores + mask

        # Apply edge features (if provided)
        if self.use_edge_features and edge_features is not None and edge_index is not None:
            edge_bias = self.edge_proj(edge_features)  # [num_edges, num_heads]
            edge_mask = torch.zeros((num_nodes, num_nodes, self.num_heads), device=x.device)
            edge_mask[edge_index[0], edge_index[1]] = edge_bias
            scores = scores + edge_mask

        # Softmax and apply to values
        attn = F.softmax(scores, dim=1)  # [num_nodes, num_nodes, num_heads]
        attn = self.dropout(attn)

        # Aggregate values
        h = torch.einsum("nmh,mhd->nhd", attn, v)
        h = h.reshape(num_nodes, self.hidden_dim)
        h = self.out_proj(h)
        h = self.dropout(h)

        # Residual connection
        h = residual + h

        # Feed-forward with residual
        residual = h
        h = self.norm2(h)
        h = self.ffn(h)
        h = residual + h

        attention_weights = attn.mean(dim=-1).detach() if return_attention else None

        return h, attention_weights


class GraphTransformerEncoder(nn.Module):
    """
    Stack of Graph Transformer layers.
    """

    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        num_layers: int = 6,
        num_heads: int = 8,
        dropout: float = 0.1,
        use_edge_features: bool = False,
    ):
        super().__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        # Input projection
        self.input_proj = nn.Linear(input_dim, hidden_dim)

        # Positional encoding (learnable)
        self.pos_encoding = nn.Parameter(torch.randn(1, 500, hidden_dim) * 0.02)

        # Transformer layers
        self.layers = nn.ModuleList(
            [
                GraphTransformerLayer(
                    hidden_dim=hidden_dim,
                    num_heads=num_heads,
                    dropout=dropout,
                    use_edge_features=use_edge_features,
                )
                for _ in range(num_layers)
            ]
        )

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: Optional[torch.Tensor] = None,
        edge_features: Optional[torch.Tensor] = None,
        return_attention: bool = False,
    ):
        """
        Forward pass through all transformer layers.

        Returns:
            h: Final node embeddings
            attention_weights: List of attention matrices per layer (if requested)
        """
        num_nodes = x.size(0)

        # Input projection
        h = self.input_proj(x)

        # Add positional encoding
        h = h + self.pos_encoding[:, :num_nodes, :]
        h = self.dropout(h)

        # Apply transformer layers
        attention_weights = [] if return_attention else None

        for layer in self.layers:
            h, attn = layer(h, edge_index, edge_features, return_attention)
            if return_attention:
                attention_weights.append(attn.cpu().numpy())

        return h, attention_weights


# =============================================================================
# Graph Transformer Model Implementation
# =============================================================================


class GraphTransformerModel(BaseSituationAwarenessModel):
    """
    Graph Transformer implementation of SituationAwarenessModel.

    Features:
    - Full self-attention over graph nodes
    - Edge-aware attention mechanism
    - Learnable positional encoding
    - Multi-horizon forecasting
    - Attention-based explainability
    """

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        num_layers: int = 6,
        num_heads: int = 8,
        dropout: float = 0.1,
        use_edge_features: bool = False,
        forecast_horizons: Optional[List[int]] = None,
        device: str = "cpu",
    ):
        super().__init__(
            name="graph_transformer",
            hidden_dim=hidden_dim,
            supports_attention=True,
            supports_training=True,
            is_mock=False,
        )

        self.input_dim = input_dim
        self.num_layers = num_layers
        self.num_heads = num_heads
        self.dropout = dropout
        self.use_edge_features = use_edge_features
        self.forecast_horizons = forecast_horizons or [5, 15, 60]
        self.device = torch.device(device)

        # Build encoder
        self.encoder = GraphTransformerEncoder(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            num_layers=num_layers,
            num_heads=num_heads,
            dropout=dropout,
            use_edge_features=use_edge_features,
        ).to(self.device)

        # Risk predictor
        self.risk_predictor = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid(),
        ).to(self.device)

        # Forecast head
        self.forecast_head = nn.ModuleList(
            [
                nn.Sequential(
                    nn.Linear(hidden_dim, hidden_dim),
                    nn.ReLU(),
                    nn.Dropout(dropout),
                    nn.Linear(hidden_dim, 1),
                    nn.Sigmoid(),
                )
                for _ in range(len(self.forecast_horizons))
            ]
        ).to(self.device)

        self._mark_loaded()

    @torch.no_grad()
    def encode(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        temporal_features: Optional[np.ndarray] = None,
        edge_features: Optional[np.ndarray] = None,
        return_attention: bool = False,
    ) -> tuple[NodeEmbeddings, Optional[AttentionWeights]]:
        """Encode graph using Graph Transformer."""
        self.encoder.eval()

        # Convert to tensors
        x = torch.from_numpy(node_features).float().to(self.device)
        edge_idx = (
            torch.from_numpy(edge_index).long().to(self.device) if edge_index is not None else None
        )
        edge_feat = (
            torch.from_numpy(edge_features).float().to(self.device)
            if edge_features is not None
            else None
        )

        # Forward pass
        embeddings_tensor, attention_weights_list = self.encoder(
            x, edge_idx, edge_feat, return_attention=return_attention
        )

        # Convert to numpy
        embeddings_np = embeddings_tensor.cpu().numpy()

        embeddings = NodeEmbeddings(
            embeddings=embeddings_np,
            metadata={
                "model": self.name,
                "hidden_dim": self.hidden_dim,
                "num_layers": self.num_layers,
                "num_heads": self.num_heads,
            },
        )

        attention = None
        if return_attention and attention_weights_list:
            attention = AttentionWeights(
                spatial=attention_weights_list, metadata={"num_layers": len(attention_weights_list)}
            )

        return embeddings, attention

    @torch.no_grad()
    def predict_risk(self, embeddings: NodeEmbeddings) -> RiskScores:
        """Predict risk scores from embeddings."""
        self.risk_predictor.eval()

        x = torch.from_numpy(embeddings.embeddings).float().to(self.device)
        risk_tensor = self.risk_predictor(x).squeeze(-1)
        risk_np = risk_tensor.cpu().numpy()

        return RiskScores(scores=risk_np, metadata={"model": self.name})

    @torch.no_grad()
    def forecast(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        horizons: List[int],
        temporal_features: Optional[np.ndarray] = None,
    ) -> Trajectories:
        """Forecast risk scores at multiple horizons."""
        self.encoder.eval()

        # Encode
        x = torch.from_numpy(node_features).float().to(self.device)
        edge_idx = (
            torch.from_numpy(edge_index).long().to(self.device) if edge_index is not None else None
        )

        embeddings_tensor, _ = self.encoder(x, edge_idx, return_attention=False)

        # Forecast each horizon
        predictions = []
        for predictor in self.forecast_head:
            pred = predictor(embeddings_tensor).squeeze(-1)
            predictions.append(pred.cpu().numpy())

        predictions_np = np.stack(predictions, axis=0)

        return Trajectories(
            predictions=predictions_np,
            horizons=self.forecast_horizons,
            metadata={"model": self.name},
        )

    def get_config(self) -> Dict[str, Any]:
        """Get model configuration."""
        config = super().get_config()
        config.update(
            {
                "input_dim": self.input_dim,
                "num_layers": self.num_layers,
                "num_heads": self.num_heads,
                "dropout": self.dropout,
                "use_edge_features": self.use_edge_features,
                "forecast_horizons": self.forecast_horizons,
                "device": str(self.device),
                "num_parameters": sum(p.numel() for p in self.encoder.parameters()),
            }
        )
        return config
