"""
Grid Topology Graph Neural Network implementation.

Uses Graph Attention Networks (GAT) with:
- Node type embeddings
- Multi-head attention (8 heads)
- Batch normalization
- Residual connections
- Graph-level pooling

Performance targets:
- Accuracy > 0.95
- P99 latency < 50ms
- Throughput > 100 graphs/second
"""

from typing import Any, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data
from torch_geometric.nn import (GATConv, global_add_pool, global_max_pool,
                                global_mean_pool)


class GridTopologyGNN(nn.Module):
    """
    Graph Neural Network for power grid topology embedding.

    Architecture:
    - Node type embedding layer (num_types -> embed_dim)
    - Input projection layer (features + type_embed -> hidden)
    - Multi-head GAT layers with batch normalization and residual connections
    - Output projection to embedding space

    Args:
        config: Configuration dictionary with model hyperparameters
            - node_feature_dim: Input node feature dimension (default: 64)
            - hidden_dim: Hidden layer dimension (default: 256)
            - embedding_dim: Output embedding dimension (default: 128)
            - num_attention_heads: Number of GAT attention heads (default: 8)
            - num_layers: Number of GNN layers (default: 6)
            - dropout: Dropout rate (default: 0.1)
            - num_node_types: Number of node types (default: 10)
            - node_type_embed_dim: Node type embedding dimension (default: 32)
    """

    def __init__(self, config: dict[str, Any]):
        super().__init__()

        self.config = config
        in_channels = config.get("node_feature_dim", 64)
        hidden_channels = config.get("hidden_dim", 256)
        out_channels = config.get("embedding_dim", 128)
        num_heads = config.get("num_attention_heads", 8)
        num_layers = config.get("num_layers", 6)
        dropout = config.get("dropout", 0.1)
        num_node_types = config.get("num_node_types", 10)
        node_type_embed_dim = config.get("node_type_embed_dim", 32)

        # Store dimensions for later use
        self.hidden_channels = hidden_channels
        self.out_channels = out_channels
        self.num_layers = num_layers

        # Node type embedding
        self.node_type_embedding = nn.Embedding(
            num_embeddings=num_node_types,
            embedding_dim=node_type_embed_dim,
        )

        # Input projection: features + type_embed -> hidden
        total_in_dim = in_channels + node_type_embed_dim
        self.input_projection = nn.Sequential(
            nn.Linear(total_in_dim, hidden_channels),
            nn.LayerNorm(hidden_channels),
            nn.ReLU(),
            nn.Dropout(dropout),
        )

        # GAT layers with batch normalization
        self.gat_layers = nn.ModuleList()
        self.batch_norms = nn.ModuleList()
        self.layer_norms = nn.ModuleList()

        for i in range(num_layers):
            # Multi-head attention for all except last layer
            heads = num_heads if i < num_layers - 1 else 1
            concat = i < num_layers - 1

            # Input dimension depends on previous layer
            if i == 0:
                in_dim = hidden_channels
            elif concat:
                in_dim = hidden_channels * num_heads
            else:
                in_dim = hidden_channels

            self.gat_layers.append(
                GATConv(
                    in_channels=in_dim,
                    out_channels=hidden_channels,
                    heads=heads,
                    dropout=dropout,
                    concat=concat,
                    add_self_loops=True,
                    edge_dim=None,  # Edge features handled separately if needed
                )
            )

            out_dim = hidden_channels * heads if concat else hidden_channels
            self.batch_norms.append(nn.BatchNorm1d(out_dim))
            self.layer_norms.append(nn.LayerNorm(out_dim))

        # Dimension matching for residual connections
        self.residual_projections = nn.ModuleList()
        for i in range(num_layers):
            if i == 0:
                in_dim = hidden_channels
            elif i < num_layers - 1:
                in_dim = hidden_channels * num_heads
            else:
                in_dim = hidden_channels

            out_dim = hidden_channels * num_heads if i < num_layers - 1 else hidden_channels

            if in_dim != out_dim:
                self.residual_projections.append(nn.Linear(in_dim, out_dim))
            else:
                self.residual_projections.append(nn.Identity())

        # Output projection to embedding space
        self.output_projection = nn.Sequential(
            nn.Linear(hidden_channels, hidden_channels),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_channels, out_channels),
        )

        self.dropout = nn.Dropout(dropout)

        # Initialize weights
        self._init_weights()

    def _init_weights(self) -> None:
        """Initialize model weights."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.Embedding):
                nn.init.normal_(module.weight, mean=0, std=0.02)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        node_types: torch.Tensor,
        edge_attr: torch.Tensor | None = None,
        batch: torch.Tensor | None = None,
    ) -> dict[str, torch.Tensor]:
        """
        Forward pass of the GNN.

        Args:
            x: Node features [num_nodes, node_feature_dim]
            edge_index: Edge indices [2, num_edges]
            node_types: Node type indices [num_nodes]
            edge_attr: Optional edge attributes [num_edges, edge_attr_dim]
            batch: Optional batch indices for graph-level pooling [num_nodes]

        Returns:
            Dictionary containing:
                - node_embeddings: Node-level embeddings [num_nodes, embedding_dim]
                - graph_embedding: Graph-level embedding [batch_size, embedding_dim] (if batch provided)
                - attention_weights: Attention weights from last GAT layer (optional)
        """
        # Get node type embeddings
        type_embed = self.node_type_embedding(node_types)

        # Concatenate node features and type embeddings
        x = torch.cat([x, type_embed], dim=-1)

        # Input projection
        x = self.input_projection(x)

        # Store attention weights for interpretability
        attention_weights = None

        # GAT layers with residual connections
        for i, (gat, bn, ln, res_proj) in enumerate(
            zip(
                self.gat_layers,
                self.batch_norms,
                self.layer_norms,
                self.residual_projections,
            )
        ):
            # Residual connection
            x_res = res_proj(x)

            # GAT forward
            if i == self.num_layers - 1:
                # Last layer: return attention weights
                x, (edge_index_out, attn_weights) = gat(
                    x, edge_index, return_attention_weights=True
                )
                attention_weights = attn_weights
            else:
                x = gat(x, edge_index)

            # Batch normalization
            x = bn(x)

            # Activation
            x = F.elu(x)

            # Dropout
            x = self.dropout(x)

            # Layer normalization
            x = ln(x)

            # Residual connection
            x = x + x_res

        # Output projection to embedding space
        node_embeddings = self.output_projection(x)

        result = {
            "node_embeddings": node_embeddings,
        }

        # Graph-level embedding via pooling (if batch info provided)
        if batch is not None:
            # Combine multiple pooling strategies for richer graph representation
            mean_pool = global_mean_pool(node_embeddings, batch)
            max_pool = global_max_pool(node_embeddings, batch)
            add_pool = global_add_pool(node_embeddings, batch)

            # Combine pools
            graph_embedding = (mean_pool + max_pool) / 2  # Average of mean and max
            result["graph_embedding"] = graph_embedding
            result["graph_embedding_mean"] = mean_pool
            result["graph_embedding_max"] = max_pool
            result["graph_embedding_sum"] = add_pool

        # Include attention weights for interpretability
        if attention_weights is not None:
            result["attention_weights"] = attention_weights

        return result

    def get_node_embeddings(self, data: Data) -> torch.Tensor:
        """
        Convenience method to get node embeddings from a PyG Data object.

        Args:
            data: PyTorch Geometric Data object with x, edge_index, and node_types

        Returns:
            Node embeddings tensor [num_nodes, embedding_dim]
        """
        result = self.forward(
            x=data.x,
            edge_index=data.edge_index,
            node_types=data.node_types,
            edge_attr=getattr(data, "edge_attr", None),
            batch=getattr(data, "batch", None),
        )
        return result["node_embeddings"]

    def get_graph_embedding(self, data: Data) -> torch.Tensor:
        """
        Get graph-level embedding from a PyG Data object.

        Args:
            data: PyTorch Geometric Data object

        Returns:
            Graph embedding tensor [1, embedding_dim] or [batch_size, embedding_dim]
        """
        batch = getattr(data, "batch", None)
        if batch is None:
            # Single graph - create batch tensor
            batch = torch.zeros(data.x.size(0), dtype=torch.long, device=data.x.device)

        result = self.forward(
            x=data.x,
            edge_index=data.edge_index,
            node_types=data.node_types,
            edge_attr=getattr(data, "edge_attr", None),
            batch=batch,
        )
        return result["graph_embedding"]

    @property
    def embedding_dim(self) -> int:
        """Return the embedding dimension."""
        return self.out_channels

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
