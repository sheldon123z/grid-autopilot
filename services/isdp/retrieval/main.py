"""
ISDP Retrieval Service - Main Entry Point.

This service provides RAG (Retrieval-Augmented Generation) capabilities
for the Intelligent Scheduling Decision Platform, enabling semantic search
and knowledge-based question answering for power grid operations.

Performance targets:
- Retrieval latency: P99 <100ms
- RAG latency: P99 <3s (with LLM generation)
- Availability: 99.9%
"""

import asyncio
import logging
import os
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from config import ServiceSettings, get_settings
from indexer.document_processor import ChunkConfig, DocumentChunk, DocumentProcessor
from indexer.embedding_generator import EmbeddingGenerator
from indexer.milvus_indexer import MilvusIndexer
from retriever.dense_retriever import DenseRetriever, RetrievalResponse
from retriever.hybrid_retriever import HybridRetriever
from retriever.reranker import Reranker
from rag_pipeline import RAGPipeline, RAGResponse

# Shared infrastructure modules
from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_async_function,
    add_span_attribute,
    add_span_event,
)
from auth import (
    get_current_user_with_org,
    TokenData,
)
from auth.integration_template import setup_service_auth

logger = logging.getLogger(__name__)


# =============================================================================
# Request/Response Models
# =============================================================================


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service health status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(default="1.0.0", description="Service version")
    uptime_seconds: float = Field(default=0.0, description="Service uptime")


class IndexDocumentRequest(BaseModel):
    """Request for indexing documents."""

    documents: list[dict[str, Any]] = Field(
        ...,
        description="Documents to index with 'content' and optional 'source', 'title' fields",
    )
    collection_name: Optional[str] = Field(
        default=None,
        description="Target collection name",
    )
    chunk_size: Optional[int] = Field(
        default=None,
        ge=100,
        le=4096,
        description="Chunk size for splitting",
    )
    chunk_overlap: Optional[int] = Field(
        default=None,
        ge=0,
        le=500,
        description="Overlap between chunks",
    )


class IndexResponse(BaseModel):
    """Response from indexing operation."""

    success: bool = Field(..., description="Whether indexing succeeded")
    document_count: int = Field(default=0, description="Number of documents indexed")
    chunk_count: int = Field(default=0, description="Number of chunks created")
    collection_name: str = Field(default="", description="Target collection")
    took_ms: float = Field(default=0.0, description="Indexing time in milliseconds")


class SearchRequest(BaseModel):
    """Request for document search."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="Search query",
    )
    top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=100,
        description="Number of results",
    )
    collection_name: Optional[str] = Field(
        default=None,
        description="Collection to search",
    )
    use_hybrid: Optional[bool] = Field(
        default=None,
        description="Use hybrid retrieval",
    )
    use_rerank: Optional[bool] = Field(
        default=None,
        description="Apply reranking",
    )
    score_threshold: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Minimum score threshold",
    )


class RAGRequest(BaseModel):
    """Request for RAG query."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="User question",
    )
    top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=50,
        description="Number of documents to retrieve",
    )
    rerank_top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=20,
        description="Number of documents after reranking",
    )
    collection_name: Optional[str] = Field(
        default=None,
        description="Collection to search",
    )
    system_prompt: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Custom system prompt",
    )


class CollectionStatsResponse(BaseModel):
    """Collection statistics response."""

    collection_name: str = Field(..., description="Collection name")
    document_count: int = Field(default=0, description="Number of documents")
    dim: int = Field(default=0, description="Embedding dimension")
    index_type: str = Field(default="", description="Index type")


# =============================================================================
# Global Service State
# =============================================================================

_start_time: Optional[datetime] = None
_settings: Optional[ServiceSettings] = None
_document_processor: Optional[DocumentProcessor] = None
_embedding_generator: Optional[EmbeddingGenerator] = None
_milvus_indexer: Optional[MilvusIndexer] = None
_dense_retriever: Optional[DenseRetriever] = None
_hybrid_retriever: Optional[HybridRetriever] = None
_reranker: Optional[Reranker] = None
_rag_pipeline: Optional[RAGPipeline] = None
_health_checker: Optional[HealthChecker] = None
_shutdown_event: Optional[asyncio.Event] = None


