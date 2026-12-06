"""
Embedding Generation for ISDP Retrieval Service.

Provides vector embedding generation using BGE-M3 or compatible models,
with support for batch processing and caching.
"""

import hashlib
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Optional, Protocol

import numpy as np
from pydantic import BaseModel, Field

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import EmbeddingConfig


class EmbeddingResult(BaseModel):
    """Result of embedding generation."""

    embeddings: list[list[float]] = Field(
        ...,
        description="List of embedding vectors",
    )
    dim: int = Field(
        ...,
        description="Embedding dimension",
    )
    model: str = Field(
        ...,
        description="Model used for generation",
    )
    total_tokens: int | None = Field(
        default=None,
        description="Total tokens processed",
    )


class EmbeddingProvider(Protocol):
    """Protocol for embedding providers."""

    def encode(
        self,
        texts: Sequence[str],
        batch_size: int = 32,
    ) -> np.ndarray:
        """
        Encode texts to embeddings.

        Args:
            texts: Texts to encode.
            batch_size: Batch size for processing.

        Returns:
            Numpy array of embeddings.
        """
        ...

    @property
    def dim(self) -> int:
        """Get embedding dimension."""
        ...


class MockEmbedding:
    """
    Mock embedding generator for testing.

    Generates deterministic random embeddings based on text content
    without requiring actual model inference.
    """

    def __init__(
        self,
        dim: int = 1024,
        normalize: bool = True,
    ):
        """
        Initialize mock embedding generator.

        Args:
            dim: Embedding dimension.
            normalize: Whether to normalize embeddings.
        """
        self._dim = dim
        self._normalize = normalize

    @property
    def dim(self) -> int:
        """Get embedding dimension."""
        return self._dim

    def encode(
        self,
        texts: Sequence[str],
        batch_size: int = 32,
    ) -> np.ndarray:
        """
        Generate mock embeddings for texts.

        Args:
            texts: Texts to encode.
            batch_size: Ignored in mock implementation.

        Returns:
            Numpy array of mock embeddings.
        """
        embeddings = []

        for text in texts:
            # Generate deterministic embedding based on text hash
            seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
            rng = np.random.RandomState(seed)
            embedding = rng.randn(self._dim).astype(np.float32)

            if self._normalize:
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm

            embeddings.append(embedding)

        return np.array(embeddings, dtype=np.float32)

    def encode_single(self, text: str) -> np.ndarray:
        """
        Generate mock embedding for a single text.

        Args:
            text: Text to encode.

        Returns:
            Embedding vector.
        """
        return self.encode([text])[0]


