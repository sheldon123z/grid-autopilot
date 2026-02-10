"""
Anomaly detection models for time-series data.

Implements multiple anomaly detection strategies:
- Statistical methods (Z-score, IQR)
- Reconstruction-based (Autoencoder)
- Transformer-based (using temporal embeddings)
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class AnomalyType(str, Enum):
    """Types of anomalies detected."""

    POINT = "point"  # Single point anomaly
    COLLECTIVE = "collective"  # Group of anomalous points
    CONTEXTUAL = "contextual"  # Anomalous in context
    NONE = "none"


@dataclass
class AnomalyResult:
    """Result of anomaly detection."""

    is_anomaly: bool
    anomaly_type: AnomalyType
    anomaly_score: float
    threshold: float
    confidence: float
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "is_anomaly": self.is_anomaly,
            "anomaly_type": self.anomaly_type.value,
            "anomaly_score": self.anomaly_score,
            "threshold": self.threshold,
            "confidence": self.confidence,
            "explanation": self.explanation,
        }


class VariationalEncoder(nn.Module):
    """Variational encoder for VAE-based anomaly detection."""

    def __init__(self, input_dim: int, hidden_dim: int, latent_dim: int):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
        )
        self.fc_mu = nn.Linear(hidden_dim // 2, latent_dim)
        self.fc_var = nn.Linear(hidden_dim // 2, latent_dim)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder(x)
        return self.fc_mu(h), self.fc_var(h)


class VariationalDecoder(nn.Module):
    """Variational decoder for VAE-based anomaly detection."""

    def __init__(self, latent_dim: int, hidden_dim: int, output_dim: int):
        super().__init__()
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, output_dim),
        )

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        return self.decoder(z)


class TimeSeriesVAE(nn.Module):
    """
    Variational Autoencoder for time-series anomaly detection.

    Detects anomalies based on reconstruction error.
    """

    def __init__(
        self,
        input_dim: int = 64,
        hidden_dim: int = 128,
        latent_dim: int = 32,
        seq_length: int = 100,
    ):
        super().__init__()
        self.input_dim = input_dim
        self.seq_length = seq_length
        flat_dim = input_dim * seq_length

        self.encoder = VariationalEncoder(flat_dim, hidden_dim, latent_dim)
        self.decoder = VariationalDecoder(latent_dim, hidden_dim, flat_dim)

    def reparameterize(self, mu: torch.Tensor, log_var: torch.Tensor) -> torch.Tensor:
        """Reparameterization trick for VAE."""
        std = torch.exp(0.5 * log_var)
        eps = torch.randn_like(std)
        return mu + eps * std

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass.

        Args:
            x: [batch_size, seq_length, input_dim]

        Returns:
            Tuple of (reconstruction, mu, log_var)
        """
        batch_size = x.size(0)
        x_flat = x.view(batch_size, -1)

        mu, log_var = self.encoder(x_flat)
        z = self.reparameterize(mu, log_var)
        recon = self.decoder(z)

        return recon.view(batch_size, self.seq_length, self.input_dim), mu, log_var

    def compute_anomaly_score(self, x: torch.Tensor) -> torch.Tensor:
        """
        Compute anomaly score based on reconstruction error.

        Args:
            x: [batch_size, seq_length, input_dim]

        Returns:
            Anomaly scores [batch_size]
        """
        with torch.no_grad():
            recon, _, _ = self.forward(x)
            # Mean squared error per sample
            mse = F.mse_loss(recon, x, reduction="none")
            return mse.mean(dim=(1, 2))


class TransformerAnomalyDetector(nn.Module):
    """
    Transformer-based anomaly detector.

    Uses learned embeddings to detect anomalies via contrastive learning
    or reconstruction.
    """

    def __init__(
        self,
        input_dim: int = 64,
        hidden_dim: int = 256,
        num_heads: int = 8,
        num_layers: int = 4,
        dropout: float = 0.1,
    ):
        super().__init__()

        self.input_projection = nn.Linear(input_dim, hidden_dim)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=hidden_dim,
            nhead=num_heads,
            dim_feedforward=hidden_dim * 4,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)

        # Reconstruction head
        self.reconstruction_head = nn.Linear(hidden_dim, input_dim)

        # Classification head for anomaly detection
        self.classification_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor, mask: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        """
        Forward pass.

        Args:
            x: [batch_size, seq_length, input_dim]
            mask: Optional attention mask

        Returns:
            Dictionary with reconstruction and anomaly scores
        """
        # Project input
        h = self.input_projection(x)

        # Transformer encoding
        encoded = self.encoder(h, src_key_padding_mask=mask)

        # Reconstruction
        reconstruction = self.reconstruction_head(encoded)

        # Anomaly score (per-token and sequence-level)
        token_scores = self.classification_head(encoded).squeeze(-1)
        sequence_score = token_scores.mean(dim=1)

        return {
            "reconstruction": reconstruction,
            "token_anomaly_scores": token_scores,
            "sequence_anomaly_score": sequence_score,
            "encoded": encoded,
        }