# =============================================================================
# Application Lifecycle
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _document_processor, _embedding_generator
    global _milvus_indexer, _dense_retriever, _hybrid_retriever
    global _reranker, _rag_pipeline, _health_checker, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _settings.jwt_secret_key
            if hasattr(_settings, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="isdp-retrieval",
    )

    # Initialize distributed tracing
    jaeger_endpoint = None  # Set from environment if needed
    if _settings.environment == "production" and jaeger_endpoint:
        setup_tracing(
            service_name="isdp-retrieval",
            jaeger_endpoint=jaeger_endpoint,
            sampling_rate=0.1,  # 10% sampling in production
        )
        logger.info(f"Distributed tracing enabled with Jaeger endpoint: {jaeger_endpoint}")
    else:
        # Console export in development
        setup_tracing(
            service_name="isdp-retrieval",
            console_export=_settings.debug,
            sampling_rate=1.0,  # 100% sampling in development
        )
        if _settings.debug:
            logger.info("Distributed tracing enabled with console export (debug mode)")

    # Determine if we should use mock implementations
    use_mock = _settings.environment == "development" or _settings.debug

    # Initialize components
    _document_processor = DocumentProcessor(_settings.chunk)

    _embedding_generator = EmbeddingGenerator(
        config=_settings.embedding,
        use_mock=use_mock,
    )
    await _embedding_generator.initialize()

    _milvus_indexer = MilvusIndexer(
        config=_settings.milvus,
        use_mock=use_mock,
    )
    await _milvus_indexer.connect()
    await _milvus_indexer.create_collection()

    _dense_retriever = DenseRetriever(
        embedding_generator=_embedding_generator,
        milvus_indexer=_milvus_indexer,
        config=_settings.retrieval,
    )

    _hybrid_retriever = HybridRetriever(
        dense_retriever=_dense_retriever,
        config=_settings.retrieval,
    )

    _reranker = Reranker(
        config=_settings.reranker,
        use_mock=use_mock,
    )
    await _reranker.initialize()

    _rag_pipeline = RAGPipeline(
        retriever=_hybrid_retriever if _settings.retrieval.enable_hybrid else _dense_retriever,
        reranker=_reranker if _settings.retrieval.enable_rerank else None,
        llm_config=_settings.llm,
        retrieval_config=_settings.retrieval,
        use_mock_llm=use_mock,
    )
    await _rag_pipeline.initialize()

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="isdp-retrieval",
        version="1.0.0",
    )

    # Register health checks
    async def check_milvus_connection() -> tuple[bool, str]:
        """Check Milvus vector database connection."""
        if _milvus_indexer is None:
            return False, "Milvus indexer not initialized"
        if not _milvus_indexer.is_connected:
            return False, "Milvus not connected"
        return True, "Milvus connected"

    async def check_embedding_generator() -> tuple[bool, str]:
        """Check embedding generator status."""
        if _embedding_generator is None:
            return False, "Embedding generator not initialized"
        if not _embedding_generator.is_initialized:
            return False, "Embedding generator not initialized"
        return True, f"Embedding generator ready (model: {_settings.embedding.model_name})"

    async def check_rag_pipeline() -> tuple[bool, str]:
        """Check RAG pipeline readiness."""
        if _rag_pipeline is None:
            return False, "RAG pipeline not initialized"
        if not _rag_pipeline.is_initialized:
            return False, "RAG pipeline not initialized"
        return True, "RAG pipeline ready"

    _health_checker.add_check(
        "milvus",
        check_milvus_connection,
        timeout=5.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "embedding_generator",
        check_embedding_generator,
        timeout=3.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "rag_pipeline",
        check_rag_pipeline,
        timeout=2.0,
        required_for_readiness=True,
    )

    logger.info(f"ISDP Retrieval Service started on {_settings.host}:{_settings.port}")
    logger.info(f"Mode: {'Development (Mock)' if use_mock else 'Production'}")

    yield

    # Cleanup
    logger.info("Shutting down ISDP Retrieval Service...")
    if _milvus_indexer:
        await _milvus_indexer.disconnect()
    _shutdown_event.set()


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title="ISDP Retrieval Service",
    description="RAG-based knowledge retrieval for Intelligent Scheduling Decision Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI instrumentation for tracing
