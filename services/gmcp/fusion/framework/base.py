"""
Multi-Modal Fusion Protocol - Model-agnostic interface for fusion.

This module defines the standard interfaces for:
1. ModalityEncoder: Converts any modality input to embeddings
2. FusionStrategy: Combines multiple modality embeddings

Design Philosophy:
- Support ANY modality (vision, NLP, time-series, topology)
- Pluggable fusion strategies (attention, concat, gated, etc.)
- Unified embedding space for downstream consumers
- Confidence propagation through the pipeline
"""

from abc import abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

import numpy as np


# =============================================================================
# Enums and Types
# =============================================================================

class ModalityType(str, Enum):
    """Supported modality types."""
    VISION = "vision"
    NLP = "nlp"
    TIME_SERIES = "time_series"
    TOPOLOGY = "topology"
    CUSTOM = "custom"


class FusionType(str, Enum):
    """Available fusion strategies."""
    CONCAT = "concat"
    ATTENTION = "attention"
    GATED = "gated"
    TENSOR = "tensor"
    LATE = "late"
    HIERARCHICAL = "hierarchical"


@dataclass
class FusionConfig:
    """Configuration for fusion operations."""

    # Projection settings
    projection_dim: int = 256  # Common dimension for all modalities
    use_projection: bool = True

    # Fusion strategy settings
    fusion_type: FusionType = FusionType.ATTENTION
    num_heads: int = 4  # For attention-based fusion
    dropout: float = 0.1

    # Quality settings
    confidence_weighted: bool = True
    min_confidence_threshold: float = 0.3

    # Output settings
    output_dim: int = 512

    # Extra parameters
    extra: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Data Types
# =============================================================================

@dataclass
class ModalityEmbedding:
    """
    Embedding produced by a modality encoder.

    Contains the embedding vector plus metadata for fusion.
    """

    embedding: np.ndarray  # Shape: (batch, embedding_dim) or (embedding_dim,)
    modality: ModalityType
    confidence: float = 1.0  # Quality/confidence score [0, 1]
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def dim(self) -> int:
        """Get embedding dimension."""
        return self.embedding.shape[-1]

    @property
    def is_batched(self) -> bool:
        """Check if embedding is batched."""
        return len(self.embedding.shape) == 2

    def normalize(self) -> "ModalityEmbedding":
        """Return L2-normalized version."""
        norm = np.linalg.norm(self.embedding, axis=-1, keepdims=True)
        normalized = self.embedding / (norm + 1e-8)
        return ModalityEmbedding(
            embedding=normalized,
            modality=self.modality,
            confidence=self.confidence,
            metadata=self.metadata,
        )


@dataclass
class FusedEmbedding:
    """
    Result of fusing multiple modality embeddings.

    Contains the fused representation plus interpretability info.
    """

    embedding: np.ndarray  # Shape: (batch, output_dim) or (output_dim,)
    source_modalities: List[ModalityType]
    modality_weights: Dict[ModalityType, float]  # Contribution of each modality
    overall_confidence: float  # Combined confidence score
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def dim(self) -> int:
        """Get output dimension."""
        return self.embedding.shape[-1]

    @property
    def dominant_modality(self) -> ModalityType:
        """Get modality with highest weight."""
        return max(self.modality_weights, key=self.modality_weights.get)


# =============================================================================
# Protocol: ModalityEncoder
# =============================================================================