class EmbeddingGenerator:
    """
    Embedding generator using BGE-M3 or compatible models.

    Supports batch processing and optional caching for efficiency.
    """

    def __init__(
        self,
        config: EmbeddingConfig | None = None,
        use_mock: bool = False,
    ):
        """
        Initialize embedding generator.

        Args:
            config: Embedding configuration.
            use_mock: Use mock embeddings instead of real model.
        """
        self.config = config or EmbeddingConfig()
        self._use_mock = use_mock
        self._model: EmbeddingProvider | None = None
        self._cache: dict[str, np.ndarray] = {}

        if use_mock:
            self._provider = MockEmbedding(
                dim=self.config.max_length if self.config.max_length <= 1024 else 1024,
                normalize=self.config.normalize_embeddings,
            )
        else:
            self._provider = None

    @property
    def is_initialized(self) -> bool:
        """Check if the model is initialized."""
        return self._provider is not None

    @property
    def dim(self) -> int:
        """Get embedding dimension."""
        if self._provider:
            return self._provider.dim
        # Default BGE-M3 dimension
        return 1024

    async def initialize(self) -> None:
        """
        Initialize the embedding model.

        Loads the model if not already loaded.
        """
        if self._provider is not None:
            return

        if self._use_mock:
            self._provider = MockEmbedding(
                dim=1024,
                normalize=self.config.normalize_embeddings,
            )
            return

        try:
            # Try to load FlagEmbedding for BGE-M3
            from FlagEmbedding import BGEM3FlagModel

            self._provider = BGEM3FlagModel(
                self.config.model_name,
                use_fp16=True,
                device=self.config.device,
            )
        except ImportError:
            try:
                # Fallback to sentence-transformers
                from sentence_transformers import \
                    SentenceTransformer  # noqa: F401

                self._provider = SentenceTransformerWrapper(
                    model_name=self.config.model_name,
                    device=self.config.device,
                    normalize=self.config.normalize_embeddings,
                )
            except ImportError:
                # Use mock if no model library available
                self._provider = MockEmbedding(
                    dim=1024,
                    normalize=self.config.normalize_embeddings,
                )

    async def encode(
        self,
        texts: Sequence[str],
        batch_size: int | None = None,
        use_cache: bool = True,
    ) -> EmbeddingResult:
        """
        Encode texts to embeddings.

        Args:
            texts: Texts to encode.
            batch_size: Batch size for processing (uses config default if not set).
            use_cache: Whether to use embedding cache.

        Returns:
            EmbeddingResult with embeddings and metadata.
        """
        if not self.is_initialized:
            await self.initialize()

        batch_size = batch_size or self.config.batch_size
        texts = list(texts)  # Ensure list for indexing

        embeddings: list[np.ndarray] = []
        uncached_indices: list[int] = []
        uncached_texts: list[str] = []

        # Check cache
        if use_cache and self.config.enable_cache:
            for i, text in enumerate(texts):
                cache_key = self._get_cache_key(text)
                if cache_key in self._cache:
                    embeddings.append(self._cache[cache_key])
                else:
                    embeddings.append(None)  # type: ignore
                    uncached_indices.append(i)
                    uncached_texts.append(text)
        else:
            uncached_indices = list(range(len(texts)))
            uncached_texts = texts
            embeddings = [None] * len(texts)  # type: ignore

        # Encode uncached texts
        if uncached_texts:
            new_embeddings = await self._encode_batch(uncached_texts, batch_size)

            for i, (idx, text) in enumerate(zip(uncached_indices, uncached_texts)):
                embeddings[idx] = new_embeddings[i]

                # Update cache
                if use_cache and self.config.enable_cache:
                    cache_key = self._get_cache_key(text)
                    self._cache[cache_key] = new_embeddings[i]

                    # Evict oldest if cache too large
                    if len(self._cache) > self.config.cache_size:
                        oldest_key = next(iter(self._cache))
                        del self._cache[oldest_key]

        # Convert to list format
        embeddings_list = [emb.tolist() for emb in embeddings]

        return EmbeddingResult(
            embeddings=embeddings_list,
            dim=self.dim,
            model=self.config.model_name,
        )

    async def encode_single(self, text: str) -> list[float]:
        """
        Encode a single text to embedding.

        Args:
            text: Text to encode.

        Returns:
            Embedding vector.
        """
        result = await self.encode([text])
        return result.embeddings[0]

    async def _encode_batch(
        self,
        texts: list[str],
        batch_size: int,
    ) -> np.ndarray:
        """
        Encode texts in batches.

        Args:
            texts: Texts to encode.
            batch_size: Batch size.

        Returns:
            Numpy array of embeddings.
        """
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            if hasattr(self._provider, "encode"):
                # Handle BGEM3FlagModel which returns dict
                result = self._provider.encode(batch)
                if isinstance(result, dict):
                    # BGE-M3 returns dict with 'dense_vecs'
                    batch_embeddings = result.get("dense_vecs", result)
                else:
                    batch_embeddings = result

                if not isinstance(batch_embeddings, np.ndarray):
                    batch_embeddings = np.array(batch_embeddings)

                all_embeddings.append(batch_embeddings)

        return np.vstack(all_embeddings) if all_embeddings else np.array([])

    def _get_cache_key(self, text: str) -> str:
        """
        Generate cache key for text.

        Args:
            text: Text to hash.

        Returns:
            Cache key string.
        """
        return hashlib.sha256(text.encode()).hexdigest()

    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self._cache.clear()


class SentenceTransformerWrapper:
    """
    Wrapper for sentence-transformers models.

    Provides a consistent interface matching EmbeddingProvider protocol.
    """

    def __init__(
        self,
        model_name: str,
        device: str = "cuda",
        normalize: bool = True,
    ):
        """
        Initialize sentence transformer wrapper.

        Args:
            model_name: Model name or path.
            device: Device for inference.
            normalize: Whether to normalize embeddings.
        """
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name, device=device)
        self._normalize = normalize
        self._dim = self._model.get_sentence_embedding_dimension()

    @property
    def dim(self) -> int:
        """Get embedding dimension."""
        return self._dim

    def encode(
        self,
        texts: Sequence[str],
        batch_size: int = 32,
    ) -> np.ndarray:
        """
        Encode texts to embeddings.

        Args:
            texts: Texts to encode.
            batch_size: Batch size for processing.

        Returns:
            Numpy array of embeddings.
        """
        return self._model.encode(
            list(texts),
            batch_size=batch_size,
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
        )
