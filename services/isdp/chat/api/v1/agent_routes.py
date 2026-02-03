"""
Agent Execution API Routes

Provides REST API endpoints for agent execution control:
- Execute agent with streaming response
- Query execution status
- Pause/Resume/Cancel execution
- Confirm pending operations
- Paginated list with time range filters
- Estimated execution duration
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional, Union
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import TokenData, get_current_user_with_org
from telemetry import add_span_attribute

from ...agent import (
    ChatAgentOrchestrator,
    create_chat_agent_graph,
)
from ...executions import (
    ExecutionLimitError,
    InMemoryExecutionStore,
    PostgresExecutionStore,
    get_execution_config,
)
from ...services.duration_estimator import get_duration_estimator

router = APIRouter(prefix="/executions", tags=["Agent Executions"])


# ========== Request/Response Models ==========


class ExecuteRequest(BaseModel):
    """Request to execute agent"""

    message: str = Field(..., description="User message to process")
    session_id: Optional[str] = Field(
        None, description="Session ID (auto-generated if not provided)"
    )
    user_id: str = Field(default="anonymous", description="User ID")
    quick_action_id: Optional[str] = Field(
        None, description="Quick action ID if triggered by button"
    )
    params: dict[str, Any] = Field(default_factory=dict, description="Additional parameters")
    file_ids: Optional[list[str]] = Field(
        None, description="List of uploaded file IDs for multimodal messages"
    )


class ExecutionStatusResponse(BaseModel):
    """Execution status response"""

    execution_id: str
    session_id: str
    status: str
    current_step: Optional[int] = None
    total_steps: Optional[int] = None
    created_at: str
    updated_at: str
    final_response: Optional[str] = None
    cards: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    source: Optional[str] = None
    progress: Optional[dict] = None


class ExecutionSummaryResponse(BaseModel):
    """Execution summary response."""

    execution_id: str
    session_id: str
    user_id: str
    source: str
    source_ref: Optional[str] = None
    title: Optional[str] = None
    status: str
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    progress: Optional[dict] = None
    estimated_duration_seconds: Optional[int] = None
    actual_duration_seconds: Optional[int] = None
    estimated_remaining_seconds: Optional[int] = None


class PaginatedExecutionListResponse(BaseModel):
    """Paginated list of executions."""

    items: list[ExecutionSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExecutionDetailResponse(BaseModel):
    """Execution detail response."""

    summary: ExecutionSummaryResponse
    cards: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    final_response: Optional[str] = None


class ExecutionEventBatchResponse(BaseModel):
    """Execution event batch response."""

    events: list[dict] = Field(default_factory=list)
    next_cursor: int = 0


class ConfirmRequest(BaseModel):
    """Request to confirm pending operation"""

    confirmed: bool = Field(default=True, description="Whether to confirm the operation")
    note: Optional[str] = Field(None, description="Optional note from user")


class ActionResponse(BaseModel):
    """Generic action response"""

    success: bool
    message: str
    execution_id: str


# ========== Dependency ==========

_orchestrator: Optional[ChatAgentOrchestrator] = None
_execution_store: Optional[Union[InMemoryExecutionStore, PostgresExecutionStore]] = None


def get_orchestrator() -> ChatAgentOrchestrator:
    """Get or create orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = create_chat_agent_graph(execution_store=get_execution_store())
    return _orchestrator


def set_orchestrator(orchestrator: ChatAgentOrchestrator) -> None:
    """
    Set the orchestrator instance (called from main.py during startup).

    FIX (P0-4): Allows proper lifecycle management with cleanup task.
    """
    global _orchestrator
    _orchestrator = orchestrator


async def stop_orchestrator() -> None:
    """
    Stop the orchestrator (called from main.py during shutdown).

    FIX (P0-4): Ensures cleanup task is properly stopped.
    """
    global _orchestrator
    if _orchestrator is not None:
        await _orchestrator.stop()


def get_execution_store() -> Union[InMemoryExecutionStore, PostgresExecutionStore]:
    """Get or create execution store instance."""
    global _execution_store
    if _execution_store is None:
        config = get_execution_config()
        _execution_store = InMemoryExecutionStore(config)
    return _execution_store


