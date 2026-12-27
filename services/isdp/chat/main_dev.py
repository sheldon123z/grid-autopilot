"""ISDP Chat Service - Development Mode (In-Memory Storage)."""

import json

# DeepSeek API Integration
import os
import signal
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

# ============================================

# ============================================
# DeepSeek LLM Client
# ============================================

# 从环境变量读取配置
DEEPSEEK_API_KEY = os.getenv("CHAT_LLM__COMPATIBLE_API_KEY", "sk-b4d7860003834112a44f842536b490da")
DEEPSEEK_BASE_URL = os.getenv("CHAT_LLM__COMPATIBLE_BASE_URL", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.getenv("CHAT_LLM__COMPATIBLE_MODEL", "deepseek-chat")
USE_DEEPSEEK = os.getenv("CHAT_USE_UNIFIED_LLM", "true").lower() == "true"

# 初始化 DeepSeek 客户端
if USE_DEEPSEEK:
    try:
        deepseek_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
        print(f"✅ DeepSeek API 已配置: {DEEPSEEK_MODEL}")
    except Exception as e:
        print(f"⚠️  DeepSeek API 初始化失败: {e}")
        USE_DEEPSEEK = False
else:
    deepseek_client = None
    print("ℹ️  使用 Mock 响应模式")


# In-Memory Storage
# ============================================

_sessions: dict[str, dict] = {}
_messages: dict[str, list[dict]] = {}


# ============================================
# Request/Response Models
# ============================================


class CreateSessionRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    title: str | None = Field(default="新对话", max_length=500)
    context: dict[str, Any] | None = Field(default_factory=dict)


class UpdateSessionRequest(BaseModel):
    title: str | None = Field(default=None, max_length=500)
    context: dict[str, Any] | None = Field(default=None)


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=32000)
    stream: bool = Field(default=True)
    context: dict[str, Any] | None = Field(default=None)


class SessionResponse(BaseModel):
    id: str
    user_id: str
    title: str
    context_data: dict[str, Any]
    message_count: int
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    tokens_used: int | None = None
    latency_ms: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


# ============================================
# Mock LLM Response
# ============================================

MOCK_RESPONSES = [
    "您好！我是Grid AutoPilot调度助手，很高兴为您服务。",
    "根据您的描述，我建议进行以下检查：\n1. 首先确认设备状态\n2. 检查相关告警信息\n3. 分析历史数据趋势",
    "这是一个很好的问题。让我为您分析一下相关情况...",
    "根据电网拓扑分析，该区域的负载情况如下：\n- 主变容量利用率: 78%\n- 线路负载: 正常范围\n- 无功功率: 需要适当补偿",
    "已收到您的请求，正在处理中。请稍候...",
]


def get_mock_response(content: str) -> str:
    """Generate response using DeepSeek or fallback to mock."""
    if USE_DEEPSEEK and deepseek_client:
        try:
            response = deepseek_client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "你是Grid AutoPilot电网调度助手，基于DeepSeek大模型，帮助调度员分析和处理电网相关问题。",
                    },
                    {"role": "user", "content": content},
                ],
                temperature=0.7,
                max_tokens=4096,
                stream=False,
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"⚠️  DeepSeek API 调用失败: {e}")
            return f"抱歉，当前服务繁忙，请稍后再试。(错误: {str(e)})"

    # Fallback to mock response
    import random

    if "你好" in content or "您好" in content:
        return MOCK_RESPONSES[0]
    elif "检查" in content or "故障" in content:
        return MOCK_RESPONSES[1]
    elif "分析" in content or "负载" in content:
        return MOCK_RESPONSES[3]
    else:
        return random.choice(MOCK_RESPONSES[2:])


async def stream_mock_response(content: str) -> AsyncGenerator[str, None]:
    """Stream response using DeepSeek or fallback to mock."""
    import asyncio

    if USE_DEEPSEEK and deepseek_client:
        try:
            response = deepseek_client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "你是Grid AutoPilot电网调度助手，基于DeepSeek大模型，帮助调度员分析和处理电网相关问题。",
                    },
                    {"role": "user", "content": content},
                ],
                temperature=0.7,
                max_tokens=4096,
                stream=True,
            )
            for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    await asyncio.sleep(0.01)
            return
        except Exception as e:
            print(f"⚠️  DeepSeek API 流式调用失败: {e}")
            yield f"抱歉，当前服务繁忙，请稍后再试。"
            return

    # Fallback to mock streaming
    response = get_mock_response(content)
    for char in response:
        yield char
        await asyncio.sleep(0.02)  # Simulate typing delay


