"""
Reranker for ISDP Retrieval Service.

Provides cross-encoder style reranking for improving retrieval precision
using BGE-reranker or compatible models.
"""

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Optional, Protocol

import numpy as np
from pydantic import BaseModel, Field

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RerankerConfig
from retriever.dense_retriever import RetrievalResult


class RerankResult(BaseModel):
    """Result after reranking."""

    id: str = Field(..., description="Document ID")
    content: str = Field(..., description="Document content")
    original_score: float = Field(..., description="Original retrieval score")
    rerank_score: float = Field(..., description="Reranking score")
    final_score: float = Field(..., description="Final combined score")
    source: str = Field(default="", description="Document source")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )


class RerankResponse(BaseModel):
    """Response from reranking operation."""

    query: str = Field(..., description="Original query")
    results: list[RerankResult] = Field(
        default_factory=list,
        description="Reranked documents",
    )
    took_ms: float = Field(default=0.0, description="Reranking time in milliseconds")
    model: str = Field(default="", description="Reranker model used")


class RerankerProvider(Protocol):
    """Protocol for reranker providers."""

    def compute_score(
        self,
        query: str,
        documents: Sequence[str],
    ) -> list[float]:
        """
        Compute relevance scores for query-document pairs.

        Args:
            query: Query text.
            documents: Document texts.

        Returns:
            List of relevance scores.
        """
        ...


class MockReranker:
    """
    Mock reranker for testing without actual model.

    Generates scores based on text overlap between query and documents.
    """

    def __init__(self, model_name: str = "mock-reranker"):
        """
        Initialize mock reranker.

        Args:
            model_name: Model name for identification.
        """
        self.model_name = model_name

    def compute_score(
        self,
        query: str,
        documents: Sequence[str],
    ) -> list[float]:
        """
        Compute mock relevance scores.

        Uses simple term overlap for scoring.

        Args:
            query: Query text.
            documents: Document texts.

        Returns:
            List of mock scores.
        """
        query_terms = set(query.lower().split())
        scores = []

        for doc in documents:
            doc_terms = set(doc.lower().split())
            overlap = len(query_terms & doc_terms)
            max_terms = max(len(query_terms), 1)
            score = overlap / max_terms
            scores.append(min(score, 1.0))

        return scores


