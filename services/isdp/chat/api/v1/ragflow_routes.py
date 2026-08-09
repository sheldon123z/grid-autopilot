"""
RAGFlow API Routes - Proxy endpoints for RAGFlow knowledge base.

Provides API proxy layer for:
- Dataset (knowledge base) management
- Document upload and parsing
- Chunk management
- Semantic retrieval
- GraphRAG knowledge graph
- Chat assistant integration
"""

import logging
from typing import Any, Optional

from auth import TokenData, get_current_user_with_org
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ...services.ragflow_service import (RAGFlowAuthError, RAGFlowError,
                                         RAGFlowResponse,
                                         RAGFlowServiceUnavailable,
                                         get_ragflow_service)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ragflow", tags=["RAGFlow Knowledge Base"])


# ==================== Request/Response Models ====================


class CreateDatasetRequest(BaseModel):
    """Request to create a dataset."""

    name: str = Field(..., max_length=128, description="Dataset name")
    description: str | None = Field(None, description="Dataset description")
    embedding_model: str | None = Field(None, description="Embedding model")
    chunk_method: str = Field(
        default="naive",
        description="Chunking method: naive, qa, paper, book, laws, table, knowledge-graph, etc.",
    )
    parser_config: dict | None = Field(None, description="Parser configuration")
    permission: str = Field(default="me", description="Access permission: me, team")


class UpdateDatasetRequest(BaseModel):
    """Request to update a dataset."""

    name: str | None = Field(None, max_length=128)
    description: str | None = None
    parser_config: dict | None = None


class RetrievalRequest(BaseModel):
    """Request for retrieval search."""

    question: str = Field(..., min_length=1, description="Query text")
    dataset_ids: list[str] | None = Field(None, description="Dataset IDs to search")
    document_ids: list[str] | None = Field(None, description="Document IDs to search")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=30, ge=1, le=100)
    similarity_threshold: float | None = Field(None, ge=0.0, le=1.0)
    vector_similarity_weight: float | None = Field(None, ge=0.0, le=1.0)
    top_k: int | None = Field(None, ge=1, le=1024)
    keyword: bool = Field(default=False, description="Enable keyword matching")
    highlight: bool = Field(default=False, description="Enable highlight in results")
    rerank_id: str | None = Field(None, description="Reranker model ID")
    metadata_condition: dict | None = Field(None, description="Metadata filter conditions")


class UpdateChunkRequest(BaseModel):
    """Request to update a chunk."""

    content: str | None = None
    available: bool | None = None


class CreateChatRequest(BaseModel):
    """Request to create a chat assistant."""

    name: str = Field(..., max_length=128)
    dataset_ids: list[str] = Field(..., min_length=1)
    llm_model: str | None = None
    prompt: str | None = None


class CreateSessionRequest(BaseModel):
    """Request to create a chat session."""

    name: str | None = None


class RAGFlowAPIResponse(BaseModel):
    """Unified API response wrapper."""

    success: bool
    code: int
    data: Any = None
    message: str | None = None

    @classmethod
    def from_ragflow(cls, response: RAGFlowResponse) -> "RAGFlowAPIResponse":
        return cls(
            success=response.success,
            code=response.code,
            data=response.data,
            message=response.message,
        )


# ==================== Helper Functions ====================


def handle_ragflow_error(e: Exception) -> HTTPException:
    """Convert RAGFlow exceptions to HTTP exceptions."""
    if isinstance(e, RAGFlowServiceUnavailable):
        return HTTPException(status_code=503, detail="知识库服务暂时不可用")
    if isinstance(e, RAGFlowAuthError):
        return HTTPException(status_code=401, detail="知识库认证失败，请检查 API Key")
    if isinstance(e, RAGFlowError):
        return HTTPException(status_code=e.code or 500, detail=str(e))
    logger.exception(f"Unexpected RAGFlow error: {e}")
    return HTTPException(status_code=500, detail="知识库服务内部错误")


# ==================== Health Check ====================


@router.get("/health", summary="RAGFlow 健康检查")
async def health_check():
    """Check RAGFlow service health and circuit breaker status."""
    service = get_ragflow_service()
    return await service.health_check()


# ==================== Dataset APIs ====================


