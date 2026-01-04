"""
Link prediction model for topology graph.

Predicts the probability that an edge exists between two nodes
based on their learned embeddings from the GNN.
"""

from typing import Optional

import torch
import torch.nn as nn
from torch_geometric.data import Data

from .gnn import GridTopologyGNN


class LinkPredictor(nn.Module):
    """
    Link prediction model using node embeddings from GNN.

    Architecture:
    - GNN encoder for node embeddings
    - MLP decoder for link prediction
    - Supports various edge scoring functions

    Args:
        gnn: Pre-trained or trainable GridTopologyGNN
        hidden_dim: Hidden dimension for MLP decoder (default: 256)
        dropout: Dropout rate (default: 0.1)
        scoring_method: Method for computing edge scores
            - 'mlp': Concatenate embeddings and pass through MLP
            - 'dot': Dot product of embeddings
            - 'bilinear': Bilinear scoring
    """

    def __init__(
        self,
        gnn: GridTopologyGNN,
        hidden_dim: int = 256,
        dropout: float = 0.1,
        scoring_method: str = "mlp",
    ):
        super().__init__()

        self.gnn = gnn
        self.scoring_method = scoring_method
        embed_dim = gnn.config.get("embedding_dim", 128)

        if scoring_method == "mlp":
            # MLP-based edge scoring
            self.predictor = nn.Sequential(
                nn.Linear(embed_dim * 2, hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.Linear(hidden_dim // 2, 1),
            )
        elif scoring_method == "bilinear":
            # Bilinear scoring
            self.bilinear = nn.Bilinear(embed_dim, embed_dim, 1)
        elif scoring_method == "dot":
            # Simple dot product - no learnable parameters
            pass
        else:
            raise ValueError(f"Unknown scoring method: {scoring_method}")

        # Edge type prediction head (optional)
        self.edge_type_head = nn.Sequential(
            nn.Linear(embed_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 5),  # 5 edge types
        )

        self._init_weights()

    def _init_weights(self) -> None:
        """Initialize model weights."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def encode(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        node_types: torch.Tensor,
    ) -> torch.Tensor:
        """
        Encode nodes using the GNN.

        Args:
            x: Node features [num_nodes, feature_dim]
            edge_index: Edge indices [2, num_edges]
            node_types: Node type indices [num_nodes]

        Returns:
            Node embeddings [num_nodes, embedding_dim]
        """
        result = self.gnn(x, edge_index, node_types)
        return result["node_embeddings"]

    def decode(
        self,
        embeddings: torch.Tensor,
        edge_pairs: torch.Tensor,
    ) -> torch.Tensor:
        """
        Decode edge probabilities from node embeddings.

        Args:
            embeddings: Node embeddings [num_nodes, embedding_dim]
            edge_pairs: Node pairs to predict [2, num_pairs]

        Returns:
            Edge probabilities [num_pairs]
        """
        src_embed = embeddings[edge_pairs[0]]
        dst_embed = embeddings[edge_pairs[1]]

        if self.scoring_method == "mlp":
            # Concatenate and pass through MLP
            pair_embed = torch.cat([src_embed, dst_embed], dim=-1)
            logits = self.predictor(pair_embed).squeeze(-1)
        elif self.scoring_method == "bilinear":
            # Bilinear scoring
            logits = self.bilinear(src_embed, dst_embed).squeeze(-1)
        elif self.scoring_method == "dot":
            # Dot product scoring
            logits = (src_embed * dst_embed).sum(dim=-1)
        else:
            raise ValueError(f"Unknown scoring method: {self.scoring_method}")

        return logits

    def forward(
        self,
        data: Data,
        edge_pairs: torch.Tensor,
    ) -> torch.Tensor:
        """
        Predict link probabilities between node pairs.

        Args:
            data: PyG Data object with graph information
            edge_pairs: Node pairs to predict [2, num_pairs]

        Returns:
            Link probabilities [num_pairs]
        """
        embeddings = self.encode(
            data.x,
            data.edge_index,
            data.node_types,
        )
        logits = self.decode(embeddings, edge_pairs)
        return torch.sigmoid(logits)

    def predict_edge_type(
        self,
        data: Data,
        edge_pairs: torch.Tensor,
    ) -> torch.Tensor:
        """
        Predict edge types for node pairs.

        Args:
            data: PyG Data object
            edge_pairs: Node pairs [2, num_pairs]

        Returns:
            Edge type logits [num_pairs, num_edge_types]
        """
        embeddings = self.encode(
            data.x,
            data.edge_index,
            data.node_types,
        )

        src_embed = embeddings[edge_pairs[0]]
        dst_embed = embeddings[edge_pairs[1]]
        pair_embed = torch.cat([src_embed, dst_embed], dim=-1)

        return self.edge_type_head(pair_embed)

    def predict_with_confidence(
        self,
        data: Data,
        edge_pairs: torch.Tensor,
    ) -> dict[str, torch.Tensor]:
        """
        Predict links with confidence scores.

        Args:
            data: PyG Data object
            edge_pairs: Node pairs [2, num_pairs]

        Returns:
            Dictionary with probabilities and confidence scores
        """
        embeddings = self.encode(
            data.x,
            data.edge_index,
            data.node_types,
        )
        logits = self.decode(embeddings, edge_pairs)
        probs = torch.sigmoid(logits)

        # Confidence based on distance from decision boundary (0.5)
        confidence = torch.abs(probs - 0.5) * 2

        return {
            "probabilities": probs,
            "predictions": probs > 0.5,
            "confidence": confidence,
            "logits": logits,
        }

    def get_negative_samples(
        self,
        edge_index: torch.Tensor,
        num_nodes: int,
        num_neg_samples: Optional[int] = None,
    ) -> torch.Tensor:
        """
        Generate negative samples for training.

        Args:
            edge_index: Existing edges [2, num_edges]
            num_nodes: Total number of nodes
            num_neg_samples: Number of negative samples (default: same as edges)

        Returns:
            Negative edge pairs [2, num_neg_samples]
        """
        num_edges = edge_index.size(1)
        if num_neg_samples is None:
            num_neg_samples = num_edges

        # Create set of existing edges for fast lookup
        edge_set = set()
        for i in range(num_edges):
            src, dst = edge_index[0, i].item(), edge_index[1, i].item()
            edge_set.add((src, dst))
            edge_set.add((dst, src))  # Undirected graph

        # Sample negative edges
        neg_edges = []
        while len(neg_edges) < num_neg_samples:
            src = torch.randint(0, num_nodes, (1,)).item()
            dst = torch.randint(0, num_nodes, (1,)).item()
            if src != dst and (src, dst) not in edge_set:
                neg_edges.append([src, dst])

        return torch.tensor(neg_edges, dtype=torch.long).t()

    def compute_loss(
        self,
        data: Data,
        pos_edge_index: torch.Tensor,
        neg_edge_index: torch.Tensor,
    ) -> torch.Tensor:
        """
        Compute binary cross-entropy loss for link prediction.

        Args:
            data: PyG Data object
            pos_edge_index: Positive (existing) edges [2, num_pos]
            neg_edge_index: Negative (non-existing) edges [2, num_neg]

        Returns:
            BCE loss
        """
        embeddings = self.encode(
            data.x,
            data.edge_index,
            data.node_types,
        )

        pos_logits = self.decode(embeddings, pos_edge_index)
        neg_logits = self.decode(embeddings, neg_edge_index)

        pos_loss = F.binary_cross_entropy_with_logits(
            pos_logits, torch.ones_like(pos_logits)
        )
        neg_loss = F.binary_cross_entropy_with_logits(
            neg_logits, torch.zeros_like(neg_logits)
        )

        return (pos_loss + neg_loss) / 2


# Import F for loss computation
import torch.nn.functional as F
