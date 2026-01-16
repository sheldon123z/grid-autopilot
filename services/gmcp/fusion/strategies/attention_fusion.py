"""
Attention-Based Multi-Modal Fusion Strategy.

Uses cross-modal attention to learn importance weights between modalities.

Advantages:
- Learns cross-modal interactions
- Interpretable attention weights
- Dynamic weighting based on input
- Compact output dimension

Disadvantages:
- Requires training
- More computational cost
- Needs diverse training data

Architecture:
    For each modality m:
        Q_m, K_m, V_m = Linear(embedding_m)
        attention_scores = softmax(Q_m @ K_all^T / sqrt(d))
        output_m = attention_scores @ V_all
    fused = concat([output_1, output_2, ...]) + Projection

Usage:
    fusion = AttentionFusion(
        output_dim=512,
        num_heads=4,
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


class AttentionFusion(BaseFusionStrategy):
    """
    Cross-modal attention fusion.

    Uses multi-head attention to compute weighted combinations
    of modality embeddings with learned Q, K, V projections.

    For production use, the QKV matrices should be trained.
    Currently uses fixed random initialization.
    """

    def __init__(
        self,
        output_dim: int = 512,
        num_heads: int = 4,
        dropout: float = 0.1,
        config: Optional[FusionConfig] = None,
    ):
        """
        Initialize attention-based fusion.

        Args:
            output_dim: Target dimension for fused output
            num_heads: Number of attention heads
            dropout: Dropout rate (not used in inference)
            config: Fusion configuration
        """
        super().__init__(
            name="attention-fusion",
            fusion_type=FusionType.ATTENTION,
            output_dim=output_dim,
            requires_training=True,
            config=config,
        )
        self.num_heads = num_heads
        self.dropout = dropout
        self.head_dim = output_dim // num_heads

        if output_dim % num_heads != 0:
            raise ValueError(
                f"output_dim ({output_dim}) must be divisible by num_heads ({num_heads})"
            )

        # Initialize projection matrices (for production, these should be learned)
        self._init_parameters()

    def _init_parameters(self):
        """Initialize QKV projection matrices."""
        # For production, these would be nn.Parameter in PyTorch
        # For now, use fixed random initialization
        seed = 42
        rng = np.random.RandomState(seed)

        # We'll initialize these lazily when we see the first embeddings
        self._q_proj = {}  # modality -> projection matrix
        self._k_proj = {}
        self._v_proj = {}
        self._output_proj = None
        self._rng = rng

    def fuse(
        self,
        embeddings: Dict[ModalityType, ModalityEmbedding],
        weights: Optional[Dict[ModalityType, float]] = None,
    ) -> FusedEmbedding:
        """
        Fuse modality embeddings using multi-head attention.

        Args:
            embeddings: Dict of modality embeddings
            weights: Optional manual weights (overrides learned attention)

        Returns:
            FusedEmbedding with attention-weighted representation
        """
        if not embeddings:
            raise ValueError("No embeddings provided for fusion")

        # Sort modalities for consistency
        sorted_modalities = sorted(embeddings.keys(), key=lambda m: m.value)

        # Lazy initialization of projection matrices
        for modality in sorted_modalities:
            if modality not in self._q_proj:
                emb_dim = embeddings[modality].dim
                self._init_modality_projections(modality, emb_dim)

        # Compute multi-head attention
        attended_embeddings = []
        attention_weights_per_modality = {}

        for query_modality in sorted_modalities:
            # Get query embedding
            q_emb = embeddings[query_modality].embedding

            # Compute attention over all modalities
            attended, attn_weights = self._compute_cross_modal_attention(
                query_embedding=q_emb,
                query_modality=query_modality,
                all_embeddings=embeddings,
                sorted_modalities=sorted_modalities,
            )

            attended_embeddings.append(attended)
            attention_weights_per_modality[query_modality] = attn_weights

        # Concatenate attended embeddings
        if embeddings[sorted_modalities[0]].is_batched:
            concatenated = np.concatenate(attended_embeddings, axis=1)
        else:
            concatenated = np.concatenate(attended_embeddings, axis=0)

        # Project to output dimension
        fused = self._project_to_output(concatenated)

        # Average attention weights for interpretability
        avg_attention = self._average_attention_weights(attention_weights_per_modality)

        # Compute overall confidence
        if weights is None:
            weights = avg_attention  # Use attention as weights

        overall_confidence = self._aggregate_confidence(embeddings, weights)

        return FusedEmbedding(
            embedding=fused,
            source_modalities=sorted_modalities,
            modality_weights=avg_attention,
            overall_confidence=overall_confidence,
            metadata={
                "fusion_type": self.fusion_type.value,
                "num_heads": self.num_heads,
                "attention_weights": attention_weights_per_modality,
            },
        )

    def _init_modality_projections(self, modality: ModalityType, input_dim: int):
        """Initialize Q, K, V projections for a modality."""
        # Q, K, V projections: (input_dim, output_dim)
        self._q_proj[modality] = self._rng.randn(input_dim, self._output_dim) * 0.02
        self._k_proj[modality] = self._rng.randn(input_dim, self._output_dim) * 0.02
        self._v_proj[modality] = self._rng.randn(input_dim, self._output_dim) * 0.02

    def _compute_cross_modal_attention(
        self,
        query_embedding: np.ndarray,
        query_modality: ModalityType,
        all_embeddings: Dict[ModalityType, ModalityEmbedding],
        sorted_modalities: list,
    ) -> tuple[np.ndarray, Dict[ModalityType, float]]:
        """
        Compute cross-modal attention for one query modality.

        Args:
            query_embedding: Embedding to use as query
            query_modality: Modality type of query
            all_embeddings: All available modality embeddings
            sorted_modalities: Sorted list of modality keys

        Returns:
            (attended_output, attention_weights_dict)
        """
        # Project query: (batch, output_dim) or (output_dim,)
        is_batched = len(query_embedding.shape) == 2
        q = query_embedding @ self._q_proj[query_modality]

        # Reshape for multi-head: (batch, num_heads, head_dim) or (num_heads, head_dim)
        if is_batched:
            batch_size = q.shape[0]
            q = q.reshape(batch_size, self.num_heads, self.head_dim)
        else:
            q = q.reshape(self.num_heads, self.head_dim)

        # Collect keys and values from all modalities
        keys = []
        values = []

        for modality in sorted_modalities:
            emb = all_embeddings[modality].embedding
            k = emb @ self._k_proj[modality]
            v = emb @ self._v_proj[modality]

            # Reshape for multi-head
            if is_batched:
                k = k.reshape(batch_size, self.num_heads, self.head_dim)
                v = v.reshape(batch_size, self.num_heads, self.head_dim)
            else:
                k = k.reshape(self.num_heads, self.head_dim)
                v = v.reshape(self.num_heads, self.head_dim)

            keys.append(k)
            values.append(v)

        # Stack: (num_modalities, batch, num_heads, head_dim) or (num_modalities, num_heads, head_dim)
        if is_batched:
            keys = np.stack(keys, axis=0)  # (num_mod, batch, heads, dim)
            values = np.stack(values, axis=0)
        else:
            keys = np.stack(keys, axis=0)  # (num_mod, heads, dim)
            values = np.stack(values, axis=0)

        # Compute attention scores: Q @ K^T / sqrt(d)
        # q: (batch, heads, dim) or (heads, dim)
        # keys: (num_mod, batch, heads, dim) or (num_mod, heads, dim)

        if is_batched:
            # Expand q: (1, batch, heads, dim)
            q_exp = q[np.newaxis, :, :, :]
            # Compute dot product: (num_mod, batch, heads)
            scores = np.sum(q_exp * keys, axis=-1) / np.sqrt(self.head_dim)
            # Average over heads: (num_mod, batch)
            scores = np.mean(scores, axis=-1)
            # Average over batch: (num_mod,)
            scores = np.mean(scores, axis=-1)
        else:
            # Expand q: (1, heads, dim)
            q_exp = q[np.newaxis, :, :]
            # Compute dot product: (num_mod, heads)
            scores = np.sum(q_exp * keys, axis=-1) / np.sqrt(self.head_dim)
            # Average over heads: (num_mod,)
            scores = np.mean(scores, axis=-1)

        # Softmax over modalities
        attention_weights = self._softmax(scores)

        # Weighted sum of values
        # attention_weights: (num_mod,)
        # values: (num_mod, batch, heads, dim) or (num_mod, heads, dim)

        if is_batched:
            # Reshape attention: (num_mod, 1, 1, 1)
            attn_reshaped = attention_weights[:, np.newaxis, np.newaxis, np.newaxis]
            # Weighted sum: (batch, heads, dim)
            attended = np.sum(attn_reshaped * values, axis=0)
            # Reshape back: (batch, output_dim)
            attended = attended.reshape(batch_size, self._output_dim)
        else:
            # Reshape attention: (num_mod, 1, 1)
            attn_reshaped = attention_weights[:, np.newaxis, np.newaxis]
            # Weighted sum: (heads, dim)
            attended = np.sum(attn_reshaped * values, axis=0)
            # Reshape back: (output_dim,)
            attended = attended.reshape(self._output_dim)

        # Convert attention weights to dict
        attention_dict = {
            modality: float(attention_weights[i])
            for i, modality in enumerate(sorted_modalities)
        }

        return attended, attention_dict

    def _project_to_output(self, concatenated: np.ndarray) -> np.ndarray:
        """Final projection to output dimension."""
        # Concatenated has shape (batch, num_modalities * output_dim) or (num_modalities * output_dim,)
        input_dim = concatenated.shape[-1]

        if self._output_proj is None:
            # Initialize output projection
            self._output_proj = self._rng.randn(input_dim, self._output_dim) * 0.02

        if len(concatenated.shape) == 2:
            return concatenated @ self._output_proj
        else:
            return concatenated @ self._output_proj

    def _softmax(self, scores: np.ndarray) -> np.ndarray:
        """Stable softmax."""
        exp_scores = np.exp(scores - np.max(scores))
        return exp_scores / np.sum(exp_scores)

    def _average_attention_weights(
        self,
        attention_per_modality: Dict[ModalityType, Dict[ModalityType, float]],
    ) -> Dict[ModalityType, float]:
        """Average attention weights across all query modalities."""
        # Each modality as query produces attention over all modalities
        # Average these to get overall importance of each modality

        all_modalities = list(attention_per_modality.keys())
        avg_weights = {}

        for target_modality in all_modalities:
            # Average attention received by target_modality from all queries
            weights = [
                attention_per_modality[query_mod].get(target_modality, 0.0)
                for query_mod in all_modalities
            ]
            avg_weights[target_modality] = float(np.mean(weights))

        # Normalize
        total = sum(avg_weights.values())
        if total > 0:
            avg_weights = {m: w / total for m, w in avg_weights.items()}

        return avg_weights


def create_attention_fusion(
    output_dim: int = 512,
    num_heads: int = 4,
    dropout: float = 0.1,
    config: Optional[FusionConfig] = None,
) -> AttentionFusion:
    """
    Factory function for attention-based fusion.

    Args:
        output_dim: Output dimension
        num_heads: Number of attention heads
        dropout: Dropout rate
        config: Fusion configuration

    Returns:
        AttentionFusion instance
    """
    return AttentionFusion(
        output_dim=output_dim,
        num_heads=num_heads,
        dropout=dropout,
        config=config,
    )