class AnomalyDetector:
    """
    High-level anomaly detector combining multiple methods.

    Provides a unified interface for anomaly detection with:
    - Statistical baselines
    - Deep learning models
    - Ensemble scoring
    """

    def __init__(
        self,
        threshold: float = 0.5,
        sensitivity: float = 0.8,
        min_duration: int = 3,
        use_deep_model: bool = True,
    ):
        self.threshold = threshold
        self.sensitivity = sensitivity
        self.min_duration = min_duration
        self.use_deep_model = use_deep_model

        # Initialize models
        self._vae: TimeSeriesVAE | None = None
        self._transformer: TransformerAnomalyDetector | None = None

        # Running statistics for adaptive thresholding
        self._running_mean: float = 0.0
        self._running_std: float = 1.0
        self._sample_count: int = 0

    def detect(
        self,
        values: list[float] | torch.Tensor,
        timestamps: list[float] | None = None,
    ) -> list[AnomalyResult]:
        """
        Detect anomalies in a sequence of values.

        Args:
            values: Sequence of measurement values
            timestamps: Optional timestamps for contextual detection

        Returns:
            List of anomaly results per time step
        """
        if isinstance(values, list):
            values = torch.tensor(values, dtype=torch.float32)

        results = []
        for i, value in enumerate(values):
            # Z-score based detection
            z_score = abs(value.item() - self._running_mean) / max(self._running_std, 1e-6)

            # Determine if anomaly based on threshold
            adjusted_threshold = self.threshold * (2 - self.sensitivity)
            is_anomaly = z_score > adjusted_threshold * 3  # 3-sigma rule

            # Calculate confidence based on how far from threshold
            if is_anomaly:
                confidence = min(1.0, (z_score - adjusted_threshold * 3) / 3 + 0.5)
            else:
                confidence = 1.0 - min(1.0, z_score / (adjusted_threshold * 3))

            # Determine anomaly type
            if is_anomaly:
                anomaly_type = AnomalyType.POINT
                explanation = f"Value {value.item():.2f} deviates {z_score:.2f} std from mean"
            else:
                anomaly_type = AnomalyType.NONE
                explanation = ""

            results.append(
                AnomalyResult(
                    is_anomaly=is_anomaly,
                    anomaly_type=anomaly_type,
                    anomaly_score=z_score / 10,  # Normalize to 0-1 range approximately
                    threshold=self.threshold,
                    confidence=confidence,
                    explanation=explanation,
                )
            )

            # Update running statistics
            self._update_statistics(value.item())

        # Apply minimum duration filter for collective anomalies
        results = self._apply_duration_filter(results)

        return results

    def _update_statistics(self, value: float) -> None:
        """Update running statistics using Welford's algorithm."""
        self._sample_count += 1
        delta = value - self._running_mean
        self._running_mean += delta / self._sample_count
        delta2 = value - self._running_mean
        m2 = self._running_std**2 * (self._sample_count - 1)
        m2 += delta * delta2
        self._running_std = (m2 / max(self._sample_count - 1, 1)) ** 0.5

    def _apply_duration_filter(self, results: list[AnomalyResult]) -> list[AnomalyResult]:
        """Filter out short-duration anomalies."""
        if self.min_duration <= 1:
            return results

        # Find consecutive anomaly groups
        filtered = results.copy()
        i = 0
        while i < len(filtered):
            if filtered[i].is_anomaly:
                # Count consecutive anomalies
                count = 1
                j = i + 1
                while j < len(filtered) and filtered[j].is_anomaly:
                    count += 1
                    j += 1

                # If less than min_duration, mark as collective or remove
                if count < self.min_duration:
                    # Mark as non-anomalous
                    for k in range(i, j):
                        filtered[k] = AnomalyResult(
                            is_anomaly=False,
                            anomaly_type=AnomalyType.NONE,
                            anomaly_score=filtered[k].anomaly_score,
                            threshold=filtered[k].threshold,
                            confidence=filtered[k].confidence * 0.5,
                            explanation="Duration too short",
                        )
                elif count >= self.min_duration:
                    # Mark as collective anomaly
                    for k in range(i, j):
                        filtered[k] = AnomalyResult(
                            is_anomaly=True,
                            anomaly_type=AnomalyType.COLLECTIVE,
                            anomaly_score=filtered[k].anomaly_score,
                            threshold=filtered[k].threshold,
                            confidence=min(1.0, filtered[k].confidence * 1.2),
                            explanation=f"Part of {count}-point collective anomaly",
                        )

                i = j
            else:
                i += 1

        return filtered

    def reset_statistics(self) -> None:
        """Reset running statistics."""
        self._running_mean = 0.0
        self._running_std = 1.0
        self._sample_count = 0


# Alias for backward compatibility
TimeSeriesAnomalyDetector = AnomalyDetector
