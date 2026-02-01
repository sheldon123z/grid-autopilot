"""
Milvus Vector Indexer for ISDP Retrieval Service.

Provides vector storage, indexing, and search operations using Milvus
vector database with support for HNSW indexing.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

import numpy as np
from pydantic import BaseModel, Field

import sys
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import MilvusConfig, SearchMetric


class SearchResult(BaseModel):
    """Search result from Milvus."""

    id: str = Field(..., description="Document ID")
    score: float = Field(..., description="Similarity score")
    content: str = Field(default="", description="Document content")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Document metadata",
    )


class SearchResponse(BaseModel):
    """Response from search operation."""

    results: list[SearchResult] = Field(
        default_factory=list,
        description="Search results",
    )
    total: int = Field(default=0, description="Total matching documents")
    took_ms: float = Field(default=0.0, description="Search time in milliseconds")


class InsertResponse(BaseModel):
    """Response from insert operation."""

    ids: list[str] = Field(default_factory=list, description="Inserted document IDs")
    count: int = Field(default=0, description="Number of documents inserted")


@dataclass
class MockMilvusCollection:
    """Mock Milvus collection for testing."""

    name: str
    dim: int
    data: dict[str, dict[str, Any]] = field(default_factory=dict)
    vectors: dict[str, np.ndarray] = field(default_factory=dict)


class MockMilvusClient:
    """
    Mock Milvus client for testing without actual Milvus connection.

    Implements in-memory vector storage with brute-force similarity search.
    """

    def __init__(self, config: Optional[MilvusConfig] = None):
        """
        Initialize mock Milvus client.

        Args:
            config: Milvus configuration (used for defaults).
        """
        self.config = config or MilvusConfig()
        self._collections: dict[str, MockMilvusCollection] = {}
        self._connected = True

    @property
    def is_connected(self) -> bool:
        """Check if client is connected."""
        return self._connected

    async def connect(self) -> None:
        """Mock connect operation."""
        self._connected = True

    async def disconnect(self) -> None:
        """Mock disconnect operation."""
        self._connected = False

    async def create_collection(
        self,
        name: str,
        dim: int,
        **kwargs,
    ) -> bool:
        """
        Create a mock collection.

        Args:
            name: Collection name.
            dim: Vector dimension.
            **kwargs: Additional arguments (ignored).

        Returns:
            True if created successfully.
        """
        if name not in self._collections:
            self._collections[name] = MockMilvusCollection(name=name, dim=dim)
        return True

    async def drop_collection(self, name: str) -> bool:
        """
        Drop a collection.

        Args:
            name: Collection name.

        Returns:
            True if dropped.
        """
        if name in self._collections:
            del self._collections[name]
            return True
        return False

    async def has_collection(self, name: str) -> bool:
        """
        Check if collection exists.

        Args:
            name: Collection name.

        Returns:
            True if exists.
        """
        return name in self._collections

    async def insert(
        self,
        collection_name: str,
        ids: list[str],
        vectors: np.ndarray,
        metadata: list[dict[str, Any]],
    ) -> InsertResponse:
        """
        Insert vectors into collection.

        Args:
            collection_name: Collection name.
            ids: Document IDs.
            vectors: Vector embeddings.
            metadata: Document metadata.

        Returns:
            Insert response.
        """
        if collection_name not in self._collections:
            raise ValueError(f"Collection {collection_name} not found")

        collection = self._collections[collection_name]

        for i, (doc_id, vector, meta) in enumerate(zip(ids, vectors, metadata)):
            collection.data[doc_id] = meta
            collection.vectors[doc_id] = vector

        return InsertResponse(ids=ids, count=len(ids))

    async def search(
        self,
        collection_name: str,
        query_vector: np.ndarray,
        top_k: int = 10,
        metric_type: SearchMetric = SearchMetric.COSINE,
        filter_expr: Optional[str] = None,
    ) -> SearchResponse:
        """
        Search for similar vectors.

        Args:
            collection_name: Collection name.
            query_vector: Query vector.
            top_k: Number of results.
            metric_type: Similarity metric.
            filter_expr: Filter expression (ignored in mock).

        Returns:
            Search response.
        """
        import time

        start_time = time.time()

        if collection_name not in self._collections:
            raise ValueError(f"Collection {collection_name} not found")

        collection = self._collections[collection_name]

        if not collection.vectors:
            return SearchResponse(results=[], total=0, took_ms=0.0)

        # Compute similarities
        scores: list[tuple[str, float]] = []

        for doc_id, vector in collection.vectors.items():
            if metric_type == SearchMetric.COSINE:
                # Cosine similarity
                score = float(
                    np.dot(query_vector, vector)
                    / (np.linalg.norm(query_vector) * np.linalg.norm(vector) + 1e-8)
                )
            elif metric_type == SearchMetric.IP:
                # Inner product
                score = float(np.dot(query_vector, vector))
            else:
                # L2 distance (convert to similarity)
                dist = float(np.linalg.norm(query_vector - vector))
                score = 1.0 / (1.0 + dist)

            scores.append((doc_id, score))

        # Sort by score descending
        scores.sort(key=lambda x: x[1], reverse=True)

        # Build results
        results = []
        for doc_id, score in scores[:top_k]:
            meta = collection.data.get(doc_id, {})
            results.append(
                SearchResult(
                    id=doc_id,
                    score=score,
                    content=meta.get("content", ""),
                    metadata=meta,
                )
            )

        took_ms = (time.time() - start_time) * 1000

        return SearchResponse(
            results=results,
            total=len(collection.vectors),
            took_ms=took_ms,
        )

    async def delete(
        self,
        collection_name: str,
        ids: list[str],
    ) -> int:
        """
        Delete vectors by ID.

        Args:
            collection_name: Collection name.
            ids: Document IDs to delete.

        Returns:
            Number of documents deleted.
        """
        if collection_name not in self._collections:
            return 0

        collection = self._collections[collection_name]
        deleted = 0

        for doc_id in ids:
            if doc_id in collection.data:
                del collection.data[doc_id]
                del collection.vectors[doc_id]
                deleted += 1

        return deleted

    async def count(self, collection_name: str) -> int:
        """
        Count documents in collection.

        Args:
            collection_name: Collection name.

        Returns:
            Document count.
        """
        if collection_name not in self._collections:
            return 0
        return len(self._collections[collection_name].data)


class MilvusIndexer:
    """
    Milvus vector indexer for document storage and retrieval.

    Supports collection management, vector indexing with HNSW,
    and similarity search operations.
    """

    def __init__(
        self,
        config: Optional[MilvusConfig] = None,
        use_mock: bool = False,
    ):
        """
        Initialize Milvus indexer.

        Args:
            config: Milvus configuration.
            use_mock: Use mock client for testing.
        """
        self.config = config or MilvusConfig()
        self._use_mock = use_mock
        self._client: Optional[MockMilvusClient | Any] = None

    @property
    def is_connected(self) -> bool:
        """Check if connected to Milvus."""
        return self._client is not None and self._client.is_connected

    async def connect(self) -> None:
        """
        Connect to Milvus server.

        Creates connection and initializes client.
        """
        if self._use_mock:
            self._client = MockMilvusClient(self.config)
            await self._client.connect()
            return

        try:
            from pymilvus import MilvusClient

            self._client = MilvusClient(
                uri=f"http://{self.config.host}:{self.config.port}",
                timeout=self.config.timeout,
            )
        except ImportError:
            # Fall back to mock if pymilvus not available
            self._client = MockMilvusClient(self.config)
            await self._client.connect()

    async def disconnect(self) -> None:
        """Disconnect from Milvus server."""
        if self._client:
            if hasattr(self._client, "close"):
                self._client.close()
            elif hasattr(self._client, "disconnect"):
                await self._client.disconnect()
            self._client = None

    async def create_collection(
        self,
        name: Optional[str] = None,
        dim: Optional[int] = None,
        recreate: bool = False,
    ) -> bool:
        """
        Create a collection for vector storage.

        Args:
            name: Collection name (uses config default if not set).
            dim: Vector dimension (uses config default if not set).
            recreate: Drop and recreate if exists.

        Returns:
            True if created successfully.
        """
        if not self._client:
            await self.connect()

        name = name or self.config.collection_name
        dim = dim or self.config.dim

        # Check if exists
        if isinstance(self._client, MockMilvusClient):
            exists = await self._client.has_collection(name)
        else:
            exists = self._client.has_collection(name)

        if exists:
            if recreate:
                await self.drop_collection(name)
            else:
                return True

        # Create collection
        if isinstance(self._client, MockMilvusClient):
            return await self._client.create_collection(name, dim)
        else:
            # Real Milvus client
            from pymilvus import DataType

            schema = self._client.create_schema(auto_id=False, enable_dynamic_field=True)
            schema.add_field("id", DataType.VARCHAR, max_length=64, is_primary=True)
            schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=dim)
            schema.add_field("content", DataType.VARCHAR, max_length=65535)
            schema.add_field("source", DataType.VARCHAR, max_length=1024)
            schema.add_field("created_at", DataType.VARCHAR, max_length=64)

            # Create index params
            index_params = self._client.prepare_index_params()
            index_params.add_index(
                field_name="embedding",
                index_type=self.config.index_type.value,
                metric_type=self.config.metric_type.value,
                params={
                    "M": self.config.hnsw_m,
                    "efConstruction": self.config.hnsw_ef_construction,
                },
            )

            self._client.create_collection(
                collection_name=name,
                schema=schema,
                index_params=index_params,
            )

            return True

    async def drop_collection(self, name: Optional[str] = None) -> bool:
        """
        Drop a collection.

        Args:
            name: Collection name.

        Returns:
            True if dropped.
        """
        if not self._client:
            return False

        name = name or self.config.collection_name

        if isinstance(self._client, MockMilvusClient):
            return await self._client.drop_collection(name)
        else:
            self._client.drop_collection(name)
            return True

    async def insert(
        self,
        documents: list[dict[str, Any]],
        embeddings: np.ndarray | list[list[float]],
        collection_name: Optional[str] = None,
    ) -> InsertResponse:
        """
        Insert documents with embeddings.

        Args:
            documents: Document data with 'id', 'content', and metadata.
            embeddings: Document embeddings.
            collection_name: Target collection name.

        Returns:
            Insert response with IDs and count.
        """
        if not self._client:
            await self.connect()

        collection_name = collection_name or self.config.collection_name

        # Ensure collection exists
        await self.create_collection(collection_name)

        # Convert embeddings to numpy
        if isinstance(embeddings, list):
            embeddings = np.array(embeddings, dtype=np.float32)

        # Extract IDs and prepare data
        ids = [doc.get("id", str(uuid.uuid4())) for doc in documents]
        metadata = []

        for doc in documents:
            meta = {
                "content": doc.get("content", ""),
                "source": doc.get("source", "unknown"),
                "created_at": doc.get("created_at", datetime.now().isoformat()),
            }
            # Add extra fields
            for key, value in doc.items():
                if key not in ("id", "content", "source", "created_at", "embedding"):
                    meta[key] = value
            metadata.append(meta)

        if isinstance(self._client, MockMilvusClient):
            return await self._client.insert(
                collection_name,
                ids,
                embeddings,
                metadata,
            )
        else:
            # Real Milvus insert
            data = []
            for i, (doc_id, embedding, meta) in enumerate(zip(ids, embeddings, metadata)):
                row = {
                    "id": doc_id,
                    "embedding": embedding.tolist(),
                    **meta,
                }
                data.append(row)

            self._client.insert(collection_name, data)
            return InsertResponse(ids=ids, count=len(ids))

    async def search(
        self,
        query_embedding: np.ndarray | list[float],
        top_k: int = 10,
        collection_name: Optional[str] = None,
        filter_expr: Optional[str] = None,
        score_threshold: float = 0.0,
    ) -> SearchResponse:
        """
        Search for similar documents.

        Args:
            query_embedding: Query vector.
            top_k: Number of results.
            collection_name: Collection to search.
            filter_expr: Filter expression.
            score_threshold: Minimum score threshold.

        Returns:
            Search response with results.
        """
        if not self._client:
            await self.connect()

        collection_name = collection_name or self.config.collection_name

        # Convert to numpy
        if isinstance(query_embedding, list):
            query_embedding = np.array(query_embedding, dtype=np.float32)

        if isinstance(self._client, MockMilvusClient):
            response = await self._client.search(
                collection_name,
                query_embedding,
                top_k,
                self.config.metric_type,
                filter_expr,
            )
        else:
            import time

            start_time = time.time()

            search_params = {
                "metric_type": self.config.metric_type.value,
                "params": {"ef": max(top_k * 2, 64)},  # HNSW search ef
            }

            results = self._client.search(
                collection_name=collection_name,
                data=[query_embedding.tolist()],
                limit=top_k,
                search_params=search_params,
                output_fields=["content", "source", "created_at"],
                filter=filter_expr,
            )

            took_ms = (time.time() - start_time) * 1000

            # Convert results
            search_results = []
            for hits in results:
                for hit in hits:
                    search_results.append(
                        SearchResult(
                            id=hit["id"],
                            score=hit["distance"],
                            content=hit["entity"].get("content", ""),
                            metadata={
                                "source": hit["entity"].get("source", ""),
                                "created_at": hit["entity"].get("created_at", ""),
                            },
                        )
                    )

            response = SearchResponse(
                results=search_results,
                total=len(search_results),
                took_ms=took_ms,
            )

        # Apply score threshold filter
        if score_threshold > 0:
            response.results = [r for r in response.results if r.score >= score_threshold]

        return response

    async def delete(
        self,
        ids: list[str],
        collection_name: Optional[str] = None,
    ) -> int:
        """
        Delete documents by ID.

        Args:
            ids: Document IDs to delete.
            collection_name: Collection name.

        Returns:
            Number of documents deleted.
        """
        if not self._client:
            return 0

        collection_name = collection_name or self.config.collection_name

        if isinstance(self._client, MockMilvusClient):
            return await self._client.delete(collection_name, ids)
        else:
            self._client.delete(
                collection_name=collection_name,
                filter=f"id in {ids}",
            )
            return len(ids)

    async def count(self, collection_name: Optional[str] = None) -> int:
        """
        Count documents in collection.

        Args:
            collection_name: Collection name.

        Returns:
            Document count.
        """
        if not self._client:
            return 0

        collection_name = collection_name or self.config.collection_name

        if isinstance(self._client, MockMilvusClient):
            return await self._client.count(collection_name)
        else:
            return self._client.query(
                collection_name=collection_name,
                filter="",
                output_fields=["count(*)"],
            )[0]["count(*)"]

    async def get_collection_stats(
        self,
        collection_name: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Get collection statistics.

        Args:
            collection_name: Collection name.

        Returns:
            Collection statistics.
        """
        collection_name = collection_name or self.config.collection_name
        count = await self.count(collection_name)

        return {
            "collection_name": collection_name,
            "count": count,
            "dim": self.config.dim,
            "index_type": self.config.index_type.value,
            "metric_type": self.config.metric_type.value,
        }
