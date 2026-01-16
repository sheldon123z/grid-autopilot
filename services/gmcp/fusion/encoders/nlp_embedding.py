"""
NLP Embedding Encoder for Multi-Modal Fusion.

Converts text inputs (alarm descriptions, operator comments, log messages)
to embeddings compatible with the fusion framework.

Supported Backends:
1. BERT/RoBERTa from HuggingFace Transformers
2. Sentence-BERT for semantic similarity
3. Word2Vec/GloVe with pooling
4. Mock (random embeddings for testing)

Design:
- Handles variable-length text sequences
- Produces fixed-dimensional embeddings (256-D by default)
- Confidence scoring based on:
  * Text quality (length, punctuation, completeness)
  * Model prediction uncertainty
  * Domain relevance

Usage:
    # With BERT backend
    encoder = NLPEmbeddingEncoder(
        model_name="bert-base-chinese",
        output_dim=256,
    )

    text = "主变压器保护动作，110kV母线失压"
    embedding = encoder.encode(text)
    print(f"Embedding: {embedding.embedding.shape}")
    print(f"Confidence: {embedding.confidence:.3f}")
"""

import logging
from typing import Any, Dict, List, Optional

import numpy as np

from ..framework.base import (
    BaseModalityEncoder,
    ModalityEmbedding,
    ModalityType,
)

logger = logging.getLogger(__name__)

# Try importing transformers
try:
    from transformers import AutoModel, AutoTokenizer
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("Transformers not available, using mock NLP encoder")


