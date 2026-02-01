"""
Dense Retriever for ISDP Retrieval Service.

Provides semantic search using dense vector embeddings with
Milvus vector database backend.
"""

from typing import Any, Optional, Sequence

import numpy as np
from pydantic import BaseModel, Field

import sys
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import RetrievalConfig
from indexer.embedding_generator import EmbeddingGenerator
from indexer.milvus_indexer import MilvusIndexer


class RetrievalResult(BaseModel):
    """Result from retrieval operation."""

    id: str = Field(..., description="Document ID")
    content: str = Field(..., description="Document content")
    score: float = Field(..., description="Relevance score")
    source: str = Field(default="", description="Document source")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )


class RetrievalResponse(BaseModel):
    """Response from retrieval operation."""

    query: str = Field(..., description="Original query")
    results: list[RetrievalResult] = Field(
        default_factory=list,
        description="Retrieved documents",
    )
    total: int = Field(default=0, description="Total matching documents")
    took_ms: float = Field(default=0.0, description="Retrieval time in milliseconds")
    retriever_type: str = Field(
        default="dense",
        description="Type of retriever used",
    )


class DenseRetriever:
    """
    Dense vector retriever using semantic embeddings.

    Uses BGE-M3 or compatible models for encoding queries
    and Milvus for vector similarity search.
    """

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        milvus_indexer: MilvusIndexer,
        config: Optional[RetrievalConfig] = None,
    ):
        """
        Initialize dense retriever.

        Args:
            embedding_generator: Embedding generator for query encoding.
            milvus_indexer: Milvus indexer for vector search.
            config: Retrieval configuration.
        """
        self.embedding_generator = embedding_generator
        self.milvus_indexer = milvus_indexer
        self.config = config or RetrievalConfig()

    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
        filter_expr: Optional[str] = None,
        score_threshold: Optional[float] = None,
    ) -> RetrievalResponse:
        """
        Retrieve documents similar to query.

        Args:
            query: Query text.
            top_k: Number of documents to retrieve.
            collection_name: Collection to search.
            filter_expr: Optional filter expression.
            score_threshold: Minimum score threshold.

        Returns:
            RetrievalResponse with results.
        """
        import time

        start_time = time.time()

        top_k = top_k or self.config.top_k
        score_threshold = score_threshold or self.config.score_threshold

        # Encode query
        query_embedding = await self.embedding_generator.encode_single(query)

        # Search in Milvus
        search_response = await self.milvus_indexer.search(
            query_embedding=np.array(query_embedding, dtype=np.float32),
            top_k=top_k,
            collection_name=collection_name,
            filter_expr=filter_expr,
            score_threshold=score_threshold,
        )

        # Convert to retrieval results
        results = []
        for hit in search_response.results:
            results.append(
                RetrievalResult(
                    id=hit.id,
                    content=hit.content,
                    score=hit.score,
                    source=hit.metadata.get("source", ""),
                    metadata=hit.metadata,
                )
            )

        took_ms = (time.time() - start_time) * 1000

        return RetrievalResponse(
            query=query,
            results=results,
            total=len(results),
            took_ms=took_ms,
            retriever_type="dense",
        )

    async def retrieve_batch(
        self,
        queries: Sequence[str],
        top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
    ) -> list[RetrievalResponse]:
        """
        Retrieve documents for multiple queries.

        Args:
            queries: Query texts.
            top_k: Number of documents per query.
            collection_name: Collection to search.

        Returns:
            List of RetrievalResponse objects.
        """
        results = []
        for query in queries:
            response = await self.retrieve(
                query=query,
                top_k=top_k,
                collection_name=collection_name,
            )
            results.append(response)
        return results

    async def retrieve_with_embeddings(
        self,
        query_embedding: np.ndarray | list[float],
        query_text: str = "",
        top_k: Optional[int] = None,
        collection_name: Optional[str] = None,
        score_threshold: Optional[float] = None,
    ) -> RetrievalResponse:
        """
        Retrieve documents using pre-computed query embedding.

        Args:
            query_embedding: Pre-computed query embedding.
            query_text: Original query text (for response).
            top_k: Number of documents to retrieve.
            collection_name: Collection to search.
            score_threshold: Minimum score threshold.

        Returns:
            RetrievalResponse with results.
        """
        import time

        start_time = time.time()

        top_k = top_k or self.config.top_k
        score_threshold = score_threshold or self.config.score_threshold

        # Convert to numpy if needed
        if isinstance(query_embedding, list):
            query_embedding = np.array(query_embedding, dtype=np.float32)

        # Search in Milvus
        search_response = await self.milvus_indexer.search(
            query_embedding=query_embedding,
            top_k=top_k,
            collection_name=collection_name,
            score_threshold=score_threshold,
        )

        # Convert to retrieval results
        results = []
        for hit in search_response.results:
            results.append(
                RetrievalResult(
                    id=hit.id,
                    content=hit.content,
                    score=hit.score,
                    source=hit.metadata.get("source", ""),
                    metadata=hit.metadata,
                )
            )

        took_ms = (time.time() - start_time) * 1000

        return RetrievalResponse(
            query=query_text,
            results=results,
            total=len(results),
            took_ms=took_ms,
            retriever_type="dense",
        )

    def get_config(self) -> dict[str, Any]:
        """Get retriever configuration as dictionary."""
        return {
            "type": "dense",
            "top_k": self.config.top_k,
            "score_threshold": self.config.score_threshold,
            "embedding_model": self.embedding_generator.config.model_name,
            "embedding_dim": self.embedding_generator.dim,
        }
