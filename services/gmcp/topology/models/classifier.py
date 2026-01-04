"""
Topology node classification model.

Classifies nodes based on their learned embeddings from the GNN.
"""

from typing import Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data

from .gnn import GridTopologyGNN


class TopologyClassifier(nn.Module):
    """
    Node classification model using GNN embeddings.

    Can be used for:
    - Classifying node types
    - Detecting anomalous nodes
    - Identifying critical equipment
    - Predicting operational status

    Args:
        gnn: Pre-trained or trainable GridTopologyGNN
        num_classes: Number of classification classes
        hidden_dim: Hidden dimension for classifier MLP (default: 256)
        dropout: Dropout rate (default: 0.1)
    """

    def __init__(
        self,
        gnn: GridTopologyGNN,
        num_classes: int,
        hidden_dim: int = 256,
        dropout: float = 0.1,
    ):
        super().__init__()

        self.gnn = gnn
        self.num_classes = num_classes
        embed_dim = gnn.config.get("embedding_dim", 128)

        # Classification head
        self.classifier = nn.Sequential(
            nn.Linear(embed_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, num_classes),
        )

        # Attention weights for feature importance
        self.attention = nn.Sequential(
            nn.Linear(embed_dim, embed_dim // 4),
            nn.Tanh(),
            nn.Linear(embed_dim // 4, 1),
        )

        self._init_weights()

    def _init_weights(self) -> None:
        """Initialize model weights."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def forward(self, data: Data) -> torch.Tensor:
        """
        Forward pass for node classification.

        Args:
            data: PyG Data object with x, edge_index, and node_types

        Returns:
            Classification logits [num_nodes, num_classes]
        """
        embeddings = self.gnn(
            data.x,
            data.edge_index,
            data.node_types,
        )["node_embeddings"]

        logits = self.classifier(embeddings)
        return logits

    def predict(self, data: Data) -> torch.Tensor:
        """
        Predict class labels.

        Args:
            data: PyG Data object

        Returns:
            Predicted class labels [num_nodes]
        """
        logits = self.forward(data)
        return torch.argmax(logits, dim=-1)

    def predict_proba(self, data: Data) -> torch.Tensor:
        """
        Predict class probabilities.

        Args:
            data: PyG Data object

        Returns:
            Class probabilities [num_nodes, num_classes]
        """
        logits = self.forward(data)
        return F.softmax(logits, dim=-1)

    def predict_with_attention(
        self,
        data: Data,
    ) -> dict[str, torch.Tensor]:
        """
        Predict with attention weights for interpretability.

        Args:
            data: PyG Data object

        Returns:
            Dictionary with predictions and attention weights
        """
        embeddings = self.gnn(
            data.x,
            data.edge_index,
            data.node_types,
        )["node_embeddings"]

        # Compute attention weights
        attention_weights = self.attention(embeddings)
        attention_weights = F.softmax(attention_weights, dim=0)

        logits = self.classifier(embeddings)
        probs = F.softmax(logits, dim=-1)

        return {
            "logits": logits,
            "probabilities": probs,
            "predictions": torch.argmax(logits, dim=-1),
            "attention_weights": attention_weights.squeeze(-1),
        }

    def compute_loss(
        self,
        data: Data,
        labels: torch.Tensor,
        class_weights: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        Compute cross-entropy loss.

        Args:
            data: PyG Data object
            labels: Ground truth labels [num_nodes]
            class_weights: Optional class weights for imbalanced data

        Returns:
            Cross-entropy loss
        """
        logits = self.forward(data)
        return F.cross_entropy(logits, labels, weight=class_weights)

    def compute_metrics(
        self,
        data: Data,
        labels: torch.Tensor,
    ) -> dict[str, float]:
        """
        Compute classification metrics.

        Args:
            data: PyG Data object
            labels: Ground truth labels

        Returns:
            Dictionary of metrics (accuracy, precision, recall, f1)
        """
        with torch.no_grad():
            preds = self.predict(data)

            accuracy = (preds == labels).float().mean().item()

            # Per-class metrics
            metrics = {"accuracy": accuracy}

            for c in range(self.num_classes):
                class_mask = labels == c
                pred_mask = preds == c

                tp = ((preds == c) & (labels == c)).sum().float()
                fp = ((preds == c) & (labels != c)).sum().float()
                fn = ((preds != c) & (labels == c)).sum().float()

                precision = tp / (tp + fp + 1e-8)
                recall = tp / (tp + fn + 1e-8)
                f1 = 2 * precision * recall / (precision + recall + 1e-8)

                metrics[f"class_{c}_precision"] = precision.item()
                metrics[f"class_{c}_recall"] = recall.item()
                metrics[f"class_{c}_f1"] = f1.item()

            return metrics


class AnomalyDetector(nn.Module):
    """
    Anomaly detection model using reconstruction error.

    Detects anomalous nodes based on their deviation from
    expected embedding patterns.

    Args:
        gnn: Pre-trained GridTopologyGNN
        hidden_dim: Hidden dimension for autoencoder
        threshold: Anomaly detection threshold
    """

    def __init__(
        self,
        gnn: GridTopologyGNN,
        hidden_dim: int = 256,
        threshold: float = 0.5,
    ):
        super().__init__()

        self.gnn = gnn
        self.threshold = threshold
        embed_dim = gnn.config.get("embedding_dim", 128)

        # Autoencoder for reconstruction
        self.encoder = nn.Sequential(
            nn.Linear(embed_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
        )

        self.decoder = nn.Sequential(
            nn.Linear(hidden_dim // 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, embed_dim),
        )

    def forward(self, data: Data) -> dict[str, torch.Tensor]:
        """
        Compute reconstruction error for each node.

        Args:
            data: PyG Data object

        Returns:
            Dictionary with reconstruction errors and anomaly predictions
        """
        with torch.no_grad():
            embeddings = self.gnn(
                data.x,
                data.edge_index,
                data.node_types,
            )["node_embeddings"]

        # Encode and decode
        encoded = self.encoder(embeddings)
        decoded = self.decoder(encoded)

        # Compute reconstruction error
        reconstruction_error = F.mse_loss(decoded, embeddings, reduction="none")
        reconstruction_error = reconstruction_error.mean(dim=-1)

        # Detect anomalies
        is_anomaly = reconstruction_error > self.threshold

        return {
            "reconstruction_error": reconstruction_error,
            "is_anomaly": is_anomaly,
            "anomaly_scores": reconstruction_error / self.threshold,
        }

    def fit_threshold(
        self,
        data: Data,
        percentile: float = 95.0,
    ) -> float:
        """
        Fit anomaly threshold based on reconstruction errors.

        Args:
            data: Training data
            percentile: Percentile for threshold (default: 95%)

        Returns:
            Fitted threshold
        """
        with torch.no_grad():
            embeddings = self.gnn(
                data.x,
                data.edge_index,
                data.node_types,
            )["node_embeddings"]

            encoded = self.encoder(embeddings)
            decoded = self.decoder(encoded)

            reconstruction_error = F.mse_loss(decoded, embeddings, reduction="none")
            reconstruction_error = reconstruction_error.mean(dim=-1)

            self.threshold = torch.quantile(reconstruction_error, percentile / 100).item()

        return self.threshold
