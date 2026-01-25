"""
PyTorch Geometric GAT Backend for Situation Awareness.

Implements SituationAwarenessModel using PyTorch Geometric's GATConv layers.
"""

from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    from torch_geometric.data import Data  # noqa: F401
    from torch_geometric.nn import GATConv

    TORCH_GEOMETRIC_AVAILABLE = True
except ImportError:
    TORCH_GEOMETRIC_AVAILABLE = False
    print("[PyGGATModel] Warning: torch_geometric not installed, using fallback")

from ..framework.base import (
    AttentionWeights,
    BaseSituationAwarenessModel,
    NodeEmbeddings,
    RiskScores,
    Trajectories,
)

# =============================================================================
# GAT Network Architecture
# =============================================================================


class GATEncoder(nn.Module):
    """
    Graph Attention Network encoder.

    Architecture:
    - Input: node_features → GAT layers → hidden embeddings
    - Multi-head attention for better representation
    - Residual connections for training stability
    """

    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        num_layers: int = 3,
        num_heads: int = 4,
        dropout: float = 0.1,
        concat_heads: bool = True,
    ):
        super().__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.num_heads = num_heads
        self.concat_heads = concat_heads

        # GAT layers
        self.gat_layers = nn.ModuleList()
        self.layer_norms = nn.ModuleList()

        # Input layer
        in_channels = input_dim
        out_channels = hidden_dim if not concat_heads else hidden_dim // num_heads

        for i in range(num_layers):
            if i == num_layers - 1:
                # Last layer: single head, no concatenation
                self.gat_layers.append(
                    GATConv(
                        in_channels,
                        hidden_dim,
                        heads=1,
                        dropout=dropout,
                        concat=False,
                    )
                )
                self.layer_norms.append(nn.LayerNorm(hidden_dim))
                in_channels = hidden_dim
            else:
                self.gat_layers.append(
                    GATConv(
                        in_channels,
                        out_channels,
                        heads=num_heads,
                        dropout=dropout,
                        concat=concat_heads,
                    )
                )
                effective_dim = hidden_dim if concat_heads else out_channels
                self.layer_norms.append(nn.LayerNorm(effective_dim))
                in_channels = effective_dim

        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        return_attention: bool = False,
    ):
        """
        Forward pass through GAT layers.

        Args:
            x: Node features [num_nodes, input_dim]
            edge_index: Edge indices [2, num_edges]
            return_attention: Whether to return attention weights

        Returns:
            embeddings: [num_nodes, hidden_dim]
            attention_weights: List of attention matrices (if requested)
        """
        attention_weights = [] if return_attention else None

        for i, (gat_layer, layer_norm) in enumerate(zip(self.gat_layers, self.layer_norms)):
            # Apply GAT layer
            if return_attention:
                h, (edge_idx, alpha) = gat_layer(x, edge_index, return_attention_weights=True)
                # Store attention: convert to dense matrix
                num_nodes = x.size(0)
                attn_matrix = torch.zeros((num_nodes, num_nodes), device=x.device)
                for j, (src, dst) in enumerate(edge_idx.t().tolist()):
                    attn_matrix[src, dst] = alpha[j].mean()  # Average over heads
                attention_weights.append(attn_matrix.cpu().numpy())
            else:
                h = gat_layer(x, edge_index)

            # Residual connection (if dimensions match)
            if i > 0 and x.size(1) == h.size(1):
                h = h + x

            # Layer norm + activation + dropout
            h = layer_norm(h)
            if i < self.num_layers - 1:  # No activation on last layer
                h = F.elu(h)
            h = self.dropout(h)

            x = h

        return x, attention_weights


