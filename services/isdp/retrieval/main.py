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
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceSettings, get_settings
from indexer.document_processor import ChunkConfig, DocumentChunk, DocumentProcessor
from indexer.embedding_generator import EmbeddingGenerator
from indexer.milvus_indexer import MilvusIndexer
from retriever.dense_retriever import DenseRetriever, RetrievalResponse
from retriever.hybrid_retriever import HybridRetriever
from retriever.reranker import Reranker
from rag_pipeline import RAGPipeline, RAGResponse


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
_shutdown_event: Optional[asyncio.Event] = None


# =============================================================================
# Application Lifecycle
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _document_processor, _embedding_generator
    global _milvus_indexer, _dense_retriever, _hybrid_retriever
    global _reranker, _rag_pipeline, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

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

    print(f"ISDP Retrieval Service started on {_settings.host}:{_settings.port}")
    print(f"Mode: {'Development (Mock)' if use_mock else 'Production'}")

    yield

    # Cleanup
    print("Shutting down ISDP Retrieval Service...")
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


# =============================================================================
# Health & Status Endpoints
# =============================================================================


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        uptime_seconds=uptime,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    ready = (
        _milvus_indexer is not None
        and _milvus_indexer.is_connected
        and _embedding_generator is not None
        and _embedding_generator.is_initialized
    )
    if not ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"ready": True}


@app.get("/api/v1/config")
async def get_config() -> dict:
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
        docs_to_insert.append({
            "id": chunk.id,
            "content": chunk.content,
            "source": chunk.metadata.source,
            "title": chunk.metadata.title or "",
            "chunk_index": chunk.chunk_index,
            "created_at": chunk.metadata.created_at.isoformat(),
        })

    # Insert into Milvus
    import numpy as np
    embeddings_array = np.array(embedding_result.embeddings, dtype=np.float32)
    insert_response = await _milvus_indexer.insert(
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
            docs_to_insert.append({
                "id": chunk.id,
                "content": chunk.content,
                "source": chunk.metadata.source,
                "title": chunk.metadata.title or "",
                "chunk_index": chunk.chunk_index,
                "created_at": chunk.metadata.created_at.isoformat(),
            })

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
async def search_documents(request: SearchRequest) -> RetrievalResponse:
    """
    Search for similar documents.

    Performs semantic search with optional hybrid retrieval and reranking.
    """
    if _dense_retriever is None or _hybrid_retriever is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    # Determine retriever to use
    use_hybrid = request.use_hybrid
    if use_hybrid is None:
        use_hybrid = _settings.retrieval.enable_hybrid

    retriever = _hybrid_retriever if use_hybrid else _dense_retriever

    # Perform retrieval
    response = await retriever.retrieve(
        query=request.query,
        top_k=request.top_k,
        collection_name=request.collection_name,
        score_threshold=request.score_threshold,
    )

    # Optionally apply reranking
    use_rerank = request.use_rerank
    if use_rerank is None:
        use_rerank = _settings.retrieval.enable_rerank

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

    return response


# =============================================================================
# RAG Endpoints
# =============================================================================


@app.post("/v1/rag", response_model=RAGResponse)
async def rag_query(request: RAGRequest) -> RAGResponse:
    """
    RAG query: retrieve context and generate answer.

    Performs retrieval, optional reranking, context building,
    and LLM-based answer generation.
    """
    if _rag_pipeline is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    response = await _rag_pipeline.query(
        query=request.query,
        top_k=request.top_k,
        rerank_top_k=request.rerank_top_k,
        collection_name=request.collection_name,
        system_prompt=request.system_prompt,
    )

    return response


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