@runtime_checkable
class ModalityEncoder(Protocol):
    """
    Standard interface for ANY modality encoder.

    Implementations convert modality-specific inputs to a common
    embedding format that can be consumed by fusion strategies.

    Example Implementations:
    - VisionEmbeddingEncoder: Converts diagram → embeddings
    - NLPEmbeddingEncoder: Converts text → embeddings
    - TimeSeriesEncoder: Converts signals → embeddings
    - TopologyEncoder: Converts graph → embeddings
    """

    @property
    @abstractmethod
    def modality_name(self) -> str:
        """Unique identifier for this encoder."""
        ...

    @property
    @abstractmethod
    def modality_type(self) -> ModalityType:
        """Type of modality this encoder handles."""
        ...

    @property
    @abstractmethod
    def output_dim(self) -> int:
        """Dimension of produced embeddings."""
        ...

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Whether this is a mock implementation."""
        ...

    @abstractmethod
    def encode(
        self,
        input_data: Any,
        **kwargs,
    ) -> ModalityEmbedding:
        """
        Encode modality input to embedding.

        Args:
            input_data: Modality-specific input (image, text, graph, etc.)
            **kwargs: Encoder-specific parameters

        Returns:
            ModalityEmbedding with embedding and confidence
        """
        ...

    @abstractmethod
    def get_confidence(self, input_data: Any) -> float:
        """
        Estimate confidence/quality for this input.

        Args:
            input_data: Modality-specific input

        Returns:
            Confidence score in [0, 1]
        """
        ...

    def is_ready(self) -> bool:
        """Check if encoder is ready for use."""
        return True


# =============================================================================
# Protocol: FusionStrategy
# =============================================================================

@runtime_checkable
class FusionStrategy(Protocol):
    """
    Pluggable fusion mechanism for combining modality embeddings.

    Different strategies offer different trade-offs:
    - Concat: Simple, fast, but high-dimensional output
    - Attention: Learnable weights, interpretable
    - Gated: Selective modality inclusion
    - Tensor: Low-rank factorization for efficiency

    Example Implementations:
    - ConcatFusion: Simple concatenation
    - AttentionFusion: Multi-head attention over modalities
    - GatedFusion: Gating mechanism for modality selection
    - TensorFusion: Low-rank tensor decomposition
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this strategy."""
        ...

    @property
    @abstractmethod
    def fusion_type(self) -> FusionType:
        """Type of fusion strategy."""
        ...

    @property
    @abstractmethod
    def output_dim(self) -> int:
        """Dimension of fused output."""
        ...

    @property
    @abstractmethod
    def requires_training(self) -> bool:
        """Whether this strategy has learnable parameters."""
        ...

    @abstractmethod
    def fuse(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Optional[Dict[ModalityType, float]] = None,
    ) -> FusedEmbedding:
        """
        Combine multiple modality embeddings.

        Args:
            embeddings: Dict mapping modality type to embedding
            weights: Optional manual weights override

        Returns:
            FusedEmbedding with combined representation
        """
        ...

    def compute_weights(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
    ) -> Dict[ModalityType, float]:
        """
        Compute modality weights (for interpretability).

        Default implementation uses confidence scores.
        """
        total_confidence = sum(e.confidence for e in embeddings.values())
        if total_confidence == 0:
            # Equal weights
            n = len(embeddings)
            return {m: 1.0 / n for m in embeddings}
        return {
            m: e.confidence / total_confidence
            for m, e in embeddings.items()
        }


# =============================================================================
# Base Implementation Helpers
# =============================================================================

class BaseModalityEncoder:
    """
    Optional base class for modality encoders.

    Provides common functionality for confidence estimation
    and embedding normalization.
    """

    def __init__(
        self,
        modality_name: str,
        modality_type: ModalityType,
        output_dim: int,
        is_mock: bool = False,
    ):
        self._modality_name = modality_name
        self._modality_type = modality_type
        self._output_dim = output_dim
        self._is_mock = is_mock

    @property
    def modality_name(self) -> str:
        return self._modality_name

    @property
    def modality_type(self) -> ModalityType:
        return self._modality_type

    @property
    def output_dim(self) -> int:
        return self._output_dim

    @property
    def is_mock(self) -> bool:
        return self._is_mock

    def is_ready(self) -> bool:
        return True

    def get_confidence(self, input_data: Any) -> float:
        """Default confidence estimation - override in subclass."""
        return 1.0 if not self._is_mock else 0.5


class BaseFusionStrategy:
    """
    Optional base class for fusion strategies.

    Provides common functionality for weight computation
    and confidence aggregation.
    """

    def __init__(
        self,
        name: str,
        fusion_type: FusionType,
        output_dim: int,
        requires_training: bool = False,
        config: Optional[FusionConfig] = None,
    ):
        self._name = name
        self._fusion_type = fusion_type
        self._output_dim = output_dim
        self._requires_training = requires_training
        self._config = config or FusionConfig()

    @property
    def name(self) -> str:
        return self._name

    @property
    def fusion_type(self) -> FusionType:
        return self._fusion_type

    @property
    def output_dim(self) -> int:
        return self._output_dim

    @property
    def requires_training(self) -> bool:
        return self._requires_training

    def compute_weights(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
    ) -> Dict[ModalityType, float]:
        """Compute modality weights based on confidence."""
        if not self._config.confidence_weighted:
            n = len(embeddings)
            return {m: 1.0 / n for m in embeddings}

        total_confidence = sum(e.confidence for e in embeddings.values())
        if total_confidence == 0:
            n = len(embeddings)
            return {m: 1.0 / n for m in embeddings}

        return {
            m: e.confidence / total_confidence
            for m, e in embeddings.items()
        }

    def _aggregate_confidence(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Dict[ModalityType, float],
    ) -> float:
        """Compute overall confidence from weighted modality confidences."""
        return sum(
            embeddings[m].confidence * w
            for m, w in weights.items()
            if m in embeddings
        )
