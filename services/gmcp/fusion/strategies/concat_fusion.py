"""
Concatenation-Based Fusion Strategy.

The simplest fusion approach: concatenate all modality embeddings.

Advantages:
- Simple, no parameters
- Preserves all information
- Fast inference

Disadvantages:
- Output dimension grows with modalities
- No cross-modal interactions
- Equal importance to all modalities

Usage:
    fusion = ConcatFusion(output_dim=512)
    result = fusion.fuse(embeddings)
"""

import logging
from typing import Dict, Optional

import numpy as np

from ..framework.base import (
    BaseFusionStrategy,
    FusedEmbedding,
    FusionConfig,
    FusionType,
    ModalityEmbedding,
    ModalityType,
)

logger = logging.getLogger(__name__)


class ConcatFusion(BaseFusionStrategy):
    """
    Simple concatenation fusion.

    Concatenates all modality embeddings along the feature dimension.
    Optionally projects to a common dimension if needed.
    """

    def __init__(
        self,
        output_dim: int = 512,
        config: Optional[FusionConfig] = None,
        use_projection: bool = True,
    ):
        """
        Initialize concatenation fusion.

        Args:
            output_dim: Target dimension for fused output
            config: Fusion configuration
            use_projection: If True, project concatenated result to output_dim
        """
        super().__init__(
            name="concat-fusion",
            fusion_type=FusionType.CONCAT,
            output_dim=output_dim,
            requires_training=False,
            config=config,
        )
        self.use_projection = use_projection

    def fuse(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Optional[Dict[ModalityType, float]] = None,
    ) -> FusedEmbedding:
        """
        Concatenate modality embeddings.

        Args:
            embeddings: Dict of modality embeddings
            weights: Optional weights (used only for confidence calculation)

        Returns:
            FusedEmbedding with concatenated representation
        """
        if not embeddings:
            raise ValueError("No embeddings provided for fusion")

        # Sort modalities for consistent ordering
        sorted_modalities = sorted(embeddings.keys(), key=lambda m: m.value)

        # Extract embeddings in sorted order
        emb_list = [embeddings[m].embedding for m in sorted_modalities]

        # Handle batched vs unbatched
        if embeddings[sorted_modalities[0]].is_batched:
            concatenated = np.concatenate(emb_list, axis=1)
        else:
            concatenated = np.concatenate(emb_list, axis=0)

        # Project to output dimension if needed
        if self.use_projection:
            concatenated = self._project_to_output_dim(concatenated)

        # Compute modality weights for interpretability
        if weights is None:
            weights = self.compute_weights(embeddings)

        # Aggregate confidence
        overall_confidence = self._aggregate_confidence(embeddings, weights)

        return FusedEmbedding(
            embedding=concatenated,
            source_modalities=sorted_modalities,
            modality_weights=weights,
            overall_confidence=overall_confidence,
            metadata={
                "fusion_type": self.fusion_type.value,
                "concat_dim": concatenated.shape[-1],
                "projected": self.use_projection,
            },
        )

    def _project_to_output_dim(self, concatenated: np.ndarray) -> np.ndarray:
        """
        Project concatenated embeddings to output dimension.

        Uses simple linear projection (random projection for now).
        In production, this would use a learned projection matrix.
        """
        input_dim = concatenated.shape[-1]

        if input_dim == self._output_dim:
            return concatenated

        # Random projection matrix (orthogonal for stability)
        # In production, this would be learned or identity-padded
        if hasattr(self, "_projection_matrix"):
            proj_matrix = self._projection_matrix
        else:
            # Initialize random projection
            rng = np.random.RandomState(seed=42)
            proj_matrix = rng.randn(input_dim, self._output_dim)
            # Orthogonalize
            proj_matrix, _ = np.linalg.qr(proj_matrix)
            self._projection_matrix = proj_matrix

        # Project
        if len(concatenated.shape) == 2:
            # Batched
            return concatenated @ proj_matrix
        else:
            # Unbatched
            return concatenated @ proj_matrix


def create_concat_fusion(
    output_dim: int = 512,
    use_projection: bool = True,
    config: Optional[FusionConfig] = None,
) -> ConcatFusion:
    """
    Factory function for concatenation fusion.

    Args:
        output_dim: Output dimension
        use_projection: Whether to project concatenated result
        config: Fusion configuration

    Returns:
        ConcatFusion instance
    """
    return ConcatFusion(
        output_dim=output_dim,
        config=config,
        use_projection=use_projection,
    )
