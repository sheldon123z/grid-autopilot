"""
Agent Execution API Routes

Provides REST API endpoints for agent execution control:
- Execute agent with streaming response
- Query execution status
- Pause/Resume/Cancel execution
- Confirm pending operations
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from services.isdp.chat.agent import (
    ChatAgentOrchestrator,
    create_chat_agent_graph,
)
from services.isdp.chat.agent.state import ExecutionStatus


router = APIRouter(prefix="/executions", tags=["Agent Executions"])


# ========== Request/Response Models ==========

class ExecuteRequest(BaseModel):
    """Request to execute agent"""
    message: str = Field(..., description="User message to process")
    session_id: Optional[str] = Field(None, description="Session ID (auto-generated if not provided)")
    user_id: str = Field(default="anonymous", description="User ID")
    quick_action_id: Optional[str] = Field(None, description="Quick action ID if triggered by button")
    params: dict[str, Any] = Field(default_factory=dict, description="Additional parameters")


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


def get_orchestrator() -> ChatAgentOrchestrator:
    """Get or create orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = create_chat_agent_graph()
    return _orchestrator


# ========== Endpoints ==========

@router.post("/execute", response_class=StreamingResponse)
async def execute_agent(
    request: ExecuteRequest,
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Execute agent with SSE streaming response.

    Returns a stream of Server-Sent Events with execution progress.
    """
    session_id = request.session_id or str(uuid4())

    async def event_generator():
        """Generate SSE events"""
        try:
            async for event in orchestrator.run(
                session_id=session_id,
                user_message=request.message,
                user_id=request.user_id,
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
            yield f"event: error\n"
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"

        # End stream
        yield f"event: done\n"
        yield f"data: {{}}\n\n"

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
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Get current status of an execution.
    """
    execution = orchestrator.get_execution_state(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    state = execution.get("state", {})
    plan = state.get("plan")

    return ExecutionStatusResponse(
        execution_id=execution_id,
        session_id=state.get("session_id", ""),
        status=execution.get("status", "unknown"),
        current_step=state.get("current_step_index"),
        total_steps=len(plan.steps) if plan else None,
        created_at=state.get("created_at", ""),
        updated_at=state.get("updated_at", ""),
        final_response=state.get("final_response"),
        cards=[c.model_dump() for c in state.get("cards", [])],
        errors=state.get("errors", []),
    )


@router.post("/{execution_id}/pause", response_model=ActionResponse)
async def pause_execution(
    execution_id: str,
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Pause an ongoing execution.
    """
    success = await orchestrator.pause_execution(execution_id)
    if not success:
        raise HTTPException(status_code=404, detail="Execution not found or cannot be paused")

    return ActionResponse(
        success=True,
        message="Execution paused",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/resume", response_model=ActionResponse)
async def resume_execution(
    execution_id: str,
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Resume a paused execution.
    """
    success = await orchestrator.resume_execution(execution_id)
    if not success:
        raise HTTPException(status_code=404, detail="Execution not found or not paused")

    return ActionResponse(
        success=True,
        message="Execution resumed",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/cancel", response_model=ActionResponse)
async def cancel_execution(
    execution_id: str,
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Cancel an ongoing execution.
    """
    success = await orchestrator.cancel_execution(execution_id)
    if not success:
        raise HTTPException(status_code=404, detail="Execution not found")

    return ActionResponse(
        success=True,
        message="Execution cancelled",
        execution_id=execution_id,
    )


@router.post("/{execution_id}/confirm", response_model=ActionResponse)
async def confirm_execution(
    execution_id: str,
    request: ConfirmRequest,
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    Confirm or reject a pending confirmation.
    """
    success = await orchestrator.confirm_execution(execution_id, request.confirmed)
    if not success:
        raise HTTPException(status_code=404, detail="Execution not found")

    action = "confirmed" if request.confirmed else "rejected"
    return ActionResponse(
        success=True,
        message=f"Operation {action}",
        execution_id=execution_id,
    )


@router.get("/", response_model=list[ExecutionStatusResponse])
async def list_executions(
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    orchestrator: ChatAgentOrchestrator = Depends(get_orchestrator),
):
    """
    List executions with optional filters.
    """
    results = []

    for exec_id, execution in orchestrator._executions.items():
        state = execution.get("state", {})

        # Apply filters
        if session_id and state.get("session_id") != session_id:
            continue
        if status and execution.get("status") != status:
            continue

        plan = state.get("plan")
        results.append(ExecutionStatusResponse(
            execution_id=exec_id,
            session_id=state.get("session_id", ""),
            status=execution.get("status", "unknown"),
            current_step=state.get("current_step_index"),
            total_steps=len(plan.steps) if plan else None,
            created_at=state.get("created_at", ""),
            updated_at=state.get("updated_at", ""),
            final_response=state.get("final_response"),
            cards=[c.model_dump() for c in state.get("cards", [])],
            errors=state.get("errors", []),
        ))

        if len(results) >= limit:
            break

    return results
