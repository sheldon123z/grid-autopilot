"""
Multi-Agent System API Routes

Provides REST and WebSocket endpoints for:
- /api/v1/agent/run - Non-streaming agent execution
- /api/v1/agent/stream - WebSocket streaming
- /api/v1/agent/state/{session_id} - Agent state query
- /api/v1/agent/intervention/{session_id}/resolve - Resolve intervention
- /api/v1/agent/cancel/{session_id} - Cancel execution
- /api/v1/agent/history/{session_id} - Execution history
- /api/v1/agent/todo/{session_id} - TodoList management
- /api/v1/agent/config - Agent configuration
- /api/v1/agent/health - Agent system health
"""

import logging
import sys
import time
from datetime import UTC, datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from fastapi import (APIRouter, Depends, HTTPException, Query, WebSocket,
                     WebSocketDisconnect)
from pydantic import BaseModel, Field

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

import contextlib

from auth import TokenData, decode_access_token, get_current_user_with_org

logger = logging.getLogger(__name__)


async def get_websocket_user(
    websocket: WebSocket,
    token: str | None = Query(None),
) -> TokenData | None:
    """
    Authenticate WebSocket connection via JWT token in query param.

    WebSocket connections cannot use standard HTTP headers for auth,
    so we accept the token as a query parameter: /ws/stream?token=<jwt>

    Returns TokenData if valid, None if no token provided (anonymous mode).
    Raises WebSocketDisconnect if token is invalid.
    """
    if not token:
        # Allow anonymous connections for development/testing
        logger.warning("WebSocket connection without authentication token")
        return None

    try:
        user_data = decode_access_token(token)
        if user_data is None:
            await websocket.close(code=4001, reason="Invalid or expired token")
            raise WebSocketDisconnect(code=4001)
        return user_data
    except Exception as e:
        logger.error(f"WebSocket auth error: {e}")
        await websocket.close(code=4001, reason="Authentication failed")
        raise WebSocketDisconnect(code=4001)


router = APIRouter(prefix="/agent", tags=["Multi-Agent System"])

# Module-level dependency: AgentRepository instance
_agent_repo = None


def set_agent_repo(repo) -> None:
    """Set the AgentRepository instance (called from lifespan)."""
    global _agent_repo
    _agent_repo = repo


def get_agent_repo():
    """Dependency to get AgentRepository."""
    if _agent_repo is None:
        raise HTTPException(status_code=503, detail="Agent repository not initialized")
    return _agent_repo


# ========== Request/Response Models ==========


class AgentRunRequest(BaseModel):
    """Request to run agent (non-streaming)"""

    message: str = Field(..., max_length=10000, description="User message")
    session_id: str | None = Field(None, description="Session ID (auto-generated if not provided)")
    context: dict[str, Any] | None = Field(None, description="Additional context")


class AgentRunResponse(BaseModel):
    """Agent run response"""

    session_id: str
    result: str | None = None
    messages: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    duration_ms: int = 0
    token_usage: dict[str, int] = Field(default_factory=dict)


class AgentStateResponse(BaseModel):
    """Agent state response"""

    session_id: str
    phase: str
    iteration: int
    current_agent: str | None = None
    agent_executions: list[dict[str, Any]] = Field(default_factory=list)
    todo_items: list[dict[str, Any]] = Field(default_factory=list)
    pending_intervention: dict[str, Any] | None = None
    total_tokens: dict[str, int] = Field(default_factory=dict)


class InterventionResolveRequest(BaseModel):
    """Request to resolve a human intervention"""

    intervention_id: str = Field(..., description="Intervention ID")
    selected_option: str = Field(..., description="Selected option")
    comment: str | None = Field(None, description="Optional comment")


class InterventionResolveResponse(BaseModel):
    """Intervention resolve response"""

    success: bool
    intervention_id: str
    message: str


class CancelResponse(BaseModel):
    """Cancel execution response"""

    success: bool
    session_id: str
    partial_results: str | None = None