class Reranker:
    """
    Cross-encoder reranker for improving retrieval precision.

    Uses BGE-reranker or compatible models to re-score
    query-document pairs for better ranking.
    """

    def __init__(
        self,
        config: RerankerConfig | None = None,
        use_mock: bool = False,
    ):
        """
        Initialize reranker.

        Args:
            config: Reranker configuration.
            use_mock: Use mock reranker for testing.
        """
        self.config = config or RerankerConfig()
        self._use_mock = use_mock
        self._model: RerankerProvider | None = None
        self._initialized = False

    @property
    def is_initialized(self) -> bool:
        """Check if model is initialized."""
        return self._initialized

    async def initialize(self) -> None:
        """
        Initialize the reranker model.

        Loads the model if not already loaded.
        """
        if self._initialized:
            return

        if self._use_mock:
            self._model = MockReranker(model_name="mock-reranker")
            self._initialized = True
            return

        try:
            # Try to load FlagEmbedding reranker
            from FlagEmbedding import FlagReranker  # noqa: F401

            self._model = FlagRerankerWrapper(
                model_name=self.config.model_name,
                device=self.config.device,
            )
            self._initialized = True
        except ImportError:
            try:
                # Fallback to sentence-transformers cross-encoder
                from sentence_transformers import CrossEncoder  # noqa: F401

                self._model = CrossEncoderWrapper(
                    model_name=self.config.model_name,
                    device=self.config.device,
                )
                self._initialized = True
            except ImportError:
                # Use mock if no model library available
                self._model = MockReranker(model_name="mock-reranker")
                self._initialized = True

    async def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: int | None = None,
        score_threshold: float = 0.0,
    ) -> RerankResponse:
        """
        Rerank retrieval results.

        Args:
            query: Query text.
            results: Retrieval results to rerank.
            top_k: Number of results to return after reranking.
            score_threshold: Minimum rerank score threshold.

        Returns:
            RerankResponse with reranked results.
        """
        import time

        start_time = time.time()

        if not self._initialized:
            await self.initialize()

        if not results:
            return RerankResponse(
                query=query,
                results=[],
                took_ms=0.0,
                model=self.config.model_name,
            )

        # Extract documents for reranking
        documents = [r.content for r in results]

        # Compute rerank scores
        rerank_scores = await self._compute_scores(query, documents)

        # Build rerank results
        rerank_results = []
        for i, (result, rerank_score) in enumerate(zip(results, rerank_scores)):
            if rerank_score < score_threshold:
                continue

            rerank_results.append(
                RerankResult(
                    id=result.id,
                    content=result.content,
                    original_score=result.score,
                    rerank_score=rerank_score,
                    final_score=rerank_score,  # Use rerank score as final
                    source=result.source,
                    metadata=result.metadata,
                )
            )

        # Sort by rerank score
        rerank_results.sort(key=lambda x: x.rerank_score, reverse=True)

        # Apply top_k
        if top_k is not None:
            rerank_results = rerank_results[:top_k]

        took_ms = (time.time() - start_time) * 1000

        return RerankResponse(
            query=query,
            results=rerank_results,
            took_ms=took_ms,
            model=self.config.model_name,
        )

    async def _compute_scores(
        self,
        query: str,
        documents: list[str],
    ) -> list[float]:
        """
        Compute rerank scores for documents.

        Args:
            query: Query text.
            documents: Document texts.

        Returns:
            List of rerank scores.
        """
        if not documents:
            return []

        batch_size = self.config.batch_size
        all_scores = []

        for i in range(0, len(documents), batch_size):
            batch = documents[i : i + batch_size]
            scores = self._model.compute_score(query, batch)
            all_scores.extend(scores)

        return all_scores

    def get_config(self) -> dict[str, Any]:
        """Get reranker configuration as dictionary."""
        return {
            "model_name": self.config.model_name,
            "batch_size": self.config.batch_size,
            "max_length": self.config.max_length,
            "device": self.config.device,
            "use_mock": self._use_mock,
        }


class FlagRerankerWrapper:
    """
    Wrapper for FlagEmbedding reranker.

    Provides consistent interface for BGE-reranker models.
    """

    def __init__(
        self,
        model_name: str,
        device: str = "cuda",
    ):
        """
        Initialize FlagEmbedding reranker wrapper.

        Args:
            model_name: Model name or path.
            device: Device for inference.
        """
        from FlagEmbedding import FlagReranker

        self._model = FlagReranker(
            model_name,
            use_fp16=True,
            device=device,
        )
        self.model_name = model_name

    def compute_score(
        self,
        query: str,
        documents: Sequence[str],
    ) -> list[float]:
        """
        Compute relevance scores using FlagReranker.

        Args:
            query: Query text.
            documents: Document texts.

        Returns:
            List of relevance scores.
        """
        pairs = [[query, doc] for doc in documents]
        scores = self._model.compute_score(pairs)

        # Normalize to 0-1 range using sigmoid
        scores = 1 / (1 + np.exp(-np.array(scores)))

        return scores.tolist()


class CrossEncoderWrapper:
    """
    Wrapper for sentence-transformers CrossEncoder.

    Provides consistent interface for cross-encoder rerankers.
    """

    def __init__(
        self,
        model_name: str,
        device: str = "cuda",
    ):
        """
        Initialize CrossEncoder wrapper.

        Args:
            model_name: Model name or path.
            device: Device for inference.
        """
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(model_name, device=device)
        self.model_name = model_name

    def compute_score(
        self,
        query: str,
        documents: Sequence[str],
    ) -> list[float]:
        """
        Compute relevance scores using CrossEncoder.

        Args:
            query: Query text.
            documents: Document texts.

        Returns:
            List of relevance scores.
        """
        pairs = [(query, doc) for doc in documents]
        scores = self._model.predict(pairs, convert_to_numpy=True)

        # Normalize to 0-1 range using sigmoid
        scores = 1 / (1 + np.exp(-scores))

        return scores.tolist()
