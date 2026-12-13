"""
Vision Embedding Encoder - Bridges Vision Service to Fusion Framework.

This module solves the critical gap: Vision service outputs structural data
(detections, symbols, connections) but the fusion framework needs embeddings.

Approach:
1. Encode symbol types using learned/fixed embeddings
2. Encode spatial layout using positional encoding
3. Aggregate multiple symbols using attention or pooling
4. Output fixed-dimension embedding compatible with fusion

Usage:
    encoder = VisionEmbeddingEncoder()

    # From raw detections
    embedding = encoder.encode(VisionInput(
        detections=[Detection(...), ...],
        image_size=(640, 480),
    ))

    # Or from parsed diagram
    embedding = encoder.encode(VisionInput(
        symbols=[DiagramSymbol(...), ...],
        connections=[Connection(...), ...],
    ))
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..framework.base import (BaseModalityEncoder, ModalityEmbedding,
                              ModalityType)

logger = logging.getLogger(__name__)


# =============================================================================
# Input Data Structures
# =============================================================================


@dataclass
class SymbolFeatures:
    """
    Features extracted from a detected symbol.

    Combines detection info with semantic encoding.
    """

    symbol_type: str
    position: tuple[float, float]  # Normalized (0-1)
    size: tuple[float, float]  # Normalized
    confidence: float
    label: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class VisionInput:
    """
    Input container for vision embedding.

    Can accept either raw detections or parsed diagram structures.
    """

    # Option 1: Raw detections from YOLO
    detections: list[Any] | None = None

    # Option 2: Parsed diagram symbols
    symbols: list[Any] | None = None
    connections: list[Any] | None = None

    # Metadata
    image_size: tuple[int, int] = (640, 480)
    metadata: dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Symbol Type Encoding
# =============================================================================

# Standard electrical symbol types with semantic grouping
SYMBOL_CATEGORIES = {
    # Primary equipment (high importance)
    "transformer": ("primary", 0),
    "generator": ("primary", 1),
    "busbar": ("primary", 2),
    # Switching equipment
    "breaker": ("switching", 0),
    "switch": ("switching", 1),
    "disconnector": ("switching", 2),
    # Reactive equipment
    "capacitor": ("reactive", 0),
    "reactor": ("reactive", 1),
    # Load/source
    "load": ("load", 0),
    "ground": ("load", 1),
    # Connectors
    "line": ("connector", 0),
    "cable": ("connector", 1),
}

# Number of symbol classes for embedding
NUM_SYMBOL_CLASSES = len(SYMBOL_CATEGORIES)
NUM_CATEGORIES = 5  # primary, switching, reactive, load, connector


class SymbolTypeEncoder:
    """
    Encodes symbol types into dense vectors.

    Uses a combination of:
    - One-hot encoding for specific types
    - Category encoding for semantic grouping
    - Learned embeddings (optional, for fine-tuning)
    """

    def __init__(
        self,
        type_dim: int = 32,
        category_dim: int = 16,
        use_learned: bool = False,
    ):
        self.type_dim = type_dim
        self.category_dim = category_dim
        self.use_learned = use_learned

        # Build type to index mapping
        self.type_to_idx = {t: i for i, t in enumerate(SYMBOL_CATEGORIES.keys())}

        # Category to index mapping
        self.category_to_idx = {
            "primary": 0,
            "switching": 1,
            "reactive": 2,
            "load": 3,
            "connector": 4,
        }

        # Initialize fixed embedding matrices (deterministic)
        np.random.seed(42)
        self._type_embeddings = np.random.randn(NUM_SYMBOL_CLASSES, type_dim).astype(np.float32)
        self._category_embeddings = np.random.randn(NUM_CATEGORIES, category_dim).astype(np.float32)

        # Normalize
        self._type_embeddings /= np.linalg.norm(self._type_embeddings, axis=1, keepdims=True) + 1e-8
        self._category_embeddings /= (
            np.linalg.norm(self._category_embeddings, axis=1, keepdims=True) + 1e-8
        )

    def encode(self, symbol_type: str) -> np.ndarray:
        """Encode a single symbol type."""
        # Get indices
        type_idx = self.type_to_idx.get(symbol_type.lower(), 0)

        # Get category info
        category_info = SYMBOL_CATEGORIES.get(symbol_type.lower(), ("load", 0))
        category_idx = self.category_to_idx.get(category_info[0], 3)

        # Concatenate embeddings
        type_emb = self._type_embeddings[type_idx]
        cat_emb = self._category_embeddings[category_idx]

        return np.concatenate([type_emb, cat_emb])

    @property
    def output_dim(self) -> int:
        return self.type_dim + self.category_dim


# =============================================================================
# Spatial Encoding
# =============================================================================


class SpatialEncoder:
    """
    Encodes spatial layout of symbols using positional encoding.

    Uses sinusoidal positional encoding similar to Transformers,
    but adapted for 2D positions.
    """

    def __init__(self, position_dim: int = 32):
        self.position_dim = position_dim

        # Precompute frequency bands for positional encoding
        dim_per_axis = position_dim // 2
        freqs = np.exp(-np.arange(0, dim_per_axis, 2) * (np.log(10000.0) / dim_per_axis))
        self._freqs = freqs.astype(np.float32)

    def encode(self, x: float, y: float, w: float = 0.1, h: float = 0.1) -> np.ndarray:
        """
        Encode 2D position and size.

        Args:
            x, y: Normalized position (0-1)
            w, h: Normalized size (0-1)

        Returns:
            Position embedding
        """
        # Sinusoidal encoding for x
        x_enc_sin = np.sin(x * self._freqs)
        x_enc_cos = np.cos(x * self._freqs)

        # Sinusoidal encoding for y
        y_enc_sin = np.sin(y * self._freqs)
        y_enc_cos = np.cos(y * self._freqs)

        # Combine
        position_enc = np.concatenate([x_enc_sin, x_enc_cos, y_enc_sin, y_enc_cos])

        # Add size features (simple scaling)
        size_features = np.array([w, h, w * h, np.sqrt(w**2 + h**2)], dtype=np.float32)

        # Pad or truncate to target dimension
        result = np.concatenate([position_enc, size_features])
        if len(result) < self.position_dim:
            result = np.pad(result, (0, self.position_dim - len(result)))
        else:
            result = result[: self.position_dim]

        return result.astype(np.float32)

    @property
    def output_dim(self) -> int:
        return self.position_dim


# =============================================================================
# Aggregation Strategies
# =============================================================================


class SymbolAggregator:
    """
    Aggregates multiple symbol embeddings into a single diagram embedding.

    Supports multiple strategies:
    - mean: Simple average (fast, baseline)
    - max: Max pooling (captures prominent features)
    - attention: Self-attention weighted average (best quality)
    """

    def __init__(
        self,
        strategy: str = "attention",
        output_dim: int = 256,
    ):
        self.strategy = strategy
        self._output_dim = output_dim

    def aggregate(
        self,
        symbol_embeddings: list[np.ndarray],
        confidences: list[float] | None = None,
    ) -> np.ndarray:
        """
        Aggregate symbol embeddings.

        Args:
            symbol_embeddings: List of symbol embeddings
            confidences: Optional confidence scores for weighting

        Returns:
            Single aggregated embedding
        """
        if not symbol_embeddings:
            return np.zeros(self._output_dim, dtype=np.float32)

        # Stack embeddings
        embeddings = np.stack(symbol_embeddings, axis=0)  # (N, D)

        if self.strategy == "mean":
            if confidences:
                weights = np.array(confidences) / (sum(confidences) + 1e-8)
                aggregated = np.sum(embeddings * weights[:, np.newaxis], axis=0)
            else:
                aggregated = np.mean(embeddings, axis=0)

        elif self.strategy == "max":
            aggregated = np.max(embeddings, axis=0)

        elif self.strategy == "attention":
            # Simple self-attention: compute similarity to mean
            mean_emb = np.mean(embeddings, axis=0)
            similarities = np.dot(embeddings, mean_emb)

            # Apply confidence weighting if available
            if confidences:
                similarities = similarities * np.array(confidences)

            # Softmax
            weights = np.exp(similarities - np.max(similarities))
            weights = weights / (np.sum(weights) + 1e-8)

            aggregated = np.sum(embeddings * weights[:, np.newaxis], axis=0)

        else:
            raise ValueError(f"Unknown aggregation strategy: {self.strategy}")

        # Project to output dimension if needed
        if len(aggregated) != self._output_dim:
            # Simple linear projection (fixed weights for reproducibility)
            np.random.seed(123)
            proj = np.random.randn(len(aggregated), self._output_dim).astype(np.float32)
            proj /= np.sqrt(len(aggregated))
            aggregated = np.dot(aggregated, proj)

        # Normalize
        aggregated = aggregated / (np.linalg.norm(aggregated) + 1e-8)

        return aggregated.astype(np.float32)

    @property
    def output_dim(self) -> int:
        return self._output_dim


# =============================================================================
# Main Vision Embedding Encoder
# =============================================================================


class VisionEmbeddingEncoder(BaseModalityEncoder):
    """
    Vision Embedding Encoder - Converts visual diagram data to embeddings.

    This encoder bridges the gap between the Vision service's structural
    output (detections, symbols) and the Fusion framework's embedding
    requirements.

    Pipeline:
    1. Extract features from each symbol (type + position)
    2. Encode each symbol into a fixed-dimension vector
    3. Aggregate all symbols into a single diagram embedding
    4. Output normalized embedding with confidence score

    Usage:
        encoder = VisionEmbeddingEncoder(output_dim=256)

        # From detection list
        embedding = encoder.encode(VisionInput(
            detections=yolo_detections,
            image_size=(640, 480),
        ))

        # From parsed symbols
        embedding = encoder.encode(VisionInput(
            symbols=parsed_symbols,
            connections=inferred_connections,
        ))
    """

    def __init__(
        self,
        output_dim: int = 256,
        type_dim: int = 32,
        category_dim: int = 16,
        position_dim: int = 32,
        aggregation_strategy: str = "attention",
        is_mock: bool = False,
    ):
        super().__init__(
            modality_name="vision-embedding",
            modality_type=ModalityType.VISION,
            output_dim=output_dim,
            is_mock=is_mock,
        )

        # Initialize sub-encoders
        self.type_encoder = SymbolTypeEncoder(
            type_dim=type_dim,
            category_dim=category_dim,
        )
        self.spatial_encoder = SpatialEncoder(
            position_dim=position_dim,
        )
        self.aggregator = SymbolAggregator(
            strategy=aggregation_strategy,
            output_dim=output_dim,
        )

        # Symbol embedding dimension (before aggregation)
        self._symbol_dim = self.type_encoder.output_dim + self.spatial_encoder.output_dim

        logger.info(
            f"VisionEmbeddingEncoder initialized: "
            f"symbol_dim={self._symbol_dim}, output_dim={output_dim}, "
            f"aggregation={aggregation_strategy}"
        )

    def encode(self, input_data: Any, **kwargs) -> ModalityEmbedding:
        """
        Encode vision input to embedding.

        Args:
            input_data: VisionInput or compatible dict
            **kwargs: Additional parameters

        Returns:
            ModalityEmbedding with vision features
        """
        # Convert to VisionInput if needed
        if isinstance(input_data, dict):
            input_data = VisionInput(**input_data)
        elif not isinstance(input_data, VisionInput):
            # Try to wrap raw detection list
            input_data = VisionInput(detections=input_data)

        # Extract symbol features
        symbol_features = self._extract_features(input_data)

        if not symbol_features:
            # Return zero embedding for empty input
            logger.warning("No symbols found in vision input")
            return ModalityEmbedding(
                embedding=np.zeros(self.output_dim, dtype=np.float32),
                modality=self.modality_type,
                confidence=0.0,
                metadata={"num_symbols": 0, "empty": True},
            )

        # Encode each symbol
        symbol_embeddings = []
        confidences = []

        for feat in symbol_features:
            # Type encoding
            type_emb = self.type_encoder.encode(feat.symbol_type)

            # Spatial encoding
            spatial_emb = self.spatial_encoder.encode(
                x=feat.position[0],
                y=feat.position[1],
                w=feat.size[0],
                h=feat.size[1],
            )

            # Combine
            symbol_emb = np.concatenate([type_emb, spatial_emb])
            symbol_embeddings.append(symbol_emb)
            confidences.append(feat.confidence)

        # Aggregate to single embedding
        diagram_embedding = self.aggregator.aggregate(
            symbol_embeddings,
            confidences=confidences,
        )

        # Compute overall confidence
        overall_confidence = self._compute_confidence(symbol_features)

        return ModalityEmbedding(
            embedding=diagram_embedding,
            modality=self.modality_type,
            confidence=overall_confidence,
            metadata={
                "num_symbols": len(symbol_features),
                "symbol_types": [f.symbol_type for f in symbol_features],
                "avg_detection_confidence": np.mean(confidences),
                "image_size": input_data.image_size,
            },
        )

    def _extract_features(self, input_data: VisionInput) -> list[SymbolFeatures]:
        """Extract symbol features from input."""
        features = []
        w, h = input_data.image_size

        # Process raw detections
        if input_data.detections:
            for det in input_data.detections:
                # Handle dict-like or object-like detections
                if hasattr(det, "class_name"):
                    class_name = det.class_name
                    confidence = det.confidence
                    bbox = det.bbox

                    if hasattr(bbox, "center"):
                        cx, cy = bbox.center
                        sw, sh = bbox.width, bbox.height
                    else:
                        cx = (bbox.x1 + bbox.x2) / 2
                        cy = (bbox.y1 + bbox.y2) / 2
                        sw = bbox.x2 - bbox.x1
                        sh = bbox.y2 - bbox.y1
                elif isinstance(det, dict):
                    class_name = det.get("class_name", "unknown")
                    confidence = det.get("confidence", 0.5)
                    bbox = det.get("bbox", {})
                    cx = (bbox.get("x1", 0) + bbox.get("x2", 100)) / 2
                    cy = (bbox.get("y1", 0) + bbox.get("y2", 100)) / 2
                    sw = bbox.get("x2", 100) - bbox.get("x1", 0)
                    sh = bbox.get("y2", 100) - bbox.get("y1", 0)
                else:
                    continue

                features.append(
                    SymbolFeatures(
                        symbol_type=class_name,
                        position=(cx / w, cy / h),  # Normalize
                        size=(sw / w, sh / h),
                        confidence=confidence,
                    )
                )

        # Process parsed symbols
        elif input_data.symbols:
            for sym in input_data.symbols:
                if hasattr(sym, "symbol_type"):
                    symbol_type = sym.symbol_type
                    position = sym.position
                    confidence = sym.confidence
                    bbox = sym.bbox

                    sw = bbox.x2 - bbox.x1
                    sh = bbox.y2 - bbox.y1
                elif isinstance(sym, dict):
                    symbol_type = sym.get("symbol_type", "unknown")
                    position = sym.get("position", (0.5, 0.5))
                    confidence = sym.get("confidence", 0.5)
                    bbox = sym.get("bbox", {})
                    sw = bbox.get("x2", 100) - bbox.get("x1", 0)
                    sh = bbox.get("y2", 100) - bbox.get("y1", 0)
                else:
                    continue

                features.append(
                    SymbolFeatures(
                        symbol_type=symbol_type,
                        position=(position[0] / w, position[1] / h),
                        size=(sw / w, sh / h),
                        confidence=confidence,
                    )
                )

        return features

    def _compute_confidence(self, features: list[SymbolFeatures]) -> float:
        """
        Compute overall embedding confidence.

        Based on:
        - Number of detected symbols
        - Average detection confidence
        - Presence of critical equipment
        """
        if not features:
            return 0.0

        # Average detection confidence
        avg_conf = np.mean([f.confidence for f in features])

        # Symbol count factor (more symbols = more reliable)
        count_factor = min(1.0, len(features) / 5.0)  # Saturates at 5 symbols

        # Critical equipment presence
        critical_types = {"transformer", "breaker", "generator", "busbar"}
        has_critical = any(f.symbol_type.lower() in critical_types for f in features)
        critical_bonus = 0.1 if has_critical else 0.0

        # Combine factors
        confidence = 0.6 * avg_conf + 0.3 * count_factor + critical_bonus

        return min(1.0, confidence)

    def get_confidence(self, input_data: Any) -> float:
        """Estimate confidence without full encoding."""
        if isinstance(input_data, VisionInput):
            features = self._extract_features(input_data)
            return self._compute_confidence(features)
        return 0.5  # Default for unknown input
