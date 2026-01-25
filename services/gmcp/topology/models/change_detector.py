"""
Topology change detection model.

Detects structural changes in topology over time using:
- LSTM-based temporal encoding
- Graph embedding comparison
- Change point detection
"""

from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data

from .gnn import GridTopologyGNN


class TopologyChangeDetector(nn.Module):
    """
    Temporal topology change detection using LSTM.

    Architecture:
    - GNN encoder for each time step
    - Bidirectional LSTM for temporal modeling
    - Change detection head
    - Change type classification head

    Args:
        gnn: GridTopologyGNN for graph encoding
        config: Configuration dictionary
            - embedding_dim: Embedding dimension from GNN
            - lstm_hidden_dim: LSTM hidden dimension (default: same as embedding_dim)
            - lstm_num_layers: Number of LSTM layers (default: 2)
            - num_change_types: Number of change types to classify (default: 5)
            - dropout: Dropout rate (default: 0.1)
    """

    def __init__(self, gnn: GridTopologyGNN, config: dict):
        super().__init__()

        self.gnn = gnn
        self.config = config

        embed_dim = gnn.config.get("embedding_dim", 128)
        lstm_hidden_dim = config.get("lstm_hidden_dim", embed_dim)
        lstm_num_layers = config.get("lstm_num_layers", 2)
        num_change_types = config.get("num_change_types", 5)
        dropout = config.get("dropout", 0.1)

        # Bidirectional LSTM for temporal modeling
        self.temporal_encoder = nn.LSTM(
            input_size=embed_dim,
            hidden_size=lstm_hidden_dim,
            num_layers=lstm_num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if lstm_num_layers > 1 else 0,
        )

        # Temporal attention
        self.temporal_attention = nn.Sequential(
            nn.Linear(lstm_hidden_dim * 2, lstm_hidden_dim),
            nn.Tanh(),
            nn.Linear(lstm_hidden_dim, 1),
        )

        # Change detection head (binary: change/no-change)
        self.change_detector = nn.Sequential(
            nn.Linear(lstm_hidden_dim * 2, lstm_hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(lstm_hidden_dim, 2),  # [no_change, change]
        )

        # Change type classification head
        self.change_classifier = nn.Sequential(
            nn.Linear(lstm_hidden_dim * 2, lstm_hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(lstm_hidden_dim, num_change_types),
        )

        # Change magnitude regression head
        self.magnitude_regressor = nn.Sequential(
            nn.Linear(lstm_hidden_dim * 2, lstm_hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(lstm_hidden_dim // 2, 1),
            nn.Sigmoid(),  # Normalize to [0, 1]
        )

        self._init_weights()

    def _init_weights(self) -> None:
        """Initialize model weights."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.LSTM):
                for name, param in module.named_parameters():
                    if "weight" in name:
                        nn.init.orthogonal_(param)
                    elif "bias" in name:
                        nn.init.zeros_(param)

    def encode_graph_sequence(
        self,
        graph_sequence: list[Data],
    ) -> torch.Tensor:
        """
        Encode a sequence of graphs into graph embeddings.

        Args:
            graph_sequence: List of PyG Data objects (time-ordered)

        Returns:
            Graph embeddings [1, seq_len, embedding_dim]
        """
        device = next(self.parameters()).device
        graph_embeddings = []

        for graph in graph_sequence:
            # Move graph to device
            graph = graph.to(device)

            # Create batch tensor if not present
            if not hasattr(graph, "batch") or graph.batch is None:
                batch = torch.zeros(
                    graph.x.size(0),
                    dtype=torch.long,
                    device=device,
                )
            else:
                batch = graph.batch

            result = self.gnn(
                graph.x,
                graph.edge_index,
                graph.node_types,
                batch=batch,
            )
            graph_embeddings.append(result["graph_embedding"])

        # Stack into sequence [1, seq_len, embed_dim]
        sequence = torch.stack(graph_embeddings, dim=1)
        return sequence

    def forward(
        self,
        graph_sequence: list[Data],
    ) -> dict[str, torch.Tensor]:
        """
        Detect changes in a graph sequence.

        Args:
            graph_sequence: List of PyG Data objects (time-ordered)

        Returns:
            Dictionary containing:
                - change_logits: Binary change detection logits [1, seq_len, 2]
                - change_type_logits: Change type classification logits [1, seq_len, num_types]
                - change_magnitude: Change magnitude scores [1, seq_len, 1]
                - temporal_embeddings: LSTM hidden states [1, seq_len, hidden*2]
                - attention_weights: Temporal attention weights [1, seq_len, 1]
        """
        # Encode graph sequence
        sequence = self.encode_graph_sequence(graph_sequence)

        # Temporal encoding with LSTM
        temporal_out, (hidden, cell) = self.temporal_encoder(sequence)

        # Temporal attention
        attention_weights = self.temporal_attention(temporal_out)
        attention_weights = F.softmax(attention_weights, dim=1)

        # Change detection (per time step)
        change_logits = self.change_detector(temporal_out)

        # Change type classification
        change_type_logits = self.change_classifier(temporal_out)

        # Change magnitude
        change_magnitude = self.magnitude_regressor(temporal_out)

        return {
            "change_logits": change_logits,
            "change_type_logits": change_type_logits,
            "change_magnitude": change_magnitude,
            "temporal_embeddings": temporal_out,
            "attention_weights": attention_weights,
        }

    def predict_changes(
        self,
        graph_sequence: list[Data],
        threshold: float = 0.5,
    ) -> dict[str, torch.Tensor]:
        """
        Predict change points in a graph sequence.

        Args:
            graph_sequence: List of PyG Data objects
            threshold: Probability threshold for change detection

        Returns:
            Dictionary with predictions and probabilities
        """
        with torch.no_grad():
            result = self.forward(graph_sequence)

            change_probs = F.softmax(result["change_logits"], dim=-1)
            change_predictions = change_probs[:, :, 1] > threshold

            change_types = torch.argmax(result["change_type_logits"], dim=-1)

        return {
            "change_detected": change_predictions,
            "change_probability": change_probs[:, :, 1],
            "change_type": change_types,
            "change_magnitude": result["change_magnitude"].squeeze(-1),
        }

    def detect_change_points(
        self,
        graph_sequence: list[Data],
        min_change_prob: float = 0.7,
    ) -> list[dict]:
        """
        Detect significant change points in the sequence.

        Args:
            graph_sequence: List of PyG Data objects
            min_change_prob: Minimum probability to consider as change

        Returns:
            List of detected change points with metadata
        """
        predictions = self.predict_changes(graph_sequence, threshold=min_change_prob)

        change_points = []
        change_probs = predictions["change_probability"].squeeze(0)
        change_types = predictions["change_type"].squeeze(0)
        magnitudes = predictions["change_magnitude"].squeeze(0)

        for i in range(len(graph_sequence)):
            prob = change_probs[i].item()
            if prob >= min_change_prob:
                change_points.append(
                    {
                        "time_index": i,
                        "probability": prob,
                        "change_type": int(change_types[i].item()),
                        "magnitude": magnitudes[i].item(),
                    }
                )

        return change_points

    def compute_loss(
        self,
        graph_sequence: list[Data],
        change_labels: torch.Tensor,
        change_type_labels: Optional[torch.Tensor] = None,
    ) -> dict[str, torch.Tensor]:
        """
        Compute training losses.

        Args:
            graph_sequence: List of PyG Data objects
            change_labels: Binary change labels [batch, seq_len]
            change_type_labels: Optional change type labels [batch, seq_len]

        Returns:
            Dictionary with individual and total losses
        """
        result = self.forward(graph_sequence)

        # Binary change detection loss
        change_logits = result["change_logits"].view(-1, 2)
        change_targets = change_labels.view(-1).long()
        change_loss = F.cross_entropy(change_logits, change_targets)

        losses = {"change_loss": change_loss}

        # Change type classification loss (if labels provided)
        if change_type_labels is not None:
            # Only compute for positions where change occurred
            change_mask = change_labels.view(-1) == 1
            if change_mask.any():
                type_logits = result["change_type_logits"].view(
                    -1, result["change_type_logits"].size(-1)
                )
                type_targets = change_type_labels.view(-1).long()
                type_loss = F.cross_entropy(
                    type_logits[change_mask],
                    type_targets[change_mask],
                )
                losses["type_loss"] = type_loss
            else:
                losses["type_loss"] = torch.tensor(0.0, device=change_loss.device)

        # Total loss
        losses["total_loss"] = sum(losses.values())

        return losses


class DifferentialChangeDetector(nn.Module):
    """
    Change detector using differential graph embeddings.

    Compares consecutive graph embeddings to detect changes.
    More efficient for streaming scenarios.

    Args:
        gnn: GridTopologyGNN for graph encoding
        hidden_dim: Hidden dimension for comparison network
    """

    def __init__(
        self,
        gnn: GridTopologyGNN,
        hidden_dim: int = 256,
    ):
        super().__init__()

        self.gnn = gnn
        embed_dim = gnn.config.get("embedding_dim", 128)

        # Comparison network
        self.comparator = nn.Sequential(
            nn.Linear(embed_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 2),  # [no_change, change]
        )

    def compare_graphs(
        self,
        graph_before: Data,
        graph_after: Data,
    ) -> dict[str, torch.Tensor]:
        """
        Compare two graphs to detect changes.

        Args:
            graph_before: Graph at time t
            graph_after: Graph at time t+1

        Returns:
            Change detection results
        """
        device = next(self.parameters()).device

        # Encode both graphs
        for graph in [graph_before, graph_after]:
            graph = graph.to(device)
            if not hasattr(graph, "batch") or graph.batch is None:
                graph.batch = torch.zeros(
                    graph.x.size(0),
                    dtype=torch.long,
                    device=device,
                )

        embed_before = self.gnn.get_graph_embedding(graph_before)
        embed_after = self.gnn.get_graph_embedding(graph_after)

        # Concatenate and compare
        combined = torch.cat([embed_before, embed_after], dim=-1)
        change_logits = self.comparator(combined)
        change_probs = F.softmax(change_logits, dim=-1)

        # Compute embedding difference
        diff = embed_after - embed_before
        magnitude = torch.norm(diff, dim=-1)

        return {
            "change_logits": change_logits,
            "change_probability": change_probs[:, 1],
            "embedding_difference": diff,
            "change_magnitude": magnitude,
        }
