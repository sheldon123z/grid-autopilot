"""Human-AI 人机协同服务

提供人类反馈收集和人机协作功能的REST API。

Security Notes:
- CORS is configured via environment variables for production safety
- JWT secret validation occurs at startup
- See OWASP A05:2021 for security misconfiguration guidance
"""
import logging
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from config import settings, check_security_config
from models import (
    ApprovalRequest,
    ApprovalResponse,
    ApprovalStatus,
    CollaborationStats,
    EscalationRequest,
    EscalationResult,
    FeedbackRecord,
    FeedbackResult,
    FeedbackStats,
    FeedbackSubmission,
    HealthResponse,
)
from feedback_collector import FeedbackCollector
from collaboration_manager import CollaborationManager

# 配置日志
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# 全局实例
feedback_collector: FeedbackCollector | None = None
collaboration_manager: CollaborationManager | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global feedback_collector, collaboration_manager

    logger.info(f"Starting {settings.service_name} v{settings.service_version}")

    # Security: Validate configuration at startup
    # OWASP A05:2021 - Security Misconfiguration
    if not check_security_config():
        logger.warning(
            "Security configuration issues detected. "
            "Review warnings above before deploying to production."
        )

    # 初始化组件
    feedback_collector = FeedbackCollector()
    collaboration_manager = CollaborationManager()

    logger.info("Human-AI service initialized successfully")

    yield

    # 清理
    logger.info("Shutting down Human-AI service")


app = FastAPI(
    title="Human-AI Service",
    description="人机协同服务 - 提供反馈收集和协作管理功能",
    version=settings.service_version,
    lifespan=lifespan,
)

# CORS配置 - 安全性修复
# OWASP A05:2021 - Security Misconfiguration
# Note: allow_origins=["*"] with allow_credentials=True is insecure and
# rejected by browsers. Use explicit origins in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


# === 健康检查 ===

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    return HealthResponse(
        status="healthy",
        service=settings.service_name,
        version=settings.service_version,
    )


@app.get("/health/live")
async def liveness():
    """存活探针"""
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness():
    """就绪探针"""
    if feedback_collector is None or collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not ready"
        )
    return {"status": "ready"}


# === 反馈 API ===

@app.post("/v1/feedback", response_model=FeedbackResult)
async def submit_feedback(submission: FeedbackSubmission):
    """提交反馈

    收集用户对AI决策的反馈，包括批准、拒绝、修正建议等。
    """
    if feedback_collector is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback collector not initialized"
        )

    return feedback_collector.submit_feedback(
        decision_id=submission.decision_id,
        feedback_type=submission.feedback_type,
        score=submission.score,
        comments=submission.comments,
        correction_data=submission.correction_data,
        user_id=submission.user_id,
    )


@app.get("/v1/feedback/stats", response_model=FeedbackStats)
async def get_feedback_stats(
    period_days: int = Query(default=7, ge=1, le=365)
):
    """获取反馈统计"""
    if feedback_collector is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback collector not initialized"
        )

    return feedback_collector.get_stats(period_days)


@app.get("/v1/feedback/decision/{decision_id}", response_model=list[FeedbackRecord])
async def get_decision_feedback(decision_id: str):
    """获取决策的所有反馈"""
    if feedback_collector is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback collector not initialized"
        )

    return feedback_collector.get_decision_feedback(decision_id)


@app.get("/v1/feedback/{feedback_id}", response_model=FeedbackRecord)
async def get_feedback(feedback_id: UUID):
    """获取反馈详情"""
    if feedback_collector is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback collector not initialized"
        )

    record = feedback_collector.get_feedback(feedback_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Feedback {feedback_id} not found"
        )
    return record


# === 协同 API ===

@app.post("/v1/approval/request", response_model=ApprovalResponse)
async def request_approval(request: ApprovalRequest):
    """请求人工审批

    当AI系统需要人工确认时，创建审批请求。
    """
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    return collaboration_manager.request_approval(
        task_id=request.task_id,
        task_type=request.task_type,
        details=request.details,
        priority=request.priority,
        requester_id=request.requester_id,
    )


@app.post("/v1/approval/{approval_id}/approve")
async def approve_task(
    approval_id: UUID,
    approver_id: str = Query(...),
    comments: str | None = Query(None)
):
    """批准任务"""
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    success = collaboration_manager.approve(approval_id, approver_id, comments)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval {approval_id} not found"
        )
    return {"status": "approved", "approval_id": str(approval_id)}


@app.post("/v1/approval/{approval_id}/reject")
async def reject_task(
    approval_id: UUID,
    rejector_id: str = Query(...),
    reason: str | None = Query(None)
):
    """拒绝任务"""
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    success = collaboration_manager.reject(approval_id, rejector_id, reason)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval {approval_id} not found"
        )
    return {"status": "rejected", "approval_id": str(approval_id)}


@app.get("/v1/approval/task/{task_id}/status")
async def get_task_approval_status(task_id: str):
    """获取任务审批状态"""
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    status_value = collaboration_manager.get_approval_status(task_id)
    if status_value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No approval found for task {task_id}"
        )
    return {"task_id": task_id, "status": status_value}


@app.post("/v1/escalate", response_model=EscalationResult)
async def escalate_to_human(request: EscalationRequest):
    """升级到人工处理

    当AI系统无法处理或需要人工介入时，升级任务。
    """
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    return collaboration_manager.escalate(
        agent_id=request.agent_id,
        reason=request.reason,
        context=request.context,
        original_task_id=request.original_task_id,
    )


@app.get("/v1/collaboration/stats", response_model=CollaborationStats)
async def get_collaboration_stats():
    """获取协同统计"""
    if collaboration_manager is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Collaboration manager not initialized"
        )

    return collaboration_manager.get_stats()


# === 主入口 ===

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