setup_fastapi_tracing(app, service_name="isdp-retrieval")


# =============================================================================
# Health & Status Endpoints
# =============================================================================


@app.get("/health")
async def health_check() -> dict:
    """
    Detailed health check endpoint (Kubernetes-compatible).

    Returns comprehensive health status with all registered checks.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-retrieval", "Health checker not initialized")

    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """
    Liveness probe endpoint (Kubernetes-compatible).

    Simple check to verify the service is running.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-retrieval", "Health checker not initialized")

    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """
    Readiness probe endpoint (Kubernetes-compatible).

    Checks if the service is ready to accept traffic (Milvus connected, embeddings ready, RAG initialized).
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-retrieval", "Health checker not initialized")

    return _health_checker.readiness()


@app.get("/api/v1/config")
async def get_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get service configuration."""
    if _rag_pipeline is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return _rag_pipeline.get_config()


# =============================================================================
# Indexing Endpoints
# =============================================================================


@app.post("/v1/index", response_model=IndexResponse)
async def index_documents(request: IndexDocumentRequest) -> IndexResponse:
    """
    Index documents for retrieval.

    Processes documents, generates embeddings, and stores in vector database.
    """
    import time

    start_time = time.time()

    if _document_processor is None or _embedding_generator is None or _milvus_indexer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    if not request.documents:
        raise HTTPException(status_code=400, detail="No documents provided")

    # Override chunk config if provided
    chunk_config = ChunkConfig(
        chunk_size=request.chunk_size or _settings.chunk.chunk_size,
        chunk_overlap=request.chunk_overlap or _settings.chunk.chunk_overlap,
    )
    processor = DocumentProcessor(chunk_config)

    all_chunks: list[DocumentChunk] = []
    documents_for_bm25: list[tuple[str, str]] = []

    for doc_data in request.documents:
        content = doc_data.get("content", "")
        if not content:
            continue

        source = doc_data.get("source", "api_upload")
        title = doc_data.get("title")

        # Create document from text
        document = processor.load_from_text(
            text=content,
            source=source,
            title=title,
        )

        # Process into chunks
        chunks = processor.process_document(document)
        all_chunks.extend(chunks)

        # Store for BM25 indexing
        for chunk in chunks:
            documents_for_bm25.append((chunk.id, chunk.content))

    if not all_chunks:
        return IndexResponse(
            success=True,
            document_count=0,
            chunk_count=0,
            collection_name=request.collection_name or _settings.milvus.collection_name,
            took_ms=(time.time() - start_time) * 1000,
        )

    # Generate embeddings
    chunk_contents = [chunk.content for chunk in all_chunks]
    embedding_result = await _embedding_generator.encode(chunk_contents)

    # Prepare documents for indexing
    docs_to_insert = []
    for chunk, embedding in zip(all_chunks, embedding_result.embeddings):
        docs_to_insert.append(
            {
                "id": chunk.id,
                "content": chunk.content,
                "source": chunk.metadata.source,
                "title": chunk.metadata.title or "",
                "chunk_index": chunk.chunk_index,
                "created_at": chunk.metadata.created_at.isoformat(),
            }
        )

    # Insert into Milvus
    import numpy as np

    embeddings_array = np.array(embedding_result.embeddings, dtype=np.float32)
    await _milvus_indexer.insert(
        documents=docs_to_insert,
        embeddings=embeddings_array,
        collection_name=request.collection_name,
    )

    # Update hybrid retriever's BM25 index
    if _hybrid_retriever:
        doc_ids = [d[0] for d in documents_for_bm25]
        doc_contents = [d[1] for d in documents_for_bm25]
        _hybrid_retriever.index_documents(doc_ids, doc_contents)

    took_ms = (time.time() - start_time) * 1000

    return IndexResponse(
        success=True,
        document_count=len(request.documents),
        chunk_count=len(all_chunks),
        collection_name=request.collection_name or _settings.milvus.collection_name,
        took_ms=took_ms,
    )