# ============================================
# API Routes
# ============================================

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post("/sessions", response_model=SessionResponse)
async def create_session(request: CreateSessionRequest) -> SessionResponse:
    session_id = str(uuid.uuid4())
    now = datetime.now()

    session = {
        "id": session_id,
        "user_id": request.user_id,
        "title": request.title or "新对话",
        "context_data": request.context or {},
        "created_at": now,
        "updated_at": now,
    }

    _sessions[session_id] = session
    _messages[session_id] = []

    return SessionResponse(**session, message_count=0)


@router.get("/sessions")
async def list_sessions(
    user_id: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    user_sessions = [s for s in _sessions.values() if s["user_id"] == user_id]
    user_sessions.sort(key=lambda x: x["updated_at"], reverse=True)

    total = len(user_sessions)
    start = (page - 1) * page_size
    end = start + page_size

    sessions = []
    for s in user_sessions[start:end]:
        sessions.append(
            {
                **s,
                "message_count": len(_messages.get(s["id"], [])),
            }
        )

    return {
        "sessions": sessions,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str) -> SessionResponse:
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionResponse(**session, message_count=len(_messages.get(session_id, [])))


@router.patch("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(session_id: str, request: UpdateSessionRequest) -> SessionResponse:
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if request.title is not None:
        session["title"] = request.title
    if request.context is not None:
        session["context_data"] = request.context
    session["updated_at"] = datetime.now()

    return SessionResponse(**session, message_count=len(_messages.get(session_id, [])))


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    if session_id in _sessions:
        del _sessions[session_id]
    if session_id in _messages:
        del _messages[session_id]
    return {"success": True}


@router.get("/sessions/{session_id}/messages")
async def get_messages(
    session_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    messages = _messages.get(session_id, [])
    total = len(messages)

    return {
        "messages": messages[offset : offset + limit],
        "total": total,
        "has_more": total > offset + limit,
    }


@router.get("/llm/providers")
async def list_llm_providers():
    """列出可用的LLM提供商 (前端兼容性端点)"""
    providers = []

    if USE_DEEPSEEK:
        providers.append(
            {
                "id": "openai_compatible",
                "name": "DeepSeek",
                "description": "DeepSeek AI - OpenAI Compatible API",
                "models": [{"id": DEEPSEEK_MODEL, "name": "DeepSeek Chat", "contextLength": 64000}],
                "isConfigured": True,
            }
        )
    else:
        providers.append(
            {
                "id": "legacy",
                "name": "Mock Provider",
                "description": "Mock responses for development",
                "models": [{"id": "mock-model", "name": "Mock Model", "contextLength": 4096}],
                "isConfigured": True,
            }
        )

    return {"providers": providers}


@router.get("/llm/ollama/status")
async def get_ollama_status():
    """Ollama状态检查 (前端兼容性端点)"""
    return {"available": False, "message": "Ollama not configured in development mode"}


@router.post("/sessions/{session_id}/messages")
async def send_message(session_id: str, request: SendMessageRequest):
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    now = datetime.now()

    # Create user message
    user_msg = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "role": "user",
        "content": request.content,
        "created_at": now.isoformat(),
    }
    _messages[session_id].append(user_msg)
    _sessions[session_id]["updated_at"] = now

    if request.stream:

        async def event_generator():
            try:
                full_content = []
                async for token in stream_mock_response(request.content):
                    full_content.append(token)
                    payload = json.dumps({"content": token}, ensure_ascii=False)
                    yield {"data": payload}

                # Save assistant message
                assistant_msg = {
                    "id": str(uuid.uuid4()),
                    "session_id": session_id,
                    "role": "assistant",
                    "content": "".join(full_content),
                    "created_at": datetime.now().isoformat(),
                }
                _messages[session_id].append(assistant_msg)

            except Exception as e:
                payload = json.dumps({"error": str(e)}, ensure_ascii=False)
                yield {"data": payload}

            yield {"data": "[DONE]"}

        return EventSourceResponse(event_generator())

    # Non-streaming response
    response_content = get_mock_response(request.content)
    assistant_msg = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "role": "assistant",
        "content": response_content,
        "created_at": datetime.now().isoformat(),
    }
    _messages[session_id].append(assistant_msg)

    return assistant_msg


# ============================================
# LLM Multi-Provider API Routes (OpenAI-compatible)
# ============================================
# Frontend calls /api/isdp/llm/v1/... which Vite proxies to /api/v1/llm/...
# These routes provide the OpenAI-compatible interface for the LLM Assistant page.

llm_router = APIRouter(prefix="/api/v1/llm", tags=["llm"])


class ChatMessage(BaseModel):
    role: str = Field(..., description="Message role (system, user, assistant)")
    content: str = Field(..., description="Message content")


class ChatCompletionRequest(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1)
    model: str | None = Field(default=None)
    provider: str | None = Field(default=None)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)
    stream: bool = Field(default=False)


