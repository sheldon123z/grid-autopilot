"""
Situation Awareness Model Protocol - Model-agnostic interface.

This module defines the standard interface that ANY spatio-temporal model
must implement to be used in the situation awareness pipeline.

Design Philosophy:
- Focus on functional requirements, not implementation details
- Allow ANY graph neural network, transformer, or custom model
- Support graceful fallback to mock implementations
- Enable configuration-driven model selection
"""

from abc import abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

import numpy as np


# =============================================================================
# Type Definitions
# =============================================================================

@dataclass
class NodeEmbeddings:
    """Container for node-level embeddings from a model."""

    embeddings: np.ndarray  # Shape: (num_nodes, embedding_dim)
    node_ids: Optional[List[str]] = None  # Optional node identifiers
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def num_nodes(self) -> int:
        return self.embeddings.shape[0]

    @property
    def embedding_dim(self) -> int:
        return self.embeddings.shape[1]


@dataclass
class RiskScores:
    """Container for node-level risk predictions."""

    scores: np.ndarray  # Shape: (num_nodes,), values in [0, 1]
    node_ids: Optional[List[str]] = None
    confidence: Optional[np.ndarray] = None  # Per-node confidence
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_high_risk_nodes(self, threshold: float = 0.7) -> List[int]:
        """Get indices of nodes with risk above threshold."""
        return np.where(self.scores > threshold)[0].tolist()

    @property
    def mean_risk(self) -> float:
        return float(np.mean(self.scores))

    @property
    def max_risk(self) -> float:
        return float(np.max(self.scores))


@dataclass
class Trajectories:
    """Container for multi-horizon risk forecasts."""

    predictions: np.ndarray  # Shape: (num_horizons, num_nodes)
    horizons: List[int]  # Time horizons in minutes
    confidence: Optional[np.ndarray] = None  # Shape: (num_horizons,)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_horizon_prediction(self, horizon: int) -> np.ndarray:
        """Get prediction for specific horizon."""
        if horizon not in self.horizons:
            raise ValueError(f"Horizon {horizon} not in {self.horizons}")
        idx = self.horizons.index(horizon)
        return self.predictions[idx]

    @property
    def num_horizons(self) -> int:
        return len(self.horizons)


@dataclass
class AttentionWeights:
    """Container for attention weights from model."""

    spatial: Optional[List[np.ndarray]] = None  # Per-layer spatial attention
    temporal: Optional[np.ndarray] = None  # Shape: (num_nodes, temporal_window)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def has_spatial(self) -> bool:
        return self.spatial is not None and len(self.spatial) > 0

    @property
    def has_temporal(self) -> bool:
        return self.temporal is not None


# =============================================================================
# Protocol Definition
# =============================================================================

@runtime_checkable
class SituationAwarenessModel(Protocol):
    """
    Model-agnostic interface for ANY spatio-temporal situation awareness model.

    Any implementation (PyTorch Geometric, DGL, ONNX, mock) must satisfy this interface
    to be used in the situation awareness pipeline.

    Functional Requirements Served:
    - Node-level risk scoring for SituationEvaluator
    - Multi-horizon forecasting for RiskPredictor
    - Attention-based explainability for confidence scoring
    - Temporal pattern recognition for trend analysis

    Example Implementations:
    - MockSTGNN: NumPy-based mock for testing
    - PyGGATModel: PyTorch Geometric GAT implementation
    - PyGTransformerModel: Graph Transformer implementation
    - DGLModel: DGL backend implementation
    - ONNXInferenceModel: Production ONNX runtime
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this model implementation."""
        ...

    @property
    @abstractmethod
    def hidden_dim(self) -> int:
        """Embedding dimension produced by the model."""
        ...

    @property
    @abstractmethod
    def supports_attention(self) -> bool:
        """Whether this model provides interpretable attention weights."""
        ...

    @property
    @abstractmethod
    def supports_training(self) -> bool:
        """Whether this model supports online training/fine-tuning."""
        ...

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Whether this is a mock/fallback implementation."""
        ...

    @abstractmethod
    def encode(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        temporal_features: Optional[np.ndarray] = None,
        edge_features: Optional[np.ndarray] = None,
        return_attention: bool = False,
    ) -> tuple[NodeEmbeddings, Optional[AttentionWeights]]:
        """
        Encode graph structure and features to node-level embeddings.

        Args:
            node_features: Node feature matrix (num_nodes, feature_dim)
            edge_index: Edge connectivity (2, num_edges)
            temporal_features: Optional temporal features (num_nodes, temporal_window, feature_dim)
            edge_features: Optional edge features (num_edges, edge_feature_dim)
            return_attention: Whether to return attention weights

        Returns:
            Tuple of (NodeEmbeddings, optional AttentionWeights)
        """
        ...

    @abstractmethod
    def predict_risk(
        self,
        embeddings: NodeEmbeddings,
    ) -> RiskScores:
        """
        Predict risk scores from node embeddings.

        Args:
            embeddings: Node embeddings from encode()

        Returns:
            RiskScores with per-node risk predictions in [0, 1]
        """
        ...

    @abstractmethod
    def forecast(
        self,
        node_features: np.ndarray,
        edge_index: np.ndarray,
        horizons: List[int],
        temporal_features: Optional[np.ndarray] = None,
    ) -> Trajectories:
        """
        Forecast risk scores at multiple future time horizons.

        Args:
            node_features: Current node features
            edge_index: Graph connectivity
            horizons: List of time horizons in minutes (e.g., [5, 15, 60])
            temporal_features: Optional historical features

        Returns:
            Trajectories with predictions for each horizon
        """
        ...

    def is_loaded(self) -> bool:
        """Check if model is ready for inference."""
        return True  # Default implementation

    def get_config(self) -> Dict[str, Any]:
        """Get model configuration for logging/debugging."""
        return {
            "name": self.name,
            "hidden_dim": self.hidden_dim,
            "supports_attention": self.supports_attention,
            "supports_training": self.supports_training,
            "is_mock": self.is_mock,
        }


# =============================================================================
# Base Implementation Helper
# =============================================================================

class BaseSituationAwarenessModel:
    """
    Optional base class providing common functionality.

    Implementations can inherit from this class or implement the protocol directly.
    """

    def __init__(
        self,
        name: str,
        hidden_dim: int,
        supports_attention: bool = True,
        supports_training: bool = False,
        is_mock: bool = False,
    ):
        self._name = name
        self._hidden_dim = hidden_dim
        self._supports_attention = supports_attention
        self._supports_training = supports_training
        self._is_mock = is_mock
        self._loaded = False

    @property
    def name(self) -> str:
        return self._name

    @property
    def hidden_dim(self) -> int:
        return self._hidden_dim

    @property
    def supports_attention(self) -> bool:
        return self._supports_attention

    @property
    def supports_training(self) -> bool:
        return self._supports_training

    @property
    def is_mock(self) -> bool:
        return self._is_mock

    def is_loaded(self) -> bool:
        return self._loaded

    def _mark_loaded(self):
        self._loaded = True

    def get_config(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "hidden_dim": self.hidden_dim,
            "supports_attention": self.supports_attention,
            "supports_training": self.supports_training,
            "is_mock": self.is_mock,
            "loaded": self.is_loaded(),
        }