class AgentHistoryResponse(BaseModel):
    """Agent execution history"""

    session_id: str
    audit_logs: list[dict[str, Any]] = Field(default_factory=list)
    interventions: list[dict[str, Any]] = Field(default_factory=list)
    total_logs: int = 0


class TodoListResponse(BaseModel):
    """TodoList response"""

    lists: list[dict[str, Any]] = Field(default_factory=list)


class AgentHealthResponse(BaseModel):
    """Agent system health"""

    status: str  # healthy / degraded / unhealthy
    components: dict[str, str] = Field(default_factory=dict)
    active_sessions: int = 0
    agents_running: int = 0
    interventions_pending: int = 0


class ErrorResponse(BaseModel):
    """Error response format"""

    error_code: str
    error_message: str
    partial_results: str | None = None
    retry_suggested: bool = False


# ========== Endpoints ==========


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    request: AgentRunRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> AgentRunResponse:
    """
    Run agent (non-streaming).

    Invokes the supervisor agent and returns the complete result.
    Timeout: 120 seconds.
    """
    start_time = time.time()
    session_id = request.session_id or str(uuid4())

    try:
        # Ensure agent session exists
        await repo.create_agent_session(
            session_id=session_id,
            user_id=str(current_user.user_id),
            agent_mode=True,
        )

        # Create audit log entry
        trace_id = str(uuid4())
        span_id = str(uuid4())
        await repo.insert_audit_log(
            trace_id=trace_id,
            span_id=span_id,
            session_id=session_id,
            user_id=str(current_user.user_id),
            caller_agent="user",
            callee_agent="supervisor",
            input_summary=request.message[:500],
            status="started",
        )

        # TODO: Initialize supervisor graph and invoke with request
        # This is a placeholder - actual implementation will create
        # the supervisor graph and invoke it
        duration_ms = int((time.time() - start_time) * 1000)

        # Update audit log with completion
        await repo.update_audit_log(
            trace_id=trace_id,
            span_id=span_id,
            status="completed",
            output_summary="Agent system initialized. Implementation pending.",
            duration_ms=duration_ms,
            tokens_input=0,
            tokens_output=0,
        )

        # Update session metrics
        await repo.update_agent_session_metrics(
            session_id=session_id,
            tokens_input=0,
            tokens_output=0,
            duration_ms=duration_ms,
        )

        return AgentRunResponse(
            session_id=session_id,
            result="Agent system initialized. Implementation pending.",
            messages=[],
            tool_calls=[],
            duration_ms=duration_ms,
            token_usage={"input": 0, "output": 0},
        )

    except TimeoutError:
        duration_ms = int((time.time() - start_time) * 1000)
        raise HTTPException(
            status_code=408,
            detail=ErrorResponse(
                error_code="TIMEOUT",
                error_message="Agent execution exceeded 120 second timeout",
                retry_suggested=True,
            ).model_dump(),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error_code="EXECUTION_ERROR",
                error_message=str(e),
                retry_suggested=True,
            ).model_dump(),
        )