@llm_router.get("/providers")
async def llm_list_providers():
    """List available LLM providers (OpenAI-compatible endpoint)."""
    providers = []

    if USE_DEEPSEEK:
        providers.append(
            {
                "id": "openai_compatible",
                "name": "DeepSeek",
                "description": "DeepSeek AI - OpenAI Compatible API",
                "models": [
                    {
                        "id": DEEPSEEK_MODEL,
                        "name": "DeepSeek Chat",
                        "contextLength": 64000,
                        "context_length": 64000,
                    }
                ],
                "isConfigured": True,
            }
        )
        providers.append(
            {
                "id": "deepseek",
                "name": "DeepSeek",
                "description": "DeepSeek官方API (深度求索)",
                "models": [
                    {"id": "deepseek-chat", "name": "DeepSeek Chat", "context_length": 128000},
                    {"id": "deepseek-coder", "name": "DeepSeek Coder", "context_length": 128000},
                    {"id": "deepseek-reasoner", "name": "DeepSeek R1", "context_length": 64000},
                ],
                "isConfigured": True,
            }
        )
    else:
        providers.append(
            {
                "id": "legacy",
                "name": "Mock Provider",
                "description": "Mock responses for development",
                "models": [{"id": "mock-model", "name": "Mock Model", "context_length": 4096}],
                "isConfigured": True,
            }
        )

    # Add unconfigured providers for UI display
    for pid, info in {
        "ollama": {"name": "Ollama", "desc": "Local Ollama server"},
        "openai": {"name": "OpenAI", "desc": "OpenAI API (GPT-4)"},
        "anthropic": {"name": "Anthropic", "desc": "Anthropic Claude API"},
    }.items():
        providers.append(
            {
                "id": pid,
                "name": info["name"],
                "description": info["desc"],
                "models": [],
                "isConfigured": False,
            }
        )

    return {"providers": providers}


@llm_router.get("/models")
async def llm_list_models(provider: str | None = None):
    """List available models."""
    models = [
        {"id": DEEPSEEK_MODEL, "name": "DeepSeek Chat", "context_length": 64000},
    ]
    return {"models": models}


@llm_router.get("/ollama/status")
async def llm_ollama_status():
    """Ollama status check."""
    return {
        "available": False,
        "status": "offline",
        "message": "Ollama not configured in development mode",
    }


@llm_router.get("/config")
async def llm_get_config():
    """Get current LLM configuration."""
    return {
        "provider": "openai_compatible" if USE_DEEPSEEK else "legacy",
        "model": DEEPSEEK_MODEL if USE_DEEPSEEK else "mock-model",
        "temperature": 0.7,
        "max_tokens": 4096,
    }


@llm_router.get("/capabilities")
async def llm_get_capabilities():
    """Get model capabilities."""
    return {
        "provider": "openai_compatible",
        "model": DEEPSEEK_MODEL,
        "capabilities": {
            "vision": False,
            "streaming": True,
            "function_calling": False,
            "json_mode": False,
            "max_context_length": 64000,
        },
    }