def set_execution_store(store: Union[InMemoryExecutionStore, PostgresExecutionStore]) -> None:
    """Set the execution store instance (called from main.py during startup)."""
    global _execution_store
    _execution_store = store


# ========== Security Helpers ==========


async def verify_execution_ownership(
    execution_id: str,
    current_user: TokenData,
    execution_store: Union[InMemoryExecutionStore, PostgresExecutionStore],
) -> Any:
    """
    Verify that the current user owns the execution.

    SECURITY FIX (P1-2): Prevent IDOR by checking ownership before any operation.
    OWASP Reference: A01:2021 - Broken Access Control

    Args:
        execution_id: The execution ID to verify
        current_user: The authenticated user from JWT
        execution_store: The execution store instance

    Returns:
        The execution summary if ownership verified

    Raises:
        HTTPException: 404 if not found, 403 if not authorized
    """
    # Use async method for PostgresExecutionStore to avoid deadlock
    if isinstance(execution_store, PostgresExecutionStore):
        summary = await execution_store.get_async(execution_id)
    else:
        summary = execution_store.get(execution_id)

    if not summary:
        raise HTTPException(status_code=404, detail="Execution not found")

    if summary.user_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to access this execution"
        )

    return summary


# ========== Endpoints ==========


@router.post("/execute", response_class=StreamingResponse)
async def execute_agent(
    request: ExecuteRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Execute agent with SSE streaming response.

    Returns a stream of Server-Sent Events with execution progress.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    session_id = request.session_id or str(uuid4())
    execution_store = get_execution_store()

    # SECURITY FIX (P0-2): Use current_user.user_id instead of request.user_id
    # OWASP Reference: A01:2021 - Broken Access Control (IDOR prevention)
    user_id = current_user.user_id

    # FIX (P0-3): Use async method to avoid sync/async deadlock
    try:
        if isinstance(execution_store, PostgresExecutionStore):
            await execution_store.ensure_can_start_async(user_id, session_id)
        else:
            execution_store.ensure_can_start(user_id, session_id)
    except ExecutionLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc

    async def event_generator():
        """Generate SSE events"""
        try:
            async for event in orchestrator.run(
                session_id=session_id,
                user_message=request.message,
                user_id=user_id,  # SECURITY FIX: Use JWT user_id, not request body
                file_ids=request.file_ids,
            ):
                # Format as SSE
                event_data = event.model_dump()
                yield f"event: {event.event_type}\n"
                yield f"data: {json.dumps(event_data, ensure_ascii=False)}\n\n"

        except Exception as e:
            error_event = {
                "event_type": "error",
                "data": {"error": str(e)},
                "timestamp": datetime.now().isoformat(),
            }
            yield "event: error\n"
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

        # End stream
        yield "event: done\n"
        yield "data: {}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{execution_id}", response_model=ExecutionStatusResponse)
