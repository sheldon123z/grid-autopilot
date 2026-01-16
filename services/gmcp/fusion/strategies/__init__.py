"""
Multi-Modal Fusion Strategies.

This module provides various fusion strategies for combining
multiple modality embeddings into a unified representation.

Available Strategies:
- ConcatFusion: Simple concatenation
- AttentionFusion: Multi-head cross-modal attention
- GatedFusion: Learnable gating mechanism

Usage:
    from services.gmcp.fusion.strategies import (
        create_concat_fusion,
        create_attention_fusion,
        create_gated_fusion,
    )

    # Create fusion strategy
    fusion = create_attention_fusion(output_dim=512, num_heads=4)

    # Fuse embeddings
    embeddings = {
        ModalityType.VISION: vision_embedding,
        ModalityType.NLP: nlp_embedding,
    }
    result = fusion.fuse(embeddings)
"""

from .attention_fusion import AttentionFusion, create_attention_fusion
from .concat_fusion import ConcatFusion, create_concat_fusion
from .gated_fusion import GatedFusion, create_gated_fusion

__all__ = [
    # Classes
    "ConcatFusion",
    "AttentionFusion",
    "GatedFusion",
    # Factory functions
    "create_concat_fusion",
    "create_attention_fusion",
    "create_gated_fusion",
]