@app.post("/v1/index/file", response_model=IndexResponse)
async def index_file(
    file: UploadFile = File(...),
    collection_name: Optional[str] = Query(default=None),
    chunk_size: Optional[int] = Query(default=None, ge=100, le=4096),
    chunk_overlap: Optional[int] = Query(default=None, ge=0, le=500),
) -> IndexResponse:
    """
    Index a file (PDF, TXT, or Markdown).

    Uploads, processes, and indexes document file.
    """
    import tempfile
    import time

    start_time = time.time()

    if _document_processor is None or _embedding_generator is None or _milvus_indexer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    # Check file extension
    filename = file.filename or "uploaded_file.txt"
    suffix = Path(filename).suffix.lower()
    if suffix not in [".pdf", ".txt", ".md", ".markdown"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {suffix}. Supported: .pdf, .txt, .md",
        )

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # Override chunk config if provided
        chunk_config = ChunkConfig(
            chunk_size=chunk_size or _settings.chunk.chunk_size,
            chunk_overlap=chunk_overlap or _settings.chunk.chunk_overlap,
        )
        processor = DocumentProcessor(chunk_config)

        # Load and process document
        document = processor.load_document(tmp_path)
        document.metadata.source = filename
        chunks = processor.process_document(document)

        if not chunks:
            return IndexResponse(
                success=True,
                document_count=1,
                chunk_count=0,
                collection_name=collection_name or _settings.milvus.collection_name,
                took_ms=(time.time() - start_time) * 1000,
            )

        # Generate embeddings
        chunk_contents = [chunk.content for chunk in chunks]
        embedding_result = await _embedding_generator.encode(chunk_contents)

        # Prepare documents for indexing
        docs_to_insert = []
        for chunk, embedding in zip(chunks, embedding_result.embeddings):
            docs_to_insert.append(
                {
                    "id": chunk.id,
                    "content": chunk.content,
                    "source": chunk.metadata.source,
                    "title": chunk.metadata.title or "",
                    "chunk_index": chunk.chunk_index,
                    "created_at": chunk.metadata.created_at.isoformat(),
                }
            )

        # Insert into Milvus
        import numpy as np

        embeddings_array = np.array(embedding_result.embeddings, dtype=np.float32)
        await _milvus_indexer.insert(
            documents=docs_to_insert,
            embeddings=embeddings_array,
            collection_name=collection_name,
        )

        # Update hybrid retriever's BM25 index
        if _hybrid_retriever:
            doc_ids = [c.id for c in chunks]
            doc_contents = [c.content for c in chunks]
            _hybrid_retriever.index_documents(doc_ids, doc_contents)

        took_ms = (time.time() - start_time) * 1000

        return IndexResponse(
            success=True,
            document_count=1,
            chunk_count=len(chunks),
            collection_name=collection_name or _settings.milvus.collection_name,
            took_ms=took_ms,
        )

    finally:
        # Cleanup temp file
        Path(tmp_path).unlink(missing_ok=True)


@app.get("/v1/collections/{collection_name}/stats", response_model=CollectionStatsResponse)
async def get_collection_stats(collection_name: str) -> CollectionStatsResponse:
    """Get collection statistics."""
    if _milvus_indexer is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    stats = await _milvus_indexer.get_collection_stats(collection_name)

    return CollectionStatsResponse(
        collection_name=stats["collection_name"],
        document_count=stats["count"],
        dim=stats["dim"],
        index_type=stats["index_type"],
    )


# =============================================================================
# Search Endpoints
# =============================================================================