@router.post("/datasets", response_model=RAGFlowAPIResponse, summary="创建知识库")
async def create_dataset(
    request: CreateDatasetRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Create a new knowledge base (dataset)."""
    try:
        service = get_ragflow_service()
        response = await service.create_dataset(
            name=request.name,
            description=request.description,
            embedding_model=request.embedding_model,
            chunk_method=request.chunk_method,
            parser_config=request.parser_config,
            permission=request.permission,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get("/datasets", response_model=RAGFlowAPIResponse, summary="列出知识库")
async def list_datasets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    name: str | None = Query(default=None, description="Filter by name"),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """List all knowledge bases with pagination."""
    try:
        service = get_ragflow_service()
        response = await service.list_datasets(page=page, page_size=page_size, name=name)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get("/datasets/{dataset_id}", response_model=RAGFlowAPIResponse, summary="获取知识库详情")
async def get_dataset(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Get a specific knowledge base by ID."""
    try:
        service = get_ragflow_service()
        response = await service.get_dataset(dataset_id)
        if not response.success:
            raise HTTPException(status_code=404, detail="知识库不存在")
        return RAGFlowAPIResponse.from_ragflow(response)
    except HTTPException:
        raise
    except Exception as e:
        raise handle_ragflow_error(e)


@router.put("/datasets/{dataset_id}", response_model=RAGFlowAPIResponse, summary="更新知识库")
async def update_dataset(
    dataset_id: str,
    request: UpdateDatasetRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Update knowledge base configuration."""
    try:
        service = get_ragflow_service()
        response = await service.update_dataset(
            dataset_id=dataset_id,
            name=request.name,
            description=request.description,
            parser_config=request.parser_config,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.delete("/datasets/{dataset_id}", response_model=RAGFlowAPIResponse, summary="删除知识库")
async def delete_dataset(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Delete a knowledge base and all its documents."""
    try:
        service = get_ragflow_service()
        response = await service.delete_dataset(dataset_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


# ==================== Document APIs ====================


@router.post(
    "/datasets/{dataset_id}/documents",
    response_model=RAGFlowAPIResponse,
    summary="上传文档",
)
async def upload_document(
    dataset_id: str,
    file: UploadFile = File(..., description="Document file to upload"),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Upload a document to a knowledge base."""
    try:
        service = get_ragflow_service()

        # Validate file extension
        if file.filename:
            ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in service.config.allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"不支持的文件类型。支持: {', '.join(service.config.allowed_extensions)}",
                )

        # Read file content
        content = await file.read()

        # Check file size
        max_size = service.config.max_file_size_mb * 1024 * 1024
        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制 ({service.config.max_file_size_mb}MB)",
            )

        response = await service.upload_document(
            dataset_id=dataset_id,
            file_content=content,
            filename=file.filename or "document",
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except HTTPException:
        raise
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get(
    "/datasets/{dataset_id}/documents",
    response_model=RAGFlowAPIResponse,
    summary="列出文档",
)
async def list_documents(
    dataset_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    keywords: str | None = Query(default=None),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """List documents in a knowledge base."""
    try:
        service = get_ragflow_service()
        response = await service.list_documents(
            dataset_id=dataset_id,
            page=page,
            page_size=page_size,
            keywords=keywords,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.delete(
    "/datasets/{dataset_id}/documents/{document_id}",
    response_model=RAGFlowAPIResponse,
    summary="删除文档",
)
async def delete_document(
    dataset_id: str,
    document_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Delete a document from knowledge base."""
    try:
        service = get_ragflow_service()
        response = await service.delete_document(dataset_id, document_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


# ==================== Chunk APIs ====================


@router.post(
    "/datasets/{dataset_id}/parse",
    response_model=RAGFlowAPIResponse,
    summary="触发文档解析",
)
async def parse_documents(
    dataset_id: str,
    document_ids: list[str] | None = None,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Trigger document parsing (chunking)."""
    try:
        service = get_ragflow_service()
        response = await service.parse_documents(dataset_id, document_ids)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.delete(
    "/datasets/{dataset_id}/parse",
    response_model=RAGFlowAPIResponse,
    summary="停止文档解析",
)
async def stop_parsing(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Stop document parsing."""
    try:
        service = get_ragflow_service()
        response = await service.stop_parsing(dataset_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get(
    "/datasets/{dataset_id}/documents/{document_id}/chunks",
    response_model=RAGFlowAPIResponse,
    summary="列出文档块",
)
async def list_chunks(
    dataset_id: str,
    document_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    keywords: str | None = Query(default=None),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """List chunks of a document."""
    try:
        service = get_ragflow_service()
        response = await service.list_chunks(
            dataset_id=dataset_id,
            document_id=document_id,
            page=page,
            page_size=page_size,
            keywords=keywords,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.put(
    "/datasets/{dataset_id}/documents/{document_id}/chunks/{chunk_id}",
    response_model=RAGFlowAPIResponse,
    summary="更新文档块",
)
async def update_chunk(
    dataset_id: str,
    document_id: str,
    chunk_id: str,
    request: UpdateChunkRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Update chunk content or availability."""
    try:
        service = get_ragflow_service()
        response = await service.update_chunk(
            dataset_id=dataset_id,
            document_id=document_id,
            chunk_id=chunk_id,
            content=request.content,
            available=request.available,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


# ==================== Retrieval APIs ====================


@router.post("/retrieval", response_model=RAGFlowAPIResponse, summary="语义检索")
async def retrieve(
    request: RetrievalRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Search for relevant chunks across knowledge bases.

    Supports:
    - Multiple datasets/documents
    - Similarity threshold and weights
    - Keyword matching
    - Metadata filtering
    - Reranking
    """
    if not request.dataset_ids and not request.document_ids:
        raise HTTPException(status_code=400, detail="必须指定 dataset_ids 或 document_ids")

    try:
        service = get_ragflow_service()
        response = await service.retrieve(
            question=request.question,
            dataset_ids=request.dataset_ids,
            document_ids=request.document_ids,
            page=request.page,
            page_size=request.page_size,
            similarity_threshold=request.similarity_threshold,
            vector_similarity_weight=request.vector_similarity_weight,
            top_k=request.top_k,
            keyword=request.keyword,
            highlight=request.highlight,
            rerank_id=request.rerank_id,
            metadata_condition=request.metadata_condition,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


# ==================== GraphRAG APIs ====================


@router.post(
    "/datasets/{dataset_id}/graphrag",
    response_model=RAGFlowAPIResponse,
    summary="构建知识图谱",
)
async def run_graphrag(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Trigger knowledge graph construction."""
    try:
        service = get_ragflow_service()
        response = await service.run_graphrag(dataset_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get(
    "/datasets/{dataset_id}/graphrag/status",
    response_model=RAGFlowAPIResponse,
    summary="知识图谱构建状态",
)
async def trace_graphrag(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Check knowledge graph construction status."""
    try:
        service = get_ragflow_service()
        response = await service.trace_graphrag(dataset_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get(
    "/datasets/{dataset_id}/knowledge-graph",
    response_model=RAGFlowAPIResponse,
    summary="获取知识图谱",
)
async def get_knowledge_graph(
    dataset_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Get knowledge graph data for visualization."""
    try:
        service = get_ragflow_service()
        response = await service.get_knowledge_graph(dataset_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


# ==================== Chat APIs ====================


@router.post("/chats", response_model=RAGFlowAPIResponse, summary="创建聊天助手")
async def create_chat(
    request: CreateChatRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Create a chat assistant linked to knowledge bases."""
    try:
        service = get_ragflow_service()
        response = await service.create_chat(
            name=request.name,
            dataset_ids=request.dataset_ids,
            llm_model=request.llm_model,
            prompt=request.prompt,
        )
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get("/chats", response_model=RAGFlowAPIResponse, summary="列出聊天助手")
async def list_chats(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """List all chat assistants."""
    try:
        service = get_ragflow_service()
        response = await service.list_chats(page=page, page_size=page_size)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.delete("/chats/{chat_id}", response_model=RAGFlowAPIResponse, summary="删除聊天助手")
async def delete_chat(
    chat_id: str,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Delete a chat assistant."""
    try:
        service = get_ragflow_service()
        response = await service.delete_chat(chat_id)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.post(
    "/chats/{chat_id}/sessions",
    response_model=RAGFlowAPIResponse,
    summary="创建聊天会话",
)
async def create_session(
    chat_id: str,
    request: CreateSessionRequest,
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """Create a chat session."""
    try:
        service = get_ragflow_service()
        response = await service.create_session(chat_id, request.name)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)


@router.get(
    "/chats/{chat_id}/sessions",
    response_model=RAGFlowAPIResponse,
    summary="列出聊天会话",
)
async def list_sessions(
    chat_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _current_user: TokenData = Depends(get_current_user_with_org),
):
    """List sessions for a chat assistant."""
    try:
        service = get_ragflow_service()
        response = await service.list_sessions(chat_id, page=page, page_size=page_size)
        return RAGFlowAPIResponse.from_ragflow(response)
    except Exception as e:
        raise handle_ragflow_error(e)
