"""API routes for feedback collection."""

import sys
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import TokenData, get_current_user_with_org
from telemetry import add_span_attribute

from ...services.dependencies import get_feedback_service
from ...services.feedback_service import FeedbackService

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])


class RatingRequest(BaseModel):
    session_id: str
    task_id: str
    agent_id: str
    stars: int = Field(..., ge=1, le=5)
    tags: list[str] = Field(default_factory=list)
    comment: Optional[str] = None
    prompt_template_id: Optional[str] = None
    user_id: Optional[str] = None
    context: dict[str, Any] = Field(default_factory=dict)


class CorrectionRequest(BaseModel):
    session_id: str
    task_id: str
    agent_id: str
    original_suggestion: str
    user_correction: str
    field_path: Optional[str] = None
    prompt_template_id: Optional[str] = None
    user_id: Optional[str] = None
    context: dict[str, Any] = Field(default_factory=dict)


class RejectionRequest(BaseModel):
    session_id: str
    task_id: str
    agent_id: str
    reason: Optional[str] = None
    alternative_action: Optional[str] = None
    prompt_template_id: Optional[str] = None
    user_id: Optional[str] = None
    context: dict[str, Any] = Field(default_factory=dict)


class FeedbackSummaryResponse(BaseModel):
    total: int
    ratings_avg: float
    correction_rate: float
    rejection_rate: float


@router.post("/rating")
async def submit_rating(
    request: RatingRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: FeedbackService = Depends(get_feedback_service),
) -> dict[str, Any]:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not service.enabled:
        raise HTTPException(status_code=503, detail="Feedback collection disabled")
    feedback = service.collect_rating(
        session_id=request.session_id,
        task_id=request.task_id,
        agent_id=request.agent_id,
        stars=request.stars,
        tags=request.tags,
        comment=request.comment,
        prompt_template_id=request.prompt_template_id,
        user_id=request.user_id,
        context=request.context,
    )
    return feedback.model_dump()


@router.post("/correction")
async def submit_correction(
    request: CorrectionRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: FeedbackService = Depends(get_feedback_service),
) -> dict[str, Any]:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not service.enabled:
        raise HTTPException(status_code=503, detail="Feedback collection disabled")
    feedback = service.collect_correction(
        session_id=request.session_id,
        task_id=request.task_id,
        agent_id=request.agent_id,
        original_suggestion=request.original_suggestion,
        user_correction=request.user_correction,
        field_path=request.field_path,
        prompt_template_id=request.prompt_template_id,
        user_id=request.user_id,
        context=request.context,
    )
    return feedback.model_dump()


@router.post("/rejection")
async def submit_rejection(
    request: RejectionRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: FeedbackService = Depends(get_feedback_service),
) -> dict[str, Any]:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not service.enabled:
        raise HTTPException(status_code=503, detail="Feedback collection disabled")
    feedback = service.collect_rejection(
        session_id=request.session_id,
        task_id=request.task_id,
        agent_id=request.agent_id,
        reason=request.reason,
        alternative_action=request.alternative_action,
        prompt_template_id=request.prompt_template_id,
        user_id=request.user_id,
        context=request.context,
    )
    return feedback.model_dump()


@router.get("/summary", response_model=FeedbackSummaryResponse)
async def get_summary(
    current_user: TokenData = Depends(get_current_user_with_org),
    service: FeedbackService = Depends(get_feedback_service),
) -> FeedbackSummaryResponse:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not service.enabled:
        raise HTTPException(status_code=503, detail="Feedback collection disabled")
    return FeedbackSummaryResponse(**service.get_summary())


@router.get("/recent")
async def get_recent_feedback(
    current_user: TokenData = Depends(get_current_user_with_org),
    limit: int = Query(20, ge=1, le=200),
    service: FeedbackService = Depends(get_feedback_service),
) -> dict[str, Any]:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not service.enabled:
        raise HTTPException(status_code=503, detail="Feedback collection disabled")
    items = service.store.list_feedback()
    items = sorted(items, key=lambda fb: fb.timestamp, reverse=True)[:limit]
    return {
        "items": [fb.model_dump() for fb in items],
        "total": len(items),
    }
