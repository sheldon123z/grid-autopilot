"""
Gated Multi-Modal Fusion Strategy.

Uses learned gates to selectively include modalities based on input.

Advantages:
- Dynamic modality selection
- Handles missing modalities gracefully
- Reduces noise from unreliable modalities
- Interpretable gating decisions

Disadvantages:
- Requires training
- Can suppress useful modalities if not trained properly
- More parameters than simple fusion

Architecture:
    For each modality m:
        gate_score = sigmoid(W_gate @ embedding_m + b_gate)
        gated_embedding = gate_score * embedding_m
    fused = sum(gated_embeddings) + Projection

Usage:
    fusion = GatedFusion(
        output_dim=512,
        gate_threshold=0.3,
        config=config,
    )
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


class GatedFusion(BaseFusionStrategy):
    """
    Gated fusion with learnable selection.

    Each modality gets a gate score that determines its contribution.
    Gates are computed dynamically based on input quality/confidence.
    """

    def __init__(
        self,
        output_dim: int = 512,
        gate_threshold: float = 0.3,
        config: Optional[FusionConfig] = None,
        use_confidence_gates: bool = True,
    ):
        """
        Initialize gated fusion.

        Args:
            output_dim: Target dimension for fused output
            gate_threshold: Minimum gate value to include modality
            config: Fusion configuration
            use_confidence_gates: If True, use confidence scores as gates
        """
        super().__init__(
            name="gated-fusion",
            fusion_type=FusionType.GATED,
            output_dim=output_dim,
            requires_training=not use_confidence_gates,
            config=config,
        )
        self.gate_threshold = gate_threshold
        self.use_confidence_gates = use_confidence_gates

        # Gating network parameters (for production, these should be learned)
        self._gate_networks = {}  # modality -> (W, b)
        self._projection_matrices = {}  # modality -> projection
        self._output_projection = None
        self._rng = np.random.RandomState(seed=42)

    def fuse(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Optional[Dict[ModalityType, float]] = None,
    ) -> FusedEmbedding:
        """
        Fuse modality embeddings using gating mechanism.

        Args:
            embeddings: Dict of modality embeddings
            weights: Optional manual weights (overrides learned gates)

        Returns:
            FusedEmbedding with gated representation
        """
        if not embeddings:
            raise ValueError("No embeddings provided for fusion")

        # Sort modalities for consistency
        sorted_modalities = sorted(embeddings.keys(), key=lambda m: m.value)

        # Compute gate scores
        gate_scores = {}
        for modality in sorted_modalities:
            if weights is not None:
                # Use provided weights
                gate_scores[modality] = weights[modality]
            elif self.use_confidence_gates:
                # Use confidence as gate score
                gate_scores[modality] = embeddings[modality].confidence
            else:
                # Compute learned gate score
                gate_scores[modality] = self._compute_gate_score(
                    embeddings[modality], modality
                )

        # Apply threshold filtering
        active_modalities = [
            m for m in sorted_modalities
            if gate_scores[m] >= self.gate_threshold
        ]

        if not active_modalities:
            # No modality passed threshold, use all with low confidence
            logger.warning(
                f"No modality passed gate threshold {self.gate_threshold}, "
                f"using all modalities"
            )
            active_modalities = sorted_modalities
            # Reset gate scores to equal weights
            gate_scores = {m: 1.0 / len(sorted_modalities) for m in sorted_modalities}

        # Normalize gate scores for active modalities
        total_gate_score = sum(gate_scores[m] for m in active_modalities)
        normalized_gates = {
            m: gate_scores[m] / total_gate_score
            for m in active_modalities
        }

        # Project and gate each modality
        gated_embeddings = []
        for modality in active_modalities:
            emb = embeddings[modality].embedding
            gate = normalized_gates[modality]

            # Project to common dimension
            projected = self._project_embedding(emb, modality)

            # Apply gate
            gated = projected * gate

            gated_embeddings.append(gated)

        # Sum gated embeddings
        if embeddings[active_modalities[0]].is_batched:
            fused = np.sum(np.stack(gated_embeddings, axis=0), axis=0)
        else:
            fused = np.sum(np.stack(gated_embeddings, axis=0), axis=0)

        # Final projection to output dimension
        fused = self._project_to_output(fused)

        # Compute overall confidence from active modalities
        overall_confidence = sum(
            embeddings[m].confidence * normalized_gates[m]
            for m in active_modalities
        )

        return FusedEmbedding(
            embedding=fused,
            source_modalities=active_modalities,
            modality_weights=normalized_gates,
            overall_confidence=overall_confidence,
            metadata={
                "fusion_type": self.fusion_type.value,
                "gate_threshold": self.gate_threshold,
                "all_gate_scores": gate_scores,
                "active_modalities": [m.value for m in active_modalities],
                "filtered_modalities": [
                    m.value for m in sorted_modalities
                    if m not in active_modalities
                ],
            },
        )

    def _compute_gate_score(
        self,
        embedding: ModalityEmbedding,
        modality: ModalityType,
    ) -> float:
        """
        Compute learned gate score for a modality.

        Gate = sigmoid(W @ embedding + b)

        Args:
            embedding: Modality embedding
            modality: Modality type

        Returns:
            Gate score in [0, 1]
        """
        # Lazy initialization of gate network
        if modality not in self._gate_networks:
            emb_dim = embedding.dim
            # Initialize gate parameters: W (emb_dim, 1), b (1,)
            W = self._rng.randn(emb_dim, 1) * 0.02
            b = np.zeros(1)
            self._gate_networks[modality] = (W, b)

        W, b = self._gate_networks[modality]

        # Compute gate score
        emb = embedding.embedding
        if embedding.is_batched:
            # Average over batch dimension
            emb = np.mean(emb, axis=0)

        score = emb @ W + b
        gate = self._sigmoid(score[0])

        return float(gate)

    def _project_embedding(
        self,
        embedding: np.ndarray,
        modality: ModalityType,
    ) -> np.ndarray:
        """Project modality embedding to common dimension."""
        input_dim = embedding.shape[-1]

        # Lazy initialization of projection matrix
        if modality not in self._projection_matrices:
            proj = self._rng.randn(input_dim, self._output_dim) * 0.02
            self._projection_matrices[modality] = proj

        proj_matrix = self._projection_matrices[modality]

        if len(embedding.shape) == 2:
            return embedding @ proj_matrix
        else:
            return embedding @ proj_matrix

    def _project_to_output(self, fused: np.ndarray) -> np.ndarray:
        """Final projection to output dimension (identity if already correct)."""
        if fused.shape[-1] == self._output_dim:
            return fused

        # Initialize output projection if needed
        if self._output_projection is None:
            input_dim = fused.shape[-1]
            self._output_projection = self._rng.randn(input_dim, self._output_dim) * 0.02

        if len(fused.shape) == 2:
            return fused @ self._output_projection
        else:
            return fused @ self._output_projection

    def _sigmoid(self, x: float) -> float:
        """Sigmoid activation."""
        return 1.0 / (1.0 + np.exp(-x))


def create_gated_fusion(
    output_dim: int = 512,
    gate_threshold: float = 0.3,
    use_confidence_gates: bool = True,
    config: Optional[FusionConfig] = None,
) -> GatedFusion:
    """
    Factory function for gated fusion.

    Args:
        output_dim: Output dimension
        gate_threshold: Minimum gate value to include modality
        use_confidence_gates: If True, use confidence scores instead of learned gates
        config: Fusion configuration

    Returns:
        GatedFusion instance
    """
    return GatedFusion(
        output_dim=output_dim,
        gate_threshold=gate_threshold,
        config=config,
        use_confidence_gates=use_confidence_gates,
    )
