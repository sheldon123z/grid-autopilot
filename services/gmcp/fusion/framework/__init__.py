"""
Fusion Framework - Core protocols and registries.
"""

from .base import (FusedEmbedding, FusionConfig, FusionStrategy,
                   ModalityEmbedding, ModalityEncoder)
from .registry import (EncoderRegistry, FusionRegistry, get_encoder,
                       get_fusion_strategy)

__all__ = [
    "ModalityEncoder",
    "FusionStrategy",
    "ModalityEmbedding",
    "FusedEmbedding",
    "FusionConfig",
    "EncoderRegistry",
    "FusionRegistry",
    "get_encoder",
    "get_fusion_strategy",
]
