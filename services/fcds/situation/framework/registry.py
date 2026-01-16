"""
Model Registry for Situation Awareness Framework.

Provides:
- Registration mechanism for model backends
- Configuration-driven model instantiation
- Automatic fallback to mock when dependencies unavailable
"""

import logging
from typing import Any, Callable, Dict, Optional, Type

from .base import SituationAwarenessModel

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Registry for swappable situation awareness model implementations.

    Usage:
        # Register a new backend
        ModelRegistry.register("my-model", MyModelClass)

        # Get a model instance
        model = ModelRegistry.get("pyg-gat", config={"hidden_dim": 128})

        # List available backends
        backends = ModelRegistry.list_backends()
    """

    _backends: Dict[str, Type[SituationAwarenessModel]] = {}
    _factories: Dict[str, Callable[..., SituationAwarenessModel]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        model_class: Optional[Type[SituationAwarenessModel]] = None,
        factory: Optional[Callable[..., SituationAwarenessModel]] = None,
    ) -> None:
        """
        Register a model backend.

        Args:
            name: Unique backend identifier (e.g., "pyg-gat", "mock")
            model_class: Class implementing SituationAwarenessModel
            factory: Optional factory function for complex instantiation
        """
        if model_class is not None:
            cls._backends[name] = model_class
            logger.info(f"Registered model backend: {name}")
        if factory is not None:
            cls._factories[name] = factory
            logger.info(f"Registered model factory: {name}")

    @classmethod
    def get(
        cls,
        name: str,
        config: Optional[Dict[str, Any]] = None,
        fallback_to_mock: bool = True,
    ) -> SituationAwarenessModel:
        """
        Get a model instance by backend name.

        Args:
            name: Backend identifier
            config: Configuration dict passed to constructor
            fallback_to_mock: If True, return mock on failure

        Returns:
            Model instance implementing SituationAwarenessModel

        Raises:
            ValueError: If backend not found and fallback disabled
        """
        config = config or {}

        # Try factory first
        if name in cls._factories:
            try:
                return cls._factories[name](**config)
            except Exception as e:
                logger.warning(f"Factory for {name} failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(config)
                raise

        # Try class instantiation
        if name in cls._backends:
            try:
                return cls._backends[name](**config)
            except Exception as e:
                logger.warning(f"Backend {name} initialization failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(config)
                raise

        # Backend not found
        if fallback_to_mock:
            logger.warning(f"Backend '{name}' not found, using mock")
            return cls._get_mock(config)

        raise ValueError(
            f"Backend '{name}' not registered. "
            f"Available: {cls.list_backends()}"
        )

    @classmethod
    def _get_mock(cls, config: Dict[str, Any]) -> SituationAwarenessModel:
        """Get mock implementation as fallback."""
        if "mock" in cls._backends:
            return cls._backends["mock"](**config)
        if "mock" in cls._factories:
            return cls._factories["mock"](**config)

        # Import and register mock on demand
        from ..stgnn import MockSTGNN
        from ..config import STGNNConfig

        stgnn_config = STGNNConfig(
            hidden_dim=config.get("hidden_dim", 128),
            num_layers=config.get("num_layers", 3),
            temporal_window=config.get("temporal_window", 12),
            num_heads=config.get("num_heads", 4),
            dropout=config.get("dropout", 0.1),
        )
        return MockSTGNNAdapter(MockSTGNN(stgnn_config))

    @classmethod
    def list_backends(cls) -> list[str]:
        """List all registered backend names."""
        return list(set(cls._backends.keys()) | set(cls._factories.keys()))

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """Check if a backend is registered."""
        return name in cls._backends or name in cls._factories

    @classmethod
    def clear(cls) -> None:
        """Clear all registered backends (for testing)."""
        cls._backends.clear()
        cls._factories.clear()


class MockSTGNNAdapter(SituationAwarenessModel):
    """
    Adapter to make existing MockSTGNN conform to SituationAwarenessModel protocol.

    This bridges the gap between the legacy API and the new framework.
    """

    def __init__(self, mock_stgnn):
        self._impl = mock_stgnn

    @property
    def name(self) -> str:
        return "mock-stgnn-adapter"

    @property
    def hidden_dim(self) -> int:
        return self._impl.hidden_dim

    @property
    def supports_attention(self) -> bool:
        return True

    @property
    def supports_training(self) -> bool:
        return False

    @property
    def is_mock(self) -> bool:
        return True

    def encode(
        self,
        node_features,
        edge_index,
        temporal_features=None,
        edge_features=None,
        return_attention=False,
    ):
        from ..stgnn import GraphData
        from .base import NodeEmbeddings, AttentionWeights

        graph_data = GraphData(
            node_features=node_features,
            edge_index=edge_index,
            temporal_features=temporal_features,
            edge_features=edge_features,
        )

        result = self._impl.forward(graph_data, return_attention=return_attention)

        embeddings = NodeEmbeddings(
            embeddings=result["node_embeddings"],
        )

        attention = None
        if return_attention:
            attention = AttentionWeights(
                spatial=result.get("spatial_attention"),
                temporal=result.get("temporal_attention"),
            )

        return embeddings, attention

    def predict_risk(self, embeddings):
        from .base import RiskScores

        scores = self._impl.predict_risk(embeddings.embeddings)
        return RiskScores(scores=scores)

    def forecast(self, node_features, edge_index, horizons, temporal_features=None):
        from ..stgnn import GraphData
        from .base import Trajectories

        graph_data = GraphData(
            node_features=node_features,
            edge_index=edge_index,
            temporal_features=temporal_features,
        )

        # Convert horizons to steps (assuming 5-min intervals)
        max_steps = max(h // 5 for h in horizons)
        future_risks = self._impl.predict_future(graph_data, max_steps)

        # Extract predictions at requested horizons
        horizon_predictions = []
        for h in horizons:
            step_idx = min(h // 5 - 1, len(future_risks) - 1)
            horizon_predictions.append(future_risks[step_idx])

        import numpy as np
        return Trajectories(
            predictions=np.array(horizon_predictions),
            horizons=horizons,
        )

    def is_loaded(self) -> bool:
        return True


# Convenience function
def get_model(
    backend: str = "mock",
    config: Optional[Dict[str, Any]] = None,
    fallback_to_mock: bool = True,
) -> SituationAwarenessModel:
    """
    Get a situation awareness model by backend name.

    Args:
        backend: Backend identifier (e.g., "mock", "pyg-gat", "onnx")
        config: Configuration dict
        fallback_to_mock: If True, return mock on failure

    Returns:
        Model implementing SituationAwarenessModel
    """
    return ModelRegistry.get(backend, config, fallback_to_mock)


# =============================================================================
# Auto-registration of known backends
# =============================================================================

def _register_default_backends():
    """Register default backends on module import."""

    # Register mock adapter factory
    def mock_factory(**config):
        from ..stgnn import MockSTGNN
        from ..config import STGNNConfig

        stgnn_config = STGNNConfig(
            hidden_dim=config.get("hidden_dim", 128),
            num_layers=config.get("num_layers", 3),
            temporal_window=config.get("temporal_window", 12),
            num_heads=config.get("num_heads", 4),
            dropout=config.get("dropout", 0.1),
        )
        return MockSTGNNAdapter(MockSTGNN(stgnn_config))

    ModelRegistry.register("mock", factory=mock_factory)

    # Register new PyG GAT backend (from backends/)
    try:
        from ..backends import PyGGATModel

        def pyg_gat_factory(**config):
            return PyGGATModel(**config)

        ModelRegistry.register("pyg-gat", factory=pyg_gat_factory)
        logger.info("Registered PyG-GAT backend (new implementation)")
    except ImportError as e:
        logger.debug(f"PyG-GAT backend not available: {e}")

    # Register Graph Transformer backend
    try:
        from ..backends import GraphTransformerModel

        def graph_transformer_factory(**config):
            return GraphTransformerModel(**config)

        ModelRegistry.register("graph-transformer", factory=graph_transformer_factory)
        logger.info("Registered Graph Transformer backend")
    except ImportError as e:
        logger.debug(f"Graph Transformer backend not available: {e}")

    # Register ONNX inference backend
    try:
        from ..backends import ONNXInferenceModel

        def onnx_factory(**config):
            return ONNXInferenceModel(**config)

        ModelRegistry.register("onnx", factory=onnx_factory)
        logger.info("Registered ONNX inference backend")
    except ImportError as e:
        logger.debug(f"ONNX backend not available: {e}")


# Run auto-registration
_register_default_backends()
