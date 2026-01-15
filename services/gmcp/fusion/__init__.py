"""
Multi-Modal Fusion Framework - Unified embedding space with pluggable strategies.

This framework provides:
- Protocol definitions for modality encoders
- Pluggable fusion strategies (attention, concat, gated, etc.)
- Unified embedding space for cross-modal learning
- Configuration-driven fusion selection

Usage:
    from fusion import get_encoder, get_fusion_strategy

    # Get vision encoder
    vision_encoder = get_encoder("vision-embedding")

    # Encode diagram
    vision_embedding = vision_encoder.encode(VisionInput(detections=...))

    # Get fusion strategy
    fusion = get_fusion_strategy("attention")

    # Fuse multiple modalities
    fused = fusion.fuse({
        ModalityType.VISION: vision_embedding,
        ModalityType.NLP: nlp_embedding,
    })
"""

from .framework.base import (
    ModalityEncoder,
    FusionStrategy,
    ModalityEmbedding,
    FusedEmbedding,
    FusionConfig,
    ModalityType,
    FusionType,
    BaseModalityEncoder,
    BaseFusionStrategy,
)
from .framework.registry import (
    EncoderRegistry,
    FusionRegistry,
    get_encoder,
    get_fusion_strategy,
)

# Import encoders to trigger registration
from .encoders.vision_embedding import (
    VisionEmbeddingEncoder,
    VisionInput,
    SymbolFeatures,
)

# Register vision embedding encoder
EncoderRegistry.register(
    "vision-embedding",
    factory=lambda **config: VisionEmbeddingEncoder(
        output_dim=config.get("output_dim", 256),
        aggregation_strategy=config.get("aggregation_strategy", "attention"),
    ),
)

__all__ = [
    # Protocols
    "ModalityEncoder",
    "FusionStrategy",
    # Enums
    "ModalityType",
    "FusionType",
    # Base classes
    "BaseModalityEncoder",
    "BaseFusionStrategy",
    # Data types
    "ModalityEmbedding",
    "FusedEmbedding",
    "FusionConfig",
    # Registries
    "EncoderRegistry",
    "FusionRegistry",
    # Convenience functions
    "get_encoder",
    "get_fusion_strategy",
    # Encoders
    "VisionEmbeddingEncoder",
    "VisionInput",
    "SymbolFeatures",
]
