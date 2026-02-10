"""
Pattern recognition models for time-series data.

Implements pattern recognition strategies for identifying
recurring patterns in power grid time-series data.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any

import torch
import torch.nn as nn


class PatternType(str, Enum):
    """Types of patterns recognized."""

    PERIODIC = "periodic"  # Regular periodic patterns
    TREND = "trend"  # Upward/downward trends
    SEASONAL = "seasonal"  # Seasonal variations
    SPIKE = "spike"  # Sudden spikes
    PLATEAU = "plateau"  # Flat regions
    NONE = "none"


@dataclass
class PatternResult:
    """Result of pattern recognition."""

    pattern_type: PatternType
    confidence: float
    start_idx: int
    end_idx: int
    characteristics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "pattern_type": self.pattern_type.value,
            "confidence": self.confidence,
            "start_idx": self.start_idx,
            "end_idx": self.end_idx,
            "characteristics": self.characteristics,
        }


class PatternRecognizer(nn.Module):
    """
    Pattern recognizer for time-series data.

    Uses CNN and attention mechanisms to identify
    recurring patterns in sequential data.
    """

    def __init__(
        self,
        input_dim: int = 64,
        hidden_dim: int = 128,
        num_patterns: int = 6,
        kernel_sizes: list[int] | None = None,
    ):
        super().__init__()
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_patterns = num_patterns

        kernel_sizes = kernel_sizes or [3, 5, 7]

        # Multi-scale CNN for pattern detection
        self.convs = nn.ModuleList([
            nn.Conv1d(input_dim, hidden_dim, k, padding=k // 2)
            for k in kernel_sizes
        ])

        # Combine multi-scale features
        combined_dim = hidden_dim * len(kernel_sizes)
        self.feature_fusion = nn.Sequential(
            nn.Linear(combined_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
        )

        # Pattern classification head
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim // 2, num_patterns),
        )

        # Confidence head
        self.confidence_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 4),
            nn.ReLU(),
            nn.Linear(hidden_dim // 4, 1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """
        Forward pass.

        Args:
            x: [batch_size, seq_length, input_dim]

        Returns:
            Dictionary with pattern logits and confidence scores
        """
        # Transpose for conv1d: [batch, channels, seq_len]
        x = x.transpose(1, 2)

        # Multi-scale convolutions
        conv_outputs = []
        for conv in self.convs:
            conv_out = torch.relu(conv(x))
            # Global average pooling
            pooled = conv_out.mean(dim=2)
            conv_outputs.append(pooled)

        # Concatenate multi-scale features
        combined = torch.cat(conv_outputs, dim=1)

        # Feature fusion
        features = self.feature_fusion(combined)

        # Pattern classification
        pattern_logits = self.classifier(features)

        # Confidence estimation
        confidence = self.confidence_head(features)

        return {
            "pattern_logits": pattern_logits,
            "pattern_probs": torch.softmax(pattern_logits, dim=1),
            "confidence": confidence.squeeze(-1),
            "features": features,
        }

    def recognize(
        self,
        values: list[float] | torch.Tensor,
        min_confidence: float = 0.5,
    ) -> list[PatternResult]:
        """
        Recognize patterns in a sequence of values.

        Args:
            values: Sequence of measurement values
            min_confidence: Minimum confidence threshold

        Returns:
            List of recognized patterns
        """
        if isinstance(values, list):
            values = torch.tensor(values, dtype=torch.float32)

        # Ensure correct shape
        if values.dim() == 1:
            values = values.unsqueeze(0).unsqueeze(-1)
        elif values.dim() == 2:
            values = values.unsqueeze(0)

        with torch.no_grad():
            output = self.forward(values)

        results = []
        pattern_probs = output["pattern_probs"][0]
        confidence = output["confidence"][0].item()

        # Get top pattern
        pattern_idx = pattern_probs.argmax().item()
        pattern_prob = pattern_probs[pattern_idx].item()

        if confidence >= min_confidence and pattern_prob >= min_confidence:
            pattern_types = list(PatternType)
            results.append(
                PatternResult(
                    pattern_type=pattern_types[pattern_idx % len(pattern_types)],
                    confidence=confidence * pattern_prob,
                    start_idx=0,
                    end_idx=values.size(1) - 1,
                    characteristics={
                        "probability": pattern_prob,
                        "all_probs": pattern_probs.tolist(),
                    },
                )
            )

        return results