@app.post("/v1/search", response_model=RetrievalResponse)
@trace_async_function(span_name="search_documents")
async def search_documents(request: SearchRequest) -> RetrievalResponse:
    """
    Search for similar documents.

    Performs semantic search with optional hybrid retrieval and reranking.
    """
    if _dense_retriever is None or _hybrid_retriever is None:
        raise ServiceUnavailableError("isdp-retrieval", "Retrieval service not initialized")

    # Add trace attributes
    use_hybrid = (
        request.use_hybrid if request.use_hybrid is not None else _settings.retrieval.enable_hybrid
    )
    use_rerank = (
        request.use_rerank if request.use_rerank is not None else _settings.retrieval.enable_rerank
    )

    add_span_attribute("request.query_length", len(request.query))
    add_span_attribute("request.top_k", request.top_k or _settings.retrieval.top_k)
    add_span_attribute("request.use_hybrid", use_hybrid)
    add_span_attribute("request.use_rerank", use_rerank)
    add_span_attribute(
        "request.collection", request.collection_name or _settings.milvus.collection_name
    )

    try:
        # Determine retriever to use
        retriever = _hybrid_retriever if use_hybrid else _dense_retriever

        # Perform retrieval
        response = await retriever.retrieve(
            query=request.query,
            top_k=request.top_k,
            collection_name=request.collection_name,
            score_threshold=request.score_threshold,
        )

        add_span_event(
            "retrieval_completed",
            {
                "result_count": len(response.results),
                "latency_ms": response.took_ms,
            },
        )

        # Optionally apply reranking
        if use_rerank and _reranker and response.results:
            rerank_response = await _reranker.rerank(
                query=request.query,
                results=response.results,
                top_k=request.top_k or _settings.retrieval.rerank_top_k,
            )

            # Convert rerank results back to retrieval results
            from retriever.dense_retriever import RetrievalResult

            response.results = [
                RetrievalResult(
                    id=r.id,
                    content=r.content,
                    score=r.final_score,
                    source=r.source,
                    metadata=r.metadata,
                )
                for r in rerank_response.results
            ]
            response.took_ms += rerank_response.took_ms

            add_span_event(
                "reranking_completed",
                {
                    "result_count": len(response.results),
                    "rerank_latency_ms": rerank_response.took_ms,
                },
            )

        # Add final response metrics
        add_span_attribute("response.result_count", len(response.results))
        add_span_attribute("response.total_latency_ms", response.took_ms)

        return response
    except Exception as e:
        add_span_event("search_failed", {"error": str(e)})
        raise GridAutopilotError(f"Search failed: {str(e)}", status_code=500)


# =============================================================================
# RAG Endpoints
# =============================================================================


@app.post("/v1/rag", response_model=RAGResponse)
@trace_async_function(span_name="rag_query")
async def rag_query(request: RAGRequest) -> RAGResponse:
    """
    RAG query: retrieve context and generate answer.

    Performs retrieval, optional reranking, context building,
    and LLM-based answer generation.
    """
    if _rag_pipeline is None:
        raise ServiceUnavailableError("isdp-retrieval", "RAG pipeline not initialized")

    # Add trace attributes
    add_span_attribute("request.query_length", len(request.query))
    add_span_attribute("request.top_k", request.top_k or _settings.retrieval.top_k)
    add_span_attribute(
        "request.rerank_top_k", request.rerank_top_k or _settings.retrieval.rerank_top_k
    )
    add_span_attribute(
        "request.collection", request.collection_name or _settings.milvus.collection_name
    )
    if request.system_prompt:
        add_span_attribute("request.custom_system_prompt", True)

    try:
        response = await _rag_pipeline.query(
            query=request.query,
            top_k=request.top_k,
            rerank_top_k=request.rerank_top_k,
            collection_name=request.collection_name,
            system_prompt=request.system_prompt,
        )

        # Add response metrics
        add_span_attribute("response.retrieved_count", len(response.retrieved_chunks))
        add_span_attribute("response.answer_length", len(response.answer))
        add_span_attribute("response.retrieval_latency_ms", response.retrieval_took_ms)
        add_span_attribute("response.generation_latency_ms", response.generation_took_ms)
        add_span_attribute("response.total_latency_ms", response.total_took_ms)

        add_span_event(
            "rag_completed",
            {
                "retrieved_chunks": len(response.retrieved_chunks),
                "answer_length": len(response.answer),
                "total_latency_ms": response.total_took_ms,
            },
        )

        return response
    except Exception as e:
        add_span_event("rag_failed", {"error": str(e)})
        raise GridAutopilotError(f"RAG query failed: {str(e)}", status_code=500)


# =============================================================================
# Main Entry Point
# =============================================================================


def handle_shutdown(signum: int, frame) -> None:
    """Handle shutdown signals."""
    print(f"Received signal {signum}, initiating shutdown...")
    if _shutdown_event:
        _shutdown_event.set()


def main() -> None:
    """Main entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1,
    )


if __name__ == "__main__":
    main()
