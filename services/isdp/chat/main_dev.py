"""ISDP Chat Service - Development Mode (In-Memory Storage)."""

import json
import signal
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

# ============================================
# In-Memory Storage
# ============================================

_sessions: dict[str, dict] = {}
_messages: dict[str, list[dict]] = {}


# ============================================
# Request/Response Models
# ============================================


class CreateSessionRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    title: Optional[str] = Field(default="新对话", max_length=500)
    context: Optional[dict[str, Any]] = Field(default_factory=dict)


class UpdateSessionRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=500)
    context: Optional[dict[str, Any]] = Field(default=None)


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=32000)
    stream: bool = Field(default=True)
    context: Optional[dict[str, Any]] = Field(default=None)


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
    tokens_used: Optional[int] = None
    latency_ms: Optional[float] = None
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
    """Generate a mock LLM response based on input."""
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
    """Stream mock response character by character."""
    import asyncio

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
                    yield f"data: {payload}\n\n"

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
                yield f"data: {payload}\n\n"

            yield "data: [DONE]\n\n"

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
    print("  🔗 API: http://localhost:8102/api/v1/chat")
    print("  📚 Docs: http://localhost:8102/docs")
    print("  ⚠️  In-memory storage (no database required)")
    print("=" * 50 + "\n")

    uvicorn.run(
        "main_dev:app",
        host="0.0.0.0",
        port=8102,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