class NLPEmbeddingEncoder(BaseModalityEncoder):
    """
    NLP encoder for text → embeddings.

    Converts text (alarm descriptions, logs, comments) to fixed-dimensional
    embeddings suitable for multi-modal fusion.
    """

    def __init__(
        self,
        output_dim: int = 256,
        model_name: str = "bert-base-chinese",
        pooling: str = "mean",  # Options: mean, cls, max
        device: str = "cpu",
        use_mock: bool = False,
    ):
        """
        Initialize NLP encoder.

        Args:
            output_dim: Target embedding dimension
            model_name: HuggingFace model name (e.g., "bert-base-chinese")
            pooling: Pooling strategy for token embeddings
            device: Device for model inference ("cpu" or "cuda")
            use_mock: If True, use random embeddings
        """
        super().__init__(
            modality_name=f"nlp-{model_name}",
            modality_type=ModalityType.NLP,
            output_dim=output_dim,
            is_mock=use_mock or not TRANSFORMERS_AVAILABLE,
        )

        self.model_name = model_name
        self.pooling = pooling
        self.device = device

        # Initialize model and tokenizer
        if not self._is_mock:
            self._init_model()
        else:
            self.model = None
            self.tokenizer = None
            logger.info("[NLPEncoder] Using mock mode")

        # Statistics
        self.encode_count = 0

    def _init_model(self):
        """Initialize BERT/RoBERTa model and tokenizer."""
        try:
            logger.info(f"[NLPEncoder] Loading model: {self.model_name}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModel.from_pretrained(self.model_name)
            self.model = self.model.to(self.device)
            self.model.eval()

            # Get model embedding dimension
            self.model_dim = self.model.config.hidden_size

            # Initialize projection layer if needed
            if self.model_dim != self._output_dim:
                self._init_projection()

            logger.info(
                f"[NLPEncoder] Loaded {self.model_name}, "
                f"model_dim={self.model_dim}, output_dim={self._output_dim}"
            )

        except Exception as e:
            logger.error(f"[NLPEncoder] Failed to load model: {e}")
            logger.warning("[NLPEncoder] Falling back to mock mode")
            self._is_mock = True
            self.model = None
            self.tokenizer = None

    def _init_projection(self):
        """Initialize projection layer for dimension matching."""
        # Random projection matrix (in production, this would be learned)
        rng = np.random.RandomState(seed=42)
        self._projection_matrix = rng.randn(self.model_dim, self._output_dim) * 0.02

    def is_ready(self) -> bool:
        """Check if encoder is ready."""
        if self._is_mock:
            return True
        return self.model is not None and self.tokenizer is not None

    def encode(
        self,
        input_data: Any,
        **kwargs,
    ) -> ModalityEmbedding:
        """
        Encode text to embedding.

        Args:
            input_data: Text string or list of texts
            **kwargs: Additional parameters
                - max_length: Max token length (default: 512)
                - truncation: Whether to truncate (default: True)

        Returns:
            ModalityEmbedding with text embedding and confidence
        """
        self.encode_count += 1

        # Handle input format
        if isinstance(input_data, str):
            texts = [input_data]
            single_input = True
        elif isinstance(input_data, list):
            texts = input_data
            single_input = False
        else:
            raise ValueError(f"Unsupported input type: {type(input_data)}")

        # Encode
        if self._is_mock:
            embeddings = self._mock_encode(texts)
        else:
            embeddings = self._bert_encode(texts, **kwargs)

        # Compute confidence
        confidence = self.get_confidence(input_data)

        # Return single or batched
        if single_input:
            embedding = embeddings[0]
        else:
            embedding = embeddings

        return ModalityEmbedding(
            embedding=embedding,
            modality=self.modality_type,
            confidence=confidence,
            metadata={
                "encoder": self.modality_name,
                "num_texts": len(texts),
                "pooling": self.pooling,
                "is_mock": self._is_mock,
            },
        )

    def _bert_encode(
        self,
        texts: List[str],
        max_length: int = 512,
        truncation: bool = True,
    ) -> np.ndarray:
        """
        Encode texts using BERT/RoBERTa.

        Args:
            texts: List of text strings
            max_length: Max sequence length
            truncation: Whether to truncate

        Returns:
            Embeddings array of shape (batch_size, output_dim)
        """
        # Tokenize
        inputs = self.tokenizer(
            texts,
            padding=True,
            truncation=truncation,
            max_length=max_length,
            return_tensors="pt",
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # Forward pass
        with torch.no_grad():
            outputs = self.model(**inputs)
            # outputs.last_hidden_state: (batch, seq_len, hidden_dim)
            hidden_states = outputs.last_hidden_state

        # Apply pooling
        if self.pooling == "cls":
            # Use [CLS] token embedding
            pooled = hidden_states[:, 0, :]  # (batch, hidden_dim)
        elif self.pooling == "mean":
            # Mean pooling over sequence
            attention_mask = inputs["attention_mask"].unsqueeze(-1)  # (batch, seq_len, 1)
            masked_hidden = hidden_states * attention_mask
            pooled = masked_hidden.sum(dim=1) / attention_mask.sum(dim=1)
        elif self.pooling == "max":
            # Max pooling over sequence
            pooled = hidden_states.max(dim=1)[0]
        else:
            raise ValueError(f"Unknown pooling: {self.pooling}")

        # Convert to numpy
        embeddings = pooled.cpu().numpy()  # (batch, model_dim)

        # Project to output dimension if needed
        if hasattr(self, "_projection_matrix"):
            embeddings = embeddings @ self._projection_matrix

        return embeddings

    def _mock_encode(self, texts: List[str]) -> np.ndarray:
        """Mock encoding (random embeddings)."""
        rng = np.random.RandomState(seed=hash(" ".join(texts)) % (2**32))
        return rng.randn(len(texts), self._output_dim)

    def get_confidence(self, input_data: Any) -> float:
        """
        Estimate confidence for text input.

        Factors:
        - Text length (too short or too long → low confidence)
        - Character diversity (all digits/symbols → low confidence)
        - Completeness (ends with punctuation → higher confidence)

        Args:
            input_data: Text string or list

        Returns:
            Confidence score in [0, 1]
        """
        if self._is_mock:
            return 0.5

        # Handle list
        if isinstance(input_data, list):
            # Average confidence over texts
            confidences = [self._text_confidence(text) for text in input_data]
            return float(np.mean(confidences))
        else:
            return self._text_confidence(input_data)

    def _text_confidence(self, text: str) -> float:
        """Compute confidence for single text."""
        if not text:
            return 0.0

        confidence = 1.0

        # Length factor
        text_len = len(text)
        if text_len < 5:
            confidence *= 0.5  # Too short
        elif text_len > 500:
            confidence *= 0.8  # Very long

        # Character diversity
        unique_chars = len(set(text))
        if unique_chars < 5:
            confidence *= 0.6  # Low diversity

        # Check if mostly digits/symbols
        alnum_ratio = sum(c.isalnum() for c in text) / len(text)
        if alnum_ratio < 0.5:
            confidence *= 0.7  # Mostly symbols

        # Completeness (ends with punctuation)
        if text.rstrip()[-1] in "。！？.!?":
            confidence *= 1.1  # Complete sentence
        else:
            confidence *= 0.9

        return min(confidence, 1.0)


def create_nlp_encoder(
    output_dim: int = 256,
    model_name: str = "bert-base-chinese",
    pooling: str = "mean",
    device: str = "cpu",
    use_mock: bool = False,
) -> NLPEmbeddingEncoder:
    """
    Factory function for NLP encoder.

    Args:
        output_dim: Output embedding dimension
        model_name: HuggingFace model name
        pooling: Pooling strategy ("mean", "cls", "max")
        device: Device for inference
        use_mock: Use mock encoder

    Returns:
        NLPEmbeddingEncoder instance
    """
    return NLPEmbeddingEncoder(
        output_dim=output_dim,
        model_name=model_name,
        pooling=pooling,
        device=device,
        use_mock=use_mock,
    )