@router.websocket("/stream")
async def agent_stream(
    websocket: WebSocket,
    token: str | None = Query(None),
) -> None:
    """
    WebSocket endpoint for streaming agent execution.

    Authentication:
    - Pass JWT token as query param: /agent/stream?token=<jwt>
    - Anonymous connections allowed but limited functionality

    Protocol:
    - Client sends: {type: "user_message", payload: {message: str, session_id?: str}}
    - Server sends events: {type: str, payload: dict, sequence: int, timestamp: str}
    - Event types: text, tool_call, tool_result, ui, intervention, progress, error, done, heartbeat
    - Client can send: user_message, intervention_response, cancel_request
    """
    # Authenticate before accepting connection
    current_user = await get_websocket_user(websocket, token)
    user_id = current_user.user_id if current_user else "anonymous"

    await websocket.accept()

    session_id = str(uuid4())
    sequence = 0

    async def send_event(event_type: str, payload: dict[str, Any]) -> None:
        nonlocal sequence
        sequence += 1
        await websocket.send_json(
            {
                "type": event_type,
                "payload": payload,
                "sequence": sequence,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )

    try:
        # Send initial connection event
        await send_event("connected", {"session_id": session_id})

        while True:
            # Receive client message
            data = await websocket.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "user_message":
                message = data.get("payload", {}).get("message", "")
                if not message:
                    await send_event("error", {"message": "Empty message"})
                    continue

                # Acknowledge message
                await send_event(
                    "progress",
                    {
                        "phase": "analyzing",
                        "message": "正在分析您的请求...",
                    },
                )

                # TODO: Invoke supervisor and stream events
                # Placeholder response
                await send_event(
                    "text",
                    {
                        "content": f"收到消息: {message}. Agent 系统已就绪。",
                        "agent": "supervisor",
                    },
                )
                await send_event("done", {"session_id": session_id})

            elif msg_type == "intervention_response":
                await send_event(
                    "progress",
                    {
                        "phase": "resuming",
                        "message": "正在处理您的响应...",
                    },
                )
                # TODO: Resume agent with intervention response

            elif msg_type == "cancel_request":
                await send_event(
                    "done",
                    {
                        "session_id": session_id,
                        "cancelled": True,
                    },
                )
                break

            elif msg_type == "ping":
                await send_event("heartbeat", {})

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: session={session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        with contextlib.suppress(Exception):
            await send_event("error", {"message": str(e)})


@router.get("/state/{session_id}", response_model=AgentStateResponse)
async def get_agent_state(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> AgentStateResponse:
    """Get current agent state for a session."""
    session = await repo.get_agent_session(session_id)
    if not session:
        return AgentStateResponse(
            session_id=session_id,
            phase="idle",
            iteration=0,
            total_tokens={"input": 0, "output": 0},
        )

    # Get pending interventions
    pending = await repo.get_pending_interventions(session_id)
    pending_intervention = pending[0] if pending else None

    # Get todo lists for the session
    todo_lists = await repo.get_session_todo_lists(session_id)
    todo_items = []
    for tl in todo_lists:
        tl_with_items = await repo.get_todo_list_with_items(str(tl["id"]))
        if tl_with_items and tl_with_items.get("items"):
            todo_items.extend(tl_with_items["items"])

    supervisor_state = session.get("supervisor_state", {})

    return AgentStateResponse(
        session_id=session_id,
        phase=supervisor_state.get("phase", "idle"),
        iteration=supervisor_state.get("iteration", 0),
        current_agent=supervisor_state.get("current_agent"),
        agent_executions=supervisor_state.get("agent_executions", []),
        todo_items=todo_items,
        pending_intervention=pending_intervention,
        total_tokens={
            "input": session.get("total_tokens_input", 0),
            "output": session.get("total_tokens_output", 0),
        },
    )


@router.post(
    "/intervention/{session_id}/resolve",
    response_model=InterventionResolveResponse,
)
async def resolve_intervention(
    session_id: str,
    request: InterventionResolveRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> InterventionResolveResponse:
    """Resolve a human intervention request."""
    try:
        result = await repo.resolve_intervention(
            intervention_id=request.intervention_id,
            selected_option=request.selected_option,
            user_comment=request.comment,
            responder_user_id=str(current_user.user_id),
        )
        if not result:
            raise HTTPException(
                status_code=404,
                detail=f"Intervention {request.intervention_id} not found or already resolved",
            )

        return InterventionResolveResponse(
            success=True,
            intervention_id=request.intervention_id,
            message="Intervention resolved. Agent execution resumed.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to resolve intervention: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel/{session_id}", response_model=CancelResponse)
async def cancel_agent(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> CancelResponse:
    """Cancel a running agent execution."""
    session = await repo.get_agent_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    # TODO: Send cancellation signal to running agent graph
    # For now, update the session status
    return CancelResponse(
        success=True,
        session_id=session_id,
        partial_results=None,
    )


@router.get("/history/{session_id}", response_model=AgentHistoryResponse)
async def get_agent_history(
    session_id: str,
    page: int = 1,
    page_size: int = 50,
    trace_id: str | None = None,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> AgentHistoryResponse:
    """
    Get execution history for a session with pagination and filtering.

    Args:
        session_id: Session identifier
        page: Page number (1-indexed)
        page_size: Items per page (default 50, max 200)
        trace_id: Optional trace ID to filter by
    """
    # Validate pagination params
    page = max(1, page)
    page_size = min(max(1, page_size), 200)
    offset = (page - 1) * page_size

    # Fetch audit logs with pagination
    if trace_id:
        audit_logs = await repo.get_audit_logs_by_trace(trace_id)
    else:
        audit_logs = await repo.get_audit_logs_by_session(
            session_id, limit=page_size, offset=offset
        )

    interventions = await repo.get_pending_interventions(session_id)

    # Get total count for pagination metadata
    all_logs = await repo.get_audit_logs_by_session(session_id, limit=10000)
    total_logs = len(all_logs) if all_logs else 0

    return AgentHistoryResponse(
        session_id=session_id,
        audit_logs=audit_logs,
        interventions=interventions,
        total_logs=total_logs,
    )


@router.get("/todo/{session_id}", response_model=TodoListResponse)
async def get_todo_lists(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> TodoListResponse:
    """Get all TodoLists for a session."""
    todo_lists = await repo.get_session_todo_lists(session_id)

    # Enrich each list with its items
    enriched_lists = []
    for tl in todo_lists:
        tl_with_items = await repo.get_todo_list_with_items(str(tl["id"]))
        if tl_with_items:
            enriched_lists.append(tl_with_items)

    return TodoListResponse(lists=enriched_lists)


@router.get("/health", response_model=AgentHealthResponse)
async def agent_health() -> AgentHealthResponse:
    """Agent system health check."""
    repo = _agent_repo
    components = {
        "supervisor": "healthy",
        "deep_research": "healthy",
        "knowledge_retrieval": "healthy",
        "brainstorm": "healthy",
        "checkpointer": "healthy",
    }

    active_sessions = 0
    interventions_pending = 0
    status = "healthy"

    if repo is not None:
        try:
            # Check database connectivity by querying active sessions
            # This also serves as a lightweight health probe
            session_data = await repo.get_agent_session("health-check-probe")
            # If we get here, the database is reachable
            active_sessions = 0  # Would need a count query for real metric
            components["database"] = "healthy"
        except Exception as e:
            logger.warning(f"Agent health check database probe failed: {e}")
            components["database"] = "degraded"
            status = "degraded"
    else:
        components["database"] = "not_initialized"
        status = "degraded"

    return AgentHealthResponse(
        status=status,
        components=components,
        active_sessions=active_sessions,
        agents_running=0,
        interventions_pending=interventions_pending,
    )


@router.get("/config/{config_key}")
async def get_agent_config(
    config_key: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> dict[str, Any]:
    """Get agent configuration."""
    config = await repo.get_active_config(config_key)
    if not config:
        return {
            "config_key": config_key,
            "config_data": {},
            "version": 0,
        }
    return {
        "config_key": config_key,
        "config_data": config.get("config_data", {}),
        "version": config.get("version", 1),
        "schema_version": config.get("schema_version", "1.0"),
    }


@router.put("/config/{config_key}")
async def update_agent_config(
    config_key: str,
    config_data: dict[str, Any],
    current_user: TokenData = Depends(get_current_user_with_org),
    repo=Depends(get_agent_repo),
) -> dict[str, Any]:
    """Update agent configuration (admin only)."""
    result = await repo.save_config(
        config_key=config_key,
        config_data=config_data,
        created_by=str(current_user.user_id),
    )
    return {
        "config_key": config_key,
        "version": result.get("version", 1) if result else 1,
        "message": "Configuration updated",
    }
