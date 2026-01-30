"""
RAGFlow Service - HTTP client for RAGFlow API.

Provides a unified interface for interacting with RAGFlow knowledge base engine,
including dataset management, document upload, retrieval, and GraphRAG features.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

import httpx

from ..config import RAGFlowConfig, get_settings

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreaker:
    """Thread-safe circuit breaker implementation for async environments."""

    threshold: int = 5
    timeout: float = 60.0
    failure_count: int = 0
    last_failure_time: float = 0.0
    state: CircuitState = CircuitState.CLOSED
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)
    _half_open_allowed: bool = True  # Allow one request in half-open state

    async def record_success(self) -> None:
        """Record a successful request (thread-safe)."""
        async with self._lock:
            self.failure_count = 0
            self.state = CircuitState.CLOSED
            self._half_open_allowed = True

    async def record_failure(self) -> None:
        """Record a failed request (thread-safe)."""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.threshold:
                self.state = CircuitState.OPEN
                logger.warning(f"Circuit breaker opened after {self.failure_count} failures")

    async def can_proceed(self) -> bool:
        """Check if request can proceed (thread-safe)."""
        async with self._lock:
            if self.state == CircuitState.CLOSED:
                return True

            if self.state == CircuitState.OPEN:
                # Check if timeout has elapsed
                if time.time() - self.last_failure_time >= self.timeout:
                    self.state = CircuitState.HALF_OPEN
                    self._half_open_allowed = True
                    logger.info("Circuit breaker entering half-open state")
                    return True
                return False

            # HALF_OPEN: allow only one request to test
            if self._half_open_allowed:
                self._half_open_allowed = False
                return True
            return False

    async def is_open(self) -> bool:
        """Check if circuit is open (thread-safe)."""
        async with self._lock:
            if self.state != CircuitState.OPEN:
                return False
            # Check if we should transition to half-open
            if time.time() - self.last_failure_time >= self.timeout:
                return False
            return True


class RAGFlowError(Exception):
    """Base exception for RAGFlow errors."""

    def __init__(self, message: str, code: int = 0, details: Optional[dict] = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class RAGFlowServiceUnavailable(RAGFlowError):
    """Raised when RAGFlow service is unavailable (circuit open)."""
    pass


class RAGFlowAuthError(RAGFlowError):
    """Raised when authentication fails."""
    pass


@dataclass
class RAGFlowResponse:
    """Wrapper for RAGFlow API responses."""

    success: bool
    code: int
    data: Any = None
    message: Optional[str] = None

    @classmethod
    def from_dict(cls, d: dict) -> "RAGFlowResponse":
        return cls(
            success=d.get("code", 0) == 0,
            code=d.get("code", 0),
            data=d.get("data"),
            message=d.get("message"),
        )


class RAGFlowService:
    """
    RAGFlow API client with circuit breaker and retry logic.

    Features:
    - Dataset (knowledge base) CRUD
    - Document upload and management
    - Chunk management
    - Semantic retrieval with metadata filtering
    - GraphRAG knowledge graph
    - Chat assistant integration
    """

    def __init__(self, config: Optional[RAGFlowConfig] = None):
        self.config = config or get_settings().ragflow
        self._client: Optional[httpx.AsyncClient] = None
        self._circuit_breaker = CircuitBreaker(
            threshold=self.config.circuit_breaker_threshold,
            timeout=self.config.circuit_breaker_timeout,
        )

    @property
    def is_configured(self) -> bool:
        """Check if RAGFlow is properly configured."""
        return self.config.is_configured

    @property
    def circuit_state(self) -> str:
        """Get current circuit breaker state."""
        return self._circuit_breaker.state.value

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.config.api_url,
                timeout=httpx.Timeout(self.config.timeout),
                headers=self._get_headers(),
            )
        return self._client

    def _get_headers(self) -> dict:
        """Get request headers with authentication."""
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        return headers

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs,
    ) -> RAGFlowResponse:
        """
        Make HTTP request with circuit breaker and retry.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            path: API path (without base URL)
            **kwargs: Additional arguments for httpx request

        Returns:
            RAGFlowResponse with parsed data

        Raises:
            RAGFlowServiceUnavailable: If circuit is open
            RAGFlowAuthError: If authentication fails
            RAGFlowError: For other API errors
        """
        if await self._circuit_breaker.is_open():
            raise RAGFlowServiceUnavailable(
                "RAGFlow service is unavailable (circuit breaker open)",
                code=503,
            )

        client = await self._get_client()
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                response = await client.request(method, path, **kwargs)

                if response.status_code == 401:
                    raise RAGFlowAuthError(
                        "RAGFlow authentication failed. Check API key.",
                        code=401,
                    )

                if response.status_code == 404:
                    return RAGFlowResponse(
                        success=False,
                        code=404,
                        message="Resource not found",
                    )

                response.raise_for_status()

                data = response.json()
                result = RAGFlowResponse.from_dict(data)

                await self._circuit_breaker.record_success()
                return result

            except httpx.HTTPStatusError as e:
                last_error = e
                if e.response.status_code >= 500:
                    await self._circuit_breaker.record_failure()
                    if attempt < self.config.max_retries:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                        continue
                raise RAGFlowError(
                    f"HTTP error: {e.response.status_code}",
                    code=e.response.status_code,
                )

            except httpx.TimeoutException:
                last_error = httpx.TimeoutException("Request timeout")
                await self._circuit_breaker.record_failure()
                if attempt < self.config.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue

            except httpx.RequestError as e:
                last_error = e
                await self._circuit_breaker.record_failure()
                if attempt < self.config.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue

        raise RAGFlowError(f"Request failed after {self.config.max_retries + 1} attempts: {last_error}")

    # ==================== Health Check ====================

    async def health_check(self) -> dict:
        """
        Check RAGFlow service health.

        Returns:
            dict with status, latency, and circuit state
        """
        start = time.time()
        try:
            response = await self._request("GET", "/datasets", params={"page": 1, "page_size": 1})
            latency = (time.time() - start) * 1000  # ms
            return {
                "status": "healthy" if response.success else "degraded",
                "latency_ms": round(latency, 2),
                "circuit_state": self.circuit_state,
                "configured": self.is_configured,
            }
        except RAGFlowServiceUnavailable:
            return {
                "status": "unhealthy",
                "latency_ms": None,
                "circuit_state": self.circuit_state,
                "configured": self.is_configured,
                "message": "Circuit breaker open",
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "latency_ms": None,
                "circuit_state": self.circuit_state,
                "configured": self.is_configured,
                "message": str(e),
            }

    # ==================== Dataset (Knowledge Base) APIs ====================

    async def create_dataset(
        self,
        name: str,
        description: Optional[str] = None,
        embedding_model: Optional[str] = None,
        chunk_method: str = "naive",
        parser_config: Optional[dict] = None,
        permission: str = "me",
    ) -> RAGFlowResponse:
        """
        Create a new dataset (knowledge base).

        Args:
            name: Dataset name (max 128 chars)
            description: Optional description
            embedding_model: Embedding model (default: BAAI/bge-large-zh-v1.5@BAAI)
            chunk_method: Chunking method (naive, qa, paper, book, etc.)
            parser_config: Parser configuration based on chunk_method
            permission: Access permission (me, team)

        Returns:
            RAGFlowResponse with created dataset data
        """
        payload = {
            "name": name,
            "chunk_method": chunk_method,
            "permission": permission,
        }
        if description:
            payload["description"] = description
        if embedding_model:
            payload["embedding_model"] = embedding_model
        if parser_config:
            payload["parser_config"] = parser_config

        return await self._request("POST", "/datasets", json=payload)

    async def list_datasets(
        self,
        page: int = 1,
        page_size: int = 20,
        name: Optional[str] = None,
    ) -> RAGFlowResponse:
        """
        List datasets with pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            name: Filter by name (optional)

        Returns:
            RAGFlowResponse with list of datasets
        """
        params = {"page": page, "page_size": page_size}
        if name:
            params["name"] = name
        return await self._request("GET", "/datasets", params=params)

    async def get_dataset(self, dataset_id: str) -> RAGFlowResponse:
        """Get dataset by ID."""
        response = await self.list_datasets(page=1, page_size=100)
        if response.success and response.data:
            for ds in response.data:
                if ds.get("id") == dataset_id:
                    return RAGFlowResponse(success=True, code=0, data=ds)
        return RAGFlowResponse(success=False, code=404, message="Dataset not found")

    async def update_dataset(
        self,
        dataset_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        parser_config: Optional[dict] = None,
    ) -> RAGFlowResponse:
        """Update dataset configuration."""
        payload = {}
        if name:
            payload["name"] = name
        if description:
            payload["description"] = description
        if parser_config:
            payload["parser_config"] = parser_config

        return await self._request("PUT", f"/datasets/{dataset_id}", json=payload)

    async def delete_dataset(self, dataset_id: str) -> RAGFlowResponse:
        """Delete dataset and all its documents."""
        return await self._request("DELETE", "/datasets", params={"ids": dataset_id})

    # ==================== Document APIs ====================

    async def upload_document(
        self,
        dataset_id: str,
        file_content: bytes,
        filename: str,
    ) -> RAGFlowResponse:
        """
        Upload a document to a dataset.

        Args:
            dataset_id: Target dataset ID
            file_content: File content as bytes
            filename: Original filename

        Returns:
            RAGFlowResponse with document info
        """
        client = await self._get_client()

        # Use multipart/form-data for file upload
        files = {"file": (filename, file_content)}

        try:
            response = await client.post(
                f"/datasets/{dataset_id}/documents",
                files=files,
                headers={"Authorization": f"Bearer {self.config.api_key}"},
            )
            response.raise_for_status()
            return RAGFlowResponse.from_dict(response.json())
        except Exception as e:
            logger.error(f"Document upload failed: {e}")
            raise RAGFlowError(f"Document upload failed: {e}")

    async def list_documents(
        self,
        dataset_id: str,
        page: int = 1,
        page_size: int = 30,
        keywords: Optional[str] = None,
    ) -> RAGFlowResponse:
        """List documents in a dataset."""
        params = {"page": page, "page_size": page_size}
        if keywords:
            params["keywords"] = keywords
        return await self._request("GET", f"/datasets/{dataset_id}/documents", params=params)

    async def delete_document(self, dataset_id: str, document_id: str) -> RAGFlowResponse:
        """Delete a document from dataset."""
        return await self._request(
            "DELETE",
            f"/datasets/{dataset_id}/documents",
            params={"ids": document_id},
        )

    # ==================== Chunk APIs ====================

    async def parse_documents(self, dataset_id: str, document_ids: Optional[list[str]] = None) -> RAGFlowResponse:
        """
        Trigger document parsing (chunking).

        Args:
            dataset_id: Dataset ID
            document_ids: Optional list of document IDs to parse (all if None)
        """
        payload = {}
        if document_ids:
            payload["document_ids"] = document_ids
        return await self._request("POST", f"/datasets/{dataset_id}/chunks", json=payload)

    async def stop_parsing(self, dataset_id: str) -> RAGFlowResponse:
        """Stop document parsing."""
        return await self._request("DELETE", f"/datasets/{dataset_id}/chunks")

    async def list_chunks(
        self,
        dataset_id: str,
        document_id: str,
        page: int = 1,
        page_size: int = 30,
        keywords: Optional[str] = None,
    ) -> RAGFlowResponse:
        """List chunks of a document."""
        params = {"page": page, "page_size": page_size}
        if keywords:
            params["keywords"] = keywords
        return await self._request(
            "GET",
            f"/datasets/{dataset_id}/documents/{document_id}/chunks",
            params=params,
        )

    async def update_chunk(
        self,
        dataset_id: str,
        document_id: str,
        chunk_id: str,
        content: Optional[str] = None,
        available: Optional[bool] = None,
    ) -> RAGFlowResponse:
        """Update chunk content or availability."""
        payload = {}
        if content is not None:
            payload["content"] = content
        if available is not None:
            payload["available"] = available
        return await self._request(
            "PUT",
            f"/datasets/{dataset_id}/documents/{document_id}/chunks/{chunk_id}",
            json=payload,
        )

    # ==================== Retrieval APIs ====================

    async def retrieve(
        self,
        question: str,
        dataset_ids: Optional[list[str]] = None,
        document_ids: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = 30,
        similarity_threshold: Optional[float] = None,
        vector_similarity_weight: Optional[float] = None,
        top_k: Optional[int] = None,
        keyword: bool = False,
        highlight: bool = False,
        rerank_id: Optional[str] = None,
        metadata_condition: Optional[dict] = None,
    ) -> RAGFlowResponse:
        """
        Retrieve relevant chunks from datasets.

        Args:
            question: Query text
            dataset_ids: List of dataset IDs to search
            document_ids: List of document IDs to search (alternative to dataset_ids)
            page: Page number
            page_size: Results per page
            similarity_threshold: Minimum similarity score (0.0-1.0)
            vector_similarity_weight: Weight for vector similarity (0.0-1.0)
            top_k: Number of candidates for vector search
            keyword: Enable keyword matching
            highlight: Enable highlight in results
            rerank_id: Reranker model ID
            metadata_condition: Metadata filter conditions

        Returns:
            RAGFlowResponse with matching chunks
        """
        payload: dict[str, Any] = {
            "question": question,
            "page": page,
            "page_size": page_size,
        }

        if dataset_ids:
            payload["dataset_ids"] = dataset_ids
        if document_ids:
            payload["document_ids"] = document_ids
        if similarity_threshold is not None:
            payload["similarity_threshold"] = similarity_threshold
        if vector_similarity_weight is not None:
            payload["vector_similarity_weight"] = vector_similarity_weight
        if top_k is not None:
            payload["top_k"] = top_k
        if keyword:
            payload["keyword"] = keyword
        if highlight:
            payload["highlight"] = highlight
        if rerank_id:
            payload["rerank_id"] = rerank_id
        if metadata_condition:
            payload["metadata_condition"] = metadata_condition

        return await self._request("POST", "/retrieval", json=payload)

    # ==================== GraphRAG APIs ====================

    async def run_graphrag(self, dataset_id: str) -> RAGFlowResponse:
        """Trigger knowledge graph construction."""
        return await self._request("POST", f"/datasets/{dataset_id}/run_graphrag")

    async def trace_graphrag(self, dataset_id: str) -> RAGFlowResponse:
        """Check knowledge graph construction status."""
        return await self._request("GET", f"/datasets/{dataset_id}/trace_graphrag")

    async def get_knowledge_graph(self, dataset_id: str) -> RAGFlowResponse:
        """Get knowledge graph data for visualization."""
        return await self._request("GET", f"/datasets/{dataset_id}/knowledge_graph")

    # ==================== Chat APIs ====================

    async def create_chat(
        self,
        name: str,
        dataset_ids: list[str],
        llm_model: Optional[str] = None,
        prompt: Optional[str] = None,
    ) -> RAGFlowResponse:
        """Create a chat assistant linked to datasets."""
        payload = {
            "name": name,
            "dataset_ids": dataset_ids,
        }
        if llm_model:
            payload["llm_model"] = llm_model
        if prompt:
            payload["prompt"] = prompt
        return await self._request("POST", "/chats", json=payload)

    async def list_chats(self, page: int = 1, page_size: int = 20) -> RAGFlowResponse:
        """List chat assistants."""
        return await self._request("GET", "/chats", params={"page": page, "page_size": page_size})

    async def delete_chat(self, chat_id: str) -> RAGFlowResponse:
        """Delete a chat assistant."""
        return await self._request("DELETE", "/chats", params={"ids": chat_id})

    async def create_session(self, chat_id: str, name: Optional[str] = None) -> RAGFlowResponse:
        """Create a chat session."""
        payload = {}
        if name:
            payload["name"] = name
        return await self._request("POST", f"/chats/{chat_id}/sessions", json=payload)

    async def list_sessions(self, chat_id: str, page: int = 1, page_size: int = 20) -> RAGFlowResponse:
        """List sessions for a chat assistant."""
        return await self._request(
            "GET",
            f"/chats/{chat_id}/sessions",
            params={"page": page, "page_size": page_size},
        )


# Singleton instance
_ragflow_service: Optional[RAGFlowService] = None


def get_ragflow_service() -> RAGFlowService:
    """Get the RAGFlow service singleton."""
    global _ragflow_service
    if _ragflow_service is None:
        _ragflow_service = RAGFlowService()
    return _ragflow_service


async def close_ragflow_service() -> None:
    """Close the RAGFlow service."""
    global _ragflow_service
    if _ragflow_service:
        await _ragflow_service.close()
        _ragflow_service = None
