"""
Registries for Modality Encoders and Fusion Strategies.

Provides:
- Registration mechanism for encoders and fusion strategies
- Configuration-driven instantiation
- Automatic fallback to mock implementations
"""

import logging
from typing import Any, Callable, Dict, List, Optional, Type

from .base import (
    BaseFusionStrategy,
    BaseModalityEncoder,
    FusedEmbedding,
    FusionConfig,
    FusionStrategy,
    FusionType,
    ModalityEmbedding,
    ModalityEncoder,
    ModalityType,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Encoder Registry
# =============================================================================


class EncoderRegistry:
    """
    Registry for modality encoder implementations.

    Usage:
        # Register a new encoder
        EncoderRegistry.register("vision-yolo", VisionYOLOEncoder)

        # Get an encoder instance
        encoder = EncoderRegistry.get("vision-yolo", config={...})

        # List available encoders
        encoders = EncoderRegistry.list_encoders()
    """

    _encoders: Dict[str, Type[ModalityEncoder]] = {}
    _factories: Dict[str, Callable[..., ModalityEncoder]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        encoder_class: Optional[Type[ModalityEncoder]] = None,
        factory: Optional[Callable[..., ModalityEncoder]] = None,
    ) -> None:
        """Register an encoder."""
        if encoder_class is not None:
            cls._encoders[name] = encoder_class
            logger.info(f"Registered encoder: {name}")
        if factory is not None:
            cls._factories[name] = factory
            logger.info(f"Registered encoder factory: {name}")

    @classmethod
    def get(
        cls,
        name: str,
        config: Optional[Dict[str, Any]] = None,
        fallback_to_mock: bool = True,
    ) -> ModalityEncoder:
        """Get an encoder instance."""
        config = config or {}

        if name in cls._factories:
            try:
                return cls._factories[name](**config)
            except Exception as e:
                logger.warning(f"Factory for {name} failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(name, config)
                raise

        if name in cls._encoders:
            try:
                return cls._encoders[name](**config)
            except Exception as e:
                logger.warning(f"Encoder {name} initialization failed: {e}")
                if fallback_to_mock:
                    return cls._get_mock(name, config)
                raise

        if fallback_to_mock:
            logger.warning(f"Encoder '{name}' not found, using mock")
            return cls._get_mock(name, config)

        raise ValueError(f"Encoder '{name}' not registered. Available: {cls.list_encoders()}")

    @classmethod
    def _get_mock(cls, name: str, config: Dict[str, Any]) -> ModalityEncoder:
        """Create a mock encoder."""
        # Infer modality type from name
        modality_type = ModalityType.CUSTOM
        if "vision" in name.lower():
            modality_type = ModalityType.VISION
        elif "nlp" in name.lower() or "text" in name.lower():
            modality_type = ModalityType.NLP
        elif "time" in name.lower() or "series" in name.lower():
            modality_type = ModalityType.TIME_SERIES
        elif "topology" in name.lower() or "graph" in name.lower():
            modality_type = ModalityType.TOPOLOGY

        return MockEncoder(
            modality_name=f"mock-{name}",
            modality_type=modality_type,
            output_dim=config.get("output_dim", 256),
        )

    @classmethod
    def list_encoders(cls) -> List[str]:
        """List all registered encoders."""
        return list(set(cls._encoders.keys()) | set(cls._factories.keys()))

    @classmethod
    def clear(cls) -> None:
        """Clear all registered encoders."""
        cls._encoders.clear()
        cls._factories.clear()


# =============================================================================
# Fusion Registry
# =============================================================================


class FusionRegistry:
    """
    Registry for fusion strategy implementations.

    Usage:
        # Register a new strategy
        FusionRegistry.register("attention", AttentionFusion)

        # Get a strategy instance
        strategy = FusionRegistry.get("attention", config={...})

        # List available strategies
        strategies = FusionRegistry.list_strategies()
    """

    _strategies: Dict[str, Type[FusionStrategy]] = {}
    _factories: Dict[str, Callable[..., FusionStrategy]] = {}

    @classmethod
    def register(
        cls,
        name: str,
        strategy_class: Optional[Type[FusionStrategy]] = None,
        factory: Optional[Callable[..., FusionStrategy]] = None,
    ) -> None:
        """Register a fusion strategy."""
        if strategy_class is not None:
            cls._strategies[name] = strategy_class
            logger.info(f"Registered fusion strategy: {name}")
        if factory is not None:
            cls._factories[name] = factory
            logger.info(f"Registered fusion factory: {name}")

    @classmethod
    def get(
        cls,
        name: str,
        config: Optional[Dict[str, Any]] = None,
        fallback_to_concat: bool = True,
    ) -> FusionStrategy:
        """Get a fusion strategy instance."""
        config = config or {}

        if name in cls._factories:
            try:
                return cls._factories[name](**config)
            except Exception as e:
                logger.warning(f"Factory for {name} failed: {e}")
                if fallback_to_concat:
                    return ConcatFusion(FusionConfig(**config) if config else FusionConfig())
                raise

        if name in cls._strategies:
            try:
                fusion_config = FusionConfig(**config) if config else FusionConfig()
                return cls._strategies[name](fusion_config)
            except Exception as e:
                logger.warning(f"Strategy {name} initialization failed: {e}")
                if fallback_to_concat:
                    return ConcatFusion(FusionConfig(**config) if config else FusionConfig())
                raise

        if fallback_to_concat:
            logger.warning(f"Strategy '{name}' not found, using concat")
            return ConcatFusion(FusionConfig(**config) if config else FusionConfig())

        raise ValueError(f"Strategy '{name}' not registered. Available: {cls.list_strategies()}")

    @classmethod
    def list_strategies(cls) -> List[str]:
        """List all registered strategies."""
        return list(set(cls._strategies.keys()) | set(cls._factories.keys()))

    @classmethod
    def clear(cls) -> None:
        """Clear all registered strategies."""
        cls._strategies.clear()
        cls._factories.clear()


# =============================================================================
# Mock Implementations
# =============================================================================


class MockEncoder(BaseModalityEncoder):
    """Mock encoder for testing and fallback."""

    def __init__(
        self,
        modality_name: str = "mock-encoder",
        modality_type: ModalityType = ModalityType.CUSTOM,
        output_dim: int = 256,
    ):
        super().__init__(
            modality_name=modality_name,
            modality_type=modality_type,
            output_dim=output_dim,
            is_mock=True,
        )

    def encode(self, input_data: Any, **kwargs) -> ModalityEmbedding:
        """Generate mock embedding."""
        import numpy as np

        # Generate deterministic mock embedding based on input
        if hasattr(input_data, "__len__"):
            seed = len(input_data) % 1000
        else:
            seed = hash(str(input_data)) % 1000

        np.random.seed(seed)
        embedding = np.random.randn(self.output_dim).astype(np.float32)
        # Normalize
        embedding = embedding / (np.linalg.norm(embedding) + 1e-8)

        return ModalityEmbedding(
            embedding=embedding,
            modality=self.modality_type,
            confidence=0.5,  # Low confidence for mock
            metadata={"mock": True},
        )

    def get_confidence(self, input_data: Any) -> float:
        return 0.5


class ConcatFusion(BaseFusionStrategy):
    """
    Simple concatenation fusion strategy.

    Fast and straightforward, but produces high-dimensional output.
    """

    def __init__(self, config: Optional[FusionConfig] = None):
        config = config or FusionConfig()
        # Output dim is sum of all modality dims (unknown at init, set dynamically)
        super().__init__(
            name="concat",
            fusion_type=FusionType.CONCAT,
            output_dim=config.output_dim,  # Will be adjusted in fuse()
            requires_training=False,
            config=config,
        )

    def fuse(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Optional[Dict[ModalityType, float]] = None,
    ) -> FusedEmbedding:
        """Concatenate all embeddings."""
        import numpy as np

        if not embeddings:
            raise ValueError("No embeddings to fuse")

        # Compute weights
        if weights is None:
            weights = self.compute_weights(embeddings)

        # Concatenate embeddings
        sorted_modalities = sorted(embeddings.keys(), key=lambda m: m.value)
        embedding_list = [embeddings[m].embedding for m in sorted_modalities]
        fused = np.concatenate(embedding_list, axis=-1)

        # Compute overall confidence
        overall_confidence = self._aggregate_confidence(embeddings, weights)

        return FusedEmbedding(
            embedding=fused,
            source_modalities=sorted_modalities,
            modality_weights=weights,
            overall_confidence=overall_confidence,
            metadata={"fusion_type": "concat"},
        )


# =============================================================================
# Convenience Functions
# =============================================================================


def get_encoder(
    name: str,
    config: Optional[Dict[str, Any]] = None,
    fallback_to_mock: bool = True,
) -> ModalityEncoder:
    """Get a modality encoder by name."""
    return EncoderRegistry.get(name, config, fallback_to_mock)


def get_fusion_strategy(
    name: str = "concat",
    config: Optional[Dict[str, Any]] = None,
    fallback_to_concat: bool = True,
) -> FusionStrategy:
    """Get a fusion strategy by name."""
    return FusionRegistry.get(name, config, fallback_to_concat)


# =============================================================================
# Auto-registration
# =============================================================================


def _register_default_backends():
    """Register default backends on module import."""

    # Register concat fusion (always available)
    FusionRegistry.register("concat", ConcatFusion)

    # Register mock encoders for each modality
    for modality in ModalityType:
        name = f"mock-{modality.value}"
        EncoderRegistry.register(
            name,
            factory=lambda mt=modality, **config: MockEncoder(
                modality_name=f"mock-{mt.value}",
                modality_type=mt,
                output_dim=config.get("output_dim", 256),
            ),
        )


# Run auto-registration
_register_default_backends()
