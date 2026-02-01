"""
Hybrid Retriever for ISDP Retrieval Service.

Combines dense vector search with sparse BM25 retrieval
using score fusion for improved recall.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel, Field

import sys
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RetrievalConfig
from retriever.dense_retriever import DenseRetriever, RetrievalResponse, RetrievalResult


class BM25Config(BaseModel):
    """BM25 algorithm configuration."""

    k1: float = Field(
        default=1.5,
        ge=0.0,
        le=3.0,
        description="Term frequency saturation parameter",
    )
    b: float = Field(
        default=0.75,
        ge=0.0,
        le=1.0,
        description="Document length normalization parameter",
    )
    epsilon: float = Field(
        default=0.25,
        ge=0.0,
        le=1.0,
        description="Floor for IDF scores",
    )


@dataclass
class BM25Index:
    """In-memory BM25 index for sparse retrieval."""

    doc_ids: list[str] = field(default_factory=list)
    doc_contents: list[str] = field(default_factory=list)
    doc_lengths: list[int] = field(default_factory=list)
    avg_doc_length: float = 0.0
    term_doc_freqs: dict[str, int] = field(default_factory=dict)
    doc_term_freqs: dict[str, dict[str, int]] = field(default_factory=dict)
    total_docs: int = 0


class BM25Retriever:
    """
    BM25 sparse retriever for keyword-based matching.

    Implements Okapi BM25 algorithm for document ranking.
    """

    def __init__(self, config: Optional[BM25Config] = None):
        """
        Initialize BM25 retriever.

        Args:
            config: BM25 configuration.
        """
        self.config = config or BM25Config()
        self._index: Optional[BM25Index] = None

    @property
    def is_indexed(self) -> bool:
        """Check if documents are indexed."""
        return self._index is not None and self._index.total_docs > 0

    def index_documents(
        self,
        doc_ids: list[str],
        documents: list[str],
    ) -> None:
        """
        Index documents for BM25 search.

        Args:
            doc_ids: Document identifiers.
            documents: Document texts.
        """
        self._index = BM25Index()
        self._index.doc_ids = doc_ids
        self._index.doc_contents = documents
        self._index.total_docs = len(documents)

        total_length = 0

        for doc_id, doc in zip(doc_ids, documents):
            tokens = self._tokenize(doc)
            doc_length = len(tokens)
            total_length += doc_length
            self._index.doc_lengths.append(doc_length)

            # Term frequencies for this document
            term_freqs = Counter(tokens)
            self._index.doc_term_freqs[doc_id] = dict(term_freqs)

            # Update document frequencies
            for term in set(tokens):
                self._index.term_doc_freqs[term] = self._index.term_doc_freqs.get(term, 0) + 1

        self._index.avg_doc_length = total_length / len(documents) if documents else 0

    def search(
        self,
        query: str,
        top_k: int = 10,
    ) -> list[tuple[str, float]]:
        """
        Search for documents matching query.

        Args:
            query: Search query.
            top_k: Number of results.

        Returns:
            List of (doc_id, score) tuples.
        """
        if not self.is_indexed:
            return []

        query_tokens = self._tokenize(query)
        scores: dict[str, float] = {}

        for i, doc_id in enumerate(self._index.doc_ids):
            score = self._score_document(query_tokens, doc_id, i)
            if score > 0:
                scores[doc_id] = score

        # Sort by score descending
        sorted_scores = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        return sorted_scores[:top_k]

    def _score_document(
        self,
        query_tokens: list[str],
        doc_id: str,
        doc_idx: int,
    ) -> float:
        """
        Calculate BM25 score for a document.

        Args:
            query_tokens: Tokenized query.
            doc_id: Document ID.
            doc_idx: Document index.

        Returns:
            BM25 score.
        """
        k1 = self.config.k1
        b = self.config.b
        N = self._index.total_docs
        avg_dl = self._index.avg_doc_length
        doc_length = self._index.doc_lengths[doc_idx]

        term_freqs = self._index.doc_term_freqs.get(doc_id, {})
        score = 0.0

        for term in query_tokens:
            if term not in term_freqs:
                continue

            tf = term_freqs[term]
            df = self._index.term_doc_freqs.get(term, 0)

            # IDF component
            idf = math.log((N - df + 0.5) / (df + 0.5) + 1)

            # TF component with length normalization
            numerator = tf * (k1 + 1)
            denominator = tf + k1 * (1 - b + b * doc_length / avg_dl)
            tf_component = numerator / denominator

            score += idf * tf_component

        return score

    def _tokenize(self, text: str) -> list[str]:
        """
        Tokenize text for BM25.

        Args:
            text: Text to tokenize.

        Returns:
            List of tokens.
        """
        # Lowercase and split on non-alphanumeric
        text = text.lower()
        tokens = re.findall(r"\b\w+\b", text)

        # Filter short tokens
        tokens = [t for t in tokens if len(t) > 1]

        return tokens

    def clear_index(self) -> None:
        """Clear the BM25 index."""
        self._index = None


class HybridRetriever:
    """
    Hybrid retriever combining dense and sparse search.

    Uses weighted score fusion to combine dense vector similarity
    with BM25 keyword matching for improved retrieval.
    """

    def __init__(
        self,
        dense_retriever: DenseRetriever,
        config: Optional[RetrievalConfig] = None,
        bm25_config: Optional[BM25Config] = None,
    ):
        """
        Initialize hybrid retriever.

        Args:
            dense_retriever: Dense vector retriever.
            config: Retrieval configuration.
            bm25_config: BM25 configuration.
        """
        self.dense_retriever = dense_retriever
        self.config = config or RetrievalConfig()
        self.bm25_retriever = BM25Retriever(bm25_config)
        self._document_store: dict[str, str] = {}

    def index_documents(
        self,
        doc_ids: list[str],
        documents: list[str],
    ) -> None:
        """
        Index documents for sparse retrieval.

        Args:
            doc_ids: Document identifiers.
            documents: Document texts.
        """
        self.bm25_retriever.index_documents(doc_ids, documents)
        for doc_id, doc in zip(doc_ids, documents):
            self._document_store[doc_id] = doc

    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
        alpha: Optional[float] = None,
    ) -> RetrievalResponse:
        """
        Retrieve documents using hybrid search.

        Args:
            query: Query text.
            top_k: Number of documents to retrieve.
            collection_name: Collection for dense search.
            alpha: Weight for dense scores (1-alpha for sparse).

        Returns:
            RetrievalResponse with fused results.
        """
        import time

        start_time = time.time()

        top_k = top_k or self.config.top_k
        alpha = alpha if alpha is not None else self.config.hybrid_alpha

        # Get more candidates for fusion
        candidate_k = min(top_k * 3, 100)

        # Dense retrieval
        dense_response = await self.dense_retriever.retrieve(
            query=query,
            top_k=candidate_k,
            collection_name=collection_name,
        )

        # Sparse retrieval
        sparse_results = self.bm25_retriever.search(
            query=query,
            top_k=candidate_k,
        )

        # Fuse scores
        fused_scores = self._fuse_scores(
            dense_results=dense_response.results,
            sparse_results=sparse_results,
            alpha=alpha,
        )

        # Sort by fused score
        sorted_scores = sorted(
            fused_scores.items(),
            key=lambda x: x[1]["score"],
            reverse=True,
        )[:top_k]

        # Build results
        results = []
        for doc_id, data in sorted_scores:
            content = data.get("content", self._document_store.get(doc_id, ""))
            results.append(
                RetrievalResult(
                    id=doc_id,
                    content=content,
                    score=data["score"],
                    source=data.get("source", ""),
                    metadata={
                        "dense_score": data.get("dense_score", 0.0),
                        "sparse_score": data.get("sparse_score", 0.0),
                        **data.get("metadata", {}),
                    },
                )
            )

        took_ms = (time.time() - start_time) * 1000

        return RetrievalResponse(
            query=query,
            results=results,
            total=len(results),
            took_ms=took_ms,
            retriever_type="hybrid",
        )

    def _fuse_scores(
        self,
        dense_results: list[RetrievalResult],
        sparse_results: list[tuple[str, float]],
        alpha: float,
    ) -> dict[str, dict[str, Any]]:
        """
        Fuse dense and sparse scores using weighted combination.

        Args:
            dense_results: Dense retrieval results.
            sparse_results: Sparse retrieval (doc_id, score) pairs.
            alpha: Weight for dense scores.

        Returns:
            Dictionary mapping doc_id to fused data.
        """
        fused: dict[str, dict[str, Any]] = {}

        # Normalize dense scores
        if dense_results:
            dense_scores = [r.score for r in dense_results]
            max_dense = max(dense_scores) if dense_scores else 1.0
            min_dense = min(dense_scores) if dense_scores else 0.0
            dense_range = max_dense - min_dense if max_dense != min_dense else 1.0

            for result in dense_results:
                normalized_score = (result.score - min_dense) / dense_range
                fused[result.id] = {
                    "dense_score": normalized_score,
                    "sparse_score": 0.0,
                    "content": result.content,
                    "source": result.source,
                    "metadata": result.metadata,
                }

        # Normalize sparse scores
        if sparse_results:
            sparse_scores = [s for _, s in sparse_results]
            max_sparse = max(sparse_scores) if sparse_scores else 1.0
            min_sparse = min(sparse_scores) if sparse_scores else 0.0
            sparse_range = max_sparse - min_sparse if max_sparse != min_sparse else 1.0

            for doc_id, score in sparse_results:
                normalized_score = (score - min_sparse) / sparse_range

                if doc_id in fused:
                    fused[doc_id]["sparse_score"] = normalized_score
                else:
                    fused[doc_id] = {
                        "dense_score": 0.0,
                        "sparse_score": normalized_score,
                        "content": self._document_store.get(doc_id, ""),
                        "source": "",
                        "metadata": {},
                    }

        # Compute fused scores
        for doc_id in fused:
            dense_score = fused[doc_id]["dense_score"]
            sparse_score = fused[doc_id]["sparse_score"]
            fused[doc_id]["score"] = alpha * dense_score + (1 - alpha) * sparse_score

        return fused

    def get_config(self) -> dict[str, Any]:
        """Get retriever configuration as dictionary."""
        return {
            "type": "hybrid",
            "alpha": self.config.hybrid_alpha,
            "top_k": self.config.top_k,
            "dense_config": self.dense_retriever.get_config(),
            "bm25_config": {
                "k1": self.bm25_retriever.config.k1,
                "b": self.bm25_retriever.config.b,
            },
        }

    def clear_index(self) -> None:
        """Clear the sparse index and document store."""
        self.bm25_retriever.clear_index()
        self._document_store.clear()