@llm_router.post("/chat/completions")
async def llm_chat_completions(request: ChatCompletionRequest):
    """OpenAI-compatible chat completions endpoint with streaming support."""
    import asyncio

    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    # Ensure system prompt is present
    if not any(m["role"] == "system" for m in messages):
        messages.insert(
            0,
            {
                "role": "system",
                "content": "你是Grid AutoPilot电网调度助手，基于大模型，帮助调度员分析和处理电网相关问题。",
            },
        )

    if request.stream:

        async def stream_generator():
            if USE_DEEPSEEK and deepseek_client:
                try:
                    # Dev mode: always use DEEPSEEK_MODEL, ignore frontend model name
                    response = deepseek_client.chat.completions.create(
                        model=DEEPSEEK_MODEL,
                        messages=messages,
                        temperature=request.temperature or 0.7,
                        max_tokens=request.max_tokens or 4096,
                        stream=True,
                    )
                    for chunk in response:
                        if chunk.choices and chunk.choices[0].delta.content:
                            data = {
                                "choices": [
                                    {
                                        "delta": {"content": chunk.choices[0].delta.content},
                                        "index": 0,
                                    }
                                ]
                            }
                            yield {"data": json.dumps(data, ensure_ascii=False)}
                            await asyncio.sleep(0.01)
                except Exception as e:
                    error_msg = f"LLM 调用失败: {e}"
                    yield {"data": json.dumps({"error": error_msg}, ensure_ascii=False)}
            else:
                # Mock streaming
                mock_text = get_mock_response(messages[-1]["content"])
                for char in mock_text:
                    data = {
                        "choices": [
                            {
                                "delta": {"content": char},
                                "index": 0,
                            }
                        ]
                    }
                    yield {"data": json.dumps(data, ensure_ascii=False)}
                    await asyncio.sleep(0.02)

            yield {"data": "[DONE]"}

        return EventSourceResponse(stream_generator())

    # Non-streaming
    if USE_DEEPSEEK and deepseek_client:
        try:
            # Dev mode: always use DEEPSEEK_MODEL, ignore frontend model name
            response = deepseek_client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=messages,
                temperature=request.temperature or 0.7,
                max_tokens=request.max_tokens or 4096,
                stream=False,
            )
            content = response.choices[0].message.content
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"LLM 调用失败: {e}")
    else:
        content = get_mock_response(messages[-1]["content"])

    return {
        "choices": [
            {
                "message": {"role": "assistant", "content": content},
                "index": 0,
                "finish_reason": "stop",
            }
        ],
        "model": DEEPSEEK_MODEL,
    }


# ============================================
# RAGFlow Mock API Routes (Dev Mode)
# ============================================
# In production, ragflow_routes.py proxies to a real RAGFlow server.
# In dev mode, we provide stub endpoints so the knowledge base panel loads without errors.

ragflow_router = APIRouter(prefix="/api/v1/ragflow", tags=["RAGFlow Knowledge Base (Dev)"])


@ragflow_router.get("/health", summary="RAGFlow 健康检查 (Mock)")
async def ragflow_health():
    """Mock health check - returns degraded status indicating no RAGFlow server."""
    return {
        "status": "degraded",
        "latency_ms": 0,
        "circuit_state": "closed",
        "configured": False,
        "message": "RAGFlow 服务未配置 (开发模式)",
    }


@ragflow_router.get("/datasets", summary="列出知识库 (Mock)")
async def ragflow_list_datasets(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    name: str | None = Query(default=None),
):
    """Mock dataset listing - returns empty list."""
    return {
        "success": True,
        "code": 0,
        "data": [],
        "message": "开发模式：无可用知识库。请启动 RAGFlow 服务。",
    }


@ragflow_router.post("/retrieval", summary="语义检索 (Mock)")
async def ragflow_retrieval():
    """Mock retrieval - returns empty results."""
    return {
        "success": True,
        "code": 0,
        "data": {"chunks": [], "total": 0},
        "message": "开发模式：RAGFlow 检索服务未可用",
    }


# ============================================
# Application
# ============================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    print("🚀 Chat Service (Dev Mode) starting...")
    print("📝 Using in-memory storage (data will be lost on restart)")
    yield
    print("👋 Chat Service shutting down...")


app = FastAPI(
    title="ISDP Chat Service (Dev Mode)",
    description="LLM chat service with in-memory storage for development",
    version="1.0.0-dev",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(llm_router)
app.include_router(ragflow_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "mode": "development", "storage": "in-memory"}


@app.get("/ready")
async def readiness_check():
    return {"ready": True}


def main():
    signal.signal(signal.SIGTERM, lambda *_: print("Received SIGTERM"))
    signal.signal(signal.SIGINT, lambda *_: print("Received SIGINT"))

    print("\n" + "=" * 50)
    print("  ISDP Chat Service - Development Mode")
    print("=" * 50)
    print("  🔗 API: http://localhost:8110/api/v1/chat")
    print("  📚 Docs: http://localhost:8110/docs")
    print("  ⚠️  In-memory storage (no database required)")
    print("=" * 50 + "\n")

    uvicorn.run(
        "main_dev:app",
        host="0.0.0.0",
        port=8110,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