class RiskPredictor(nn.Module):
    """
    MLP for predicting node-level risk scores from embeddings.
    """

    def __init__(
        self,
        hidden_dim: int,
        num_hidden_layers: int = 2,
        dropout: float = 0.1,
    ):
        super().__init__()

        layers = []
        in_dim = hidden_dim

        for _ in range(num_hidden_layers):
            layers.extend(
                [
                    nn.Linear(in_dim, hidden_dim),
                    nn.LayerNorm(hidden_dim),
                    nn.ReLU(),
                    nn.Dropout(dropout),
                ]
            )
            in_dim = hidden_dim

        # Output layer
        layers.append(nn.Linear(hidden_dim, 1))
        layers.append(nn.Sigmoid())  # Risk scores in [0, 1]

        self.mlp = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Predict risk scores from embeddings."""
        return self.mlp(x).squeeze(-1)


class TemporalForecastHead(nn.Module):
    """
    Forecast future risk scores at multiple horizons.
    """

    def __init__(
        self,
        hidden_dim: int,
        num_horizons: int,
        dropout: float = 0.1,
    ):
        super().__init__()

        self.num_horizons = num_horizons

        # Horizon-specific prediction heads
        self.horizon_predictors = nn.ModuleList(
            [
                nn.Sequential(
                    nn.Linear(hidden_dim, hidden_dim),
                    nn.ReLU(),
                    nn.Dropout(dropout),
                    nn.Linear(hidden_dim, 1),
                    nn.Sigmoid(),
                )
                for _ in range(num_horizons)
            ]
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Predict risk scores for multiple horizons.

        Returns:
            predictions: [num_horizons, num_nodes]
        """
        predictions = []
        for predictor in self.horizon_predictors:
            pred = predictor(x).squeeze(-1)
            predictions.append(pred)

        return torch.stack(predictions, dim=0)


# =============================================================================
# PyG GAT Model Implementation
# =============================================================================


class PyGGATModel(BaseSituationAwarenessModel):
    """
    PyTorch Geometric GAT implementation of SituationAwarenessModel.

    Features:
    - Multi-head graph attention networks
    - Residual connections for deep architectures
    - Layer normalization for training stability
    - Attention-based explainability
    - Multi-horizon forecasting
    """

    def __init__(
        self,
        input_dim: int = 10,
        hidden_dim: int = 64,
        num_layers: int = 3,
        num_heads: int = 4,
        dropout: float = 0.1,
        forecast_horizons: Optional[List[int]] = None,
        device: str = "cpu",
    ):
        if not TORCH_GEOMETRIC_AVAILABLE:
            raise ImportError(
                "torch_geometric not installed. " "Install with: pip install torch-geometric"
            )

        super().__init__(
            name="pyg_gat",
            hidden_dim=hidden_dim,
            supports_attention=True,
            supports_training=True,
            is_mock=False,
        )

        self.input_dim = input_dim
        self.num_layers = num_layers
        self.num_heads = num_heads
        self.dropout = dropout
        self.forecast_horizons = forecast_horizons or [5, 15, 60]
        self.device = torch.device(device)

        # Build model
        self.encoder = GATEncoder(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            num_layers=num_layers,
            num_heads=num_heads,
            dropout=dropout,
        ).to(self.device)

        self.risk_predictor = RiskPredictor(
            hidden_dim=hidden_dim,
            dropout=dropout,
        ).to(self.device)

        self.forecast_head = TemporalForecastHead(
            hidden_dim=hidden_dim,
            num_horizons=len(self.forecast_horizons),
            dropout=dropout,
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
        """Encode graph to node embeddings using GAT."""
        self.encoder.eval()

        # Convert to tensors
        x = torch.from_numpy(node_features).float().to(self.device)
        edge_idx = torch.from_numpy(edge_index).long().to(self.device)

        # Forward pass
        embeddings_tensor, attention_weights_list = self.encoder(
            x, edge_idx, return_attention=return_attention
        )

        # Convert to numpy
        embeddings_np = embeddings_tensor.cpu().numpy()

        # Build result objects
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

        # Convert to tensor
        x = torch.from_numpy(embeddings.embeddings).float().to(self.device)

        # Predict risk
        risk_tensor = self.risk_predictor(x)
        risk_np = risk_tensor.cpu().numpy()

        return RiskScores(
            scores=risk_np,
            metadata={
                "model": self.name,
                "predictor": "mlp",
            },
        )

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
        self.forecast_head.eval()

        # Encode current state
        x = torch.from_numpy(node_features).float().to(self.device)
        edge_idx = torch.from_numpy(edge_index).long().to(self.device)

        embeddings_tensor, _ = self.encoder(x, edge_idx, return_attention=False)

        # Forecast
        predictions_tensor = self.forecast_head(embeddings_tensor)
        predictions_np = predictions_tensor.cpu().numpy()

        return Trajectories(
            predictions=predictions_np,
            horizons=self.forecast_horizons,
            metadata={
                "model": self.name,
                "requested_horizons": horizons,
                "available_horizons": self.forecast_horizons,
            },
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
                "forecast_horizons": self.forecast_horizons,
                "device": str(self.device),
                "num_parameters": sum(p.numel() for p in self.encoder.parameters()),
            }
        )
        return config