async def get_execution_status(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Get current status of an execution.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # FIX (P0-3): Use async method for PostgresExecutionStore
    if isinstance(execution_store, PostgresExecutionStore):
        summary = await execution_store.get_async(execution_id)
    else:
        summary = execution_store.get(execution_id)

    if not summary:
        raise HTTPException(status_code=404, detail="Execution not found")

    # SECURITY FIX (P1-2): Verify ownership before returning data
    # OWASP Reference: A01:2021 - Broken Access Control
    if summary.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this execution")

    state = orchestrator.get_execution_state(execution_id) or {}
    state_values = state.get("state", {})
    plan = state_values.get("plan")
    progress = summary.progress.model_dump() if summary.progress else None

    return ExecutionStatusResponse(
        execution_id=summary.execution_id,
        session_id=summary.session_id,
        status=summary.status,
        current_step=state_values.get("current_step_index"),
        total_steps=len(plan.steps) if plan else None,
        created_at=summary.created_at,
        updated_at=summary.updated_at,
        final_response=state_values.get("final_response"),
        cards=[c.model_dump() for c in state_values.get("cards", [])],
        errors=state_values.get("errors", []),
        source=summary.source.value,
        progress=progress,
    )


@router.post("/async", response_model=ExecutionSummaryResponse)
async def start_background_execution(
    request: ExecuteRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Start execution in background without streaming.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    session_id = request.session_id or str(uuid4())
    execution_store = get_execution_store()

    # SECURITY FIX (P0-2): Use current_user.user_id instead of request.user_id
    user_id = current_user.user_id

    # FIX (P0-3): Use async method to avoid sync/async deadlock
    try:
        if isinstance(execution_store, PostgresExecutionStore):
            await execution_store.ensure_can_start_async(user_id, session_id)
        else:
            execution_store.ensure_can_start(user_id, session_id)
    except ExecutionLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc

    execution_id = await orchestrator.start_background_execution(
        session_id=session_id,
        user_message=request.message,
        user_id=user_id,  # SECURITY FIX: Use JWT user_id
        file_ids=request.file_ids,
    )

    # Use async method for PostgresExecutionStore to avoid deadlock
    if isinstance(execution_store, PostgresExecutionStore):
        summary = await execution_store.get_async(execution_id)
    else:
        summary = execution_store.get(execution_id)
    if not summary:
        raise HTTPException(status_code=500, detail="Failed to create execution")

    return ExecutionSummaryResponse(
        execution_id=summary.execution_id,
        session_id=summary.session_id,
        user_id=summary.user_id,
        source=summary.source.value,
        source_ref=summary.source_ref,
        title=summary.title,
        status=summary.status,
        created_at=summary.created_at,
        updated_at=summary.updated_at,
        completed_at=summary.completed_at,
        progress=summary.progress.model_dump() if summary.progress else None,
    )


@router.post("/{execution_id}/pause", response_model=ActionResponse)
async def pause_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Pause an ongoing execution.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # SECURITY FIX (P1-2): Verify ownership before pause operation
    execution_store = get_execution_store()
    await verify_execution_ownership(execution_id, current_user, execution_store)

    success = await orchestrator.pause_execution(execution_id)
    if not success:
        raise HTTPException(status_code=400, detail="Execution cannot be paused")

    return ActionResponse(
        success=True,
        message="Execution paused",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/resume", response_model=ActionResponse)
async def resume_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Resume a paused execution.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # SECURITY FIX (P1-2): Verify ownership before resume operation
    execution_store = get_execution_store()
    await verify_execution_ownership(execution_id, current_user, execution_store)

    success = await orchestrator.resume_execution(execution_id)
    if not success:
        raise HTTPException(status_code=400, detail="Execution not paused or cannot be resumed")

    return ActionResponse(
        success=True,
        message="Execution resumed",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/cancel", response_model=ActionResponse)
async def cancel_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Cancel an ongoing execution.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # SECURITY FIX (P1-2): Verify ownership before cancel operation
    execution_store = get_execution_store()
    await verify_execution_ownership(execution_id, current_user, execution_store)

    success = await orchestrator.cancel_execution(execution_id)
    if not success:
        raise HTTPException(status_code=400, detail="Execution cannot be cancelled")

    return ActionResponse(
        success=True,
        message="Execution cancelled",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/confirm", response_model=ActionResponse)
async def confirm_execution(
    execution_id: str,
    request: ConfirmRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Confirm or reject a pending confirmation.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # SECURITY FIX (P1-2): Verify ownership before confirm operation
    execution_store = get_execution_store()
    await verify_execution_ownership(execution_id, current_user, execution_store)

    success = await orchestrator.confirm_execution(execution_id, request.confirmed)
    if not success:
        raise HTTPException(status_code=400, detail="No pending confirmation")

    action = "confirmed" if request.confirmed else "rejected"
    return ActionResponse(
        success=True,
        message=f"Operation {action}",
        execution_id=execution_id,
    )


@router.get("/", response_model=list[ExecutionStatusResponse])
async def list_executions(
    current_user: TokenData = Depends(get_current_user_with_org),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
):
    """
    List executions with optional filters.

    SECURITY NOTE: Only returns executions owned by the current user.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # SECURITY FIX (P1-2): Filter by current user to prevent IDOR
    # Use async method for PostgresExecutionStore
    if isinstance(execution_store, PostgresExecutionStore):
        # Use paginated method with user filter
        summaries, _ = await execution_store.list_by_user_async(
            user_id=current_user.user_id,
            page=1,
            page_size=limit,
            status=status,
        )
    else:
        # Fallback: filter in memory (less efficient but secure)
        all_summaries = execution_store.list(session_id=session_id, status=status, limit=limit * 10)
        summaries = [s for s in all_summaries if s.user_id == current_user.user_id][:limit]

    results: list[ExecutionStatusResponse] = []

    for summary in summaries:
        progress = summary.progress.model_dump() if summary.progress else None
        results.append(
            ExecutionStatusResponse(
                execution_id=summary.execution_id,
                session_id=summary.session_id,
                status=summary.status,
                current_step=summary.progress.current_step if summary.progress else None,
                total_steps=summary.progress.total_steps if summary.progress else None,
                created_at=summary.created_at,
                updated_at=summary.updated_at,
                final_response=None,
                cards=[],
                errors=[],
                source=summary.source.value,
                progress=progress,
            )
        )

    return results


@router.get("/{execution_id}/detail", response_model=ExecutionDetailResponse)
async def get_execution_detail(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Get detailed execution info including cards and errors.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # SECURITY FIX (P1-2): Verify ownership before returning detail
    await verify_execution_ownership(execution_id, current_user, execution_store)

    # Use async method for PostgresExecutionStore
    if isinstance(execution_store, PostgresExecutionStore):
        detail = await execution_store.get_detail_async(execution_id)
    else:
        detail = execution_store.get_detail(execution_id)

    if not detail:
        raise HTTPException(status_code=404, detail="Execution not found")

    summary = detail.summary
    summary_response = ExecutionSummaryResponse(
        execution_id=summary.execution_id,
        session_id=summary.session_id,
        user_id=summary.user_id,
        source=summary.source.value,
        source_ref=summary.source_ref,
        title=summary.title,
        status=summary.status,
        created_at=summary.created_at,
        updated_at=summary.updated_at,
        completed_at=summary.completed_at,
        progress=summary.progress.model_dump() if summary.progress else None,
    )

    return ExecutionDetailResponse(
        summary=summary_response,
        cards=detail.cards,
        errors=detail.errors,
        final_response=detail.final_response,
    )


@router.get("/{execution_id}/events", response_model=ExecutionEventBatchResponse)
async def get_execution_events(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    after_cursor: int = Query(0, ge=0, description="Return events after this cursor"),
    limit: int = Query(200, ge=1, le=500, description="Max events to return"),
):
    """
    Get execution events for replay.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # SECURITY FIX (P1-2): Verify ownership before returning events
    await verify_execution_ownership(execution_id, current_user, execution_store)

    # Use async method for PostgresExecutionStore
    if isinstance(execution_store, PostgresExecutionStore):
        events, next_cursor = await execution_store.get_events_async(
            execution_id=execution_id,
            after_cursor=after_cursor,
            limit=limit,
        )
    else:
        events, next_cursor = execution_store.get_events(
            execution_id=execution_id,
            after_cursor=after_cursor,
            limit=limit,
        )

    return ExecutionEventBatchResponse(
        events=[event.model_dump() for event in events],
        next_cursor=next_cursor,
    )


@router.get("/user/list", response_model=PaginatedExecutionListResponse)
async def list_user_executions_paginated(
    current_user: TokenData = Depends(get_current_user_with_org),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, description="Filter by single status"),
    statuses: Optional[str] = Query(
        None, description="Filter by multiple statuses (comma-separated)"
    ),
    start_time: Optional[datetime] = Query(
        None, description="Filter by created_at >= start_time"
    ),
    end_time: Optional[datetime] = Query(
        None, description="Filter by created_at <= end_time"
    ),
    days: Optional[int] = Query(
        None, ge=1, le=365, description="Shortcut: last N days"
    ),
):
    """
    List executions for the current user with pagination and filters.

    This endpoint provides:
    - Pagination with page/page_size
    - Status filtering (single or multiple)
    - Time range filtering
    - Estimated and actual duration in response
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # Handle days shortcut
    if days is not None and start_time is None:
        start_time = datetime.now(timezone.utc) - timedelta(days=days)

    # Parse comma-separated statuses
    status_list = None
    if statuses:
        status_list = [s.strip() for s in statuses.split(",") if s.strip()]

    # Check if store supports async pagination
    if isinstance(execution_store, PostgresExecutionStore):
        items, total = await execution_store.list_by_user_async(
            user_id=current_user.user_id,
            page=page,
            page_size=page_size,
            status=status,
            statuses=status_list,
            start_time=start_time,
            end_time=end_time,
        )
    else:
        # Fallback for InMemoryExecutionStore (no pagination support)
        all_summaries = execution_store.list(status=status, limit=page_size * page * 5)
        # Filter by user (InMemoryExecutionStore doesn't support user filtering)
        summaries = [s for s in all_summaries if s.user_id == current_user.user_id]
        # Manual pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        items = summaries[start_idx:end_idx]
        total = len(summaries)

    # Build response with duration info
    result_items = []
    for summary in items:
        # Calculate estimated remaining time
        estimated_remaining = None
        if hasattr(summary, "estimated_duration_seconds") and summary.estimated_duration_seconds:
            if summary.progress and summary.progress.percentage < 100:
                elapsed = (
                    datetime.now(timezone.utc)
                    - datetime.fromisoformat(summary.created_at.replace("Z", "+00:00"))
                ).total_seconds()
                estimated_remaining = max(
                    0, int(summary.estimated_duration_seconds - elapsed)
                )

        progress = summary.progress.model_dump() if summary.progress else None

        result_items.append(
            ExecutionSummaryResponse(
                execution_id=summary.execution_id,
                session_id=summary.session_id,
                user_id=summary.user_id,
                source=summary.source.value if hasattr(summary.source, "value") else summary.source,
                source_ref=summary.source_ref,
                title=summary.title,
                status=summary.status,
                created_at=summary.created_at,
                updated_at=summary.updated_at,
                completed_at=summary.completed_at,
                progress=progress,
                estimated_duration_seconds=getattr(summary, "estimated_duration_seconds", None),
                actual_duration_seconds=getattr(summary, "actual_duration_seconds", None),
                estimated_remaining_seconds=estimated_remaining,
            )
        )

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return PaginatedExecutionListResponse(
        items=result_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.delete("/{execution_id}", response_model=ActionResponse)
async def delete_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Soft delete an execution (mark for cleanup).

    The execution record will be retained for audit but excluded from
    normal queries. It will be permanently deleted during the next
    cleanup cycle.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    execution_store = get_execution_store()

    # Check if store supports soft delete
    if isinstance(execution_store, PostgresExecutionStore):
        # Verify execution belongs to user
        summary = await execution_store.get_async(execution_id)
        if not summary:
            raise HTTPException(status_code=404, detail="Execution not found")
        if summary.user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this execution")

        # Soft delete
        deleted = await execution_store._repo.delete_execution(
            execution_id=execution_id
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Execution not found")
    else:
        # InMemoryExecutionStore doesn't have delete, return error
        raise HTTPException(
            status_code=501,
            detail="Delete not supported with in-memory store"
        )

    return ActionResponse(
        success=True,
        message="Execution marked for deletion",
        execution_id=execution_id,
    )


@router.get("/estimate", response_model=dict)
async def estimate_duration(
    message: str = Query(..., description="User message to analyze"),
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Estimate execution duration for a message before starting.

    Returns estimated duration based on task type detection from the message.
    """
    add_span_attribute("user_id", current_user.user_id)

    estimator = get_duration_estimator()
    task_type = estimator.detect_task_type(message)
    estimated_seconds = estimator.estimate_from_message(message)
    display_text = estimator.get_display_text(estimated_seconds)

    return {
        "task_type": task_type.value if task_type else None,
        "estimated_duration_seconds": estimated_seconds,
        "display_text": display_text,
    }
