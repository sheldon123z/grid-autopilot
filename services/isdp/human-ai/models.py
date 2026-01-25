"""Human-AI 数据模型"""
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class FeedbackType(str, Enum):
    """反馈类型"""
    APPROVAL = "approval"           # 批准
    REJECTION = "rejection"         # 拒绝
    CORRECTION = "correction"       # 修正
    SUGGESTION = "suggestion"       # 建议
    RATING = "rating"               # 评分


class ApprovalStatus(str, Enum):
    """审批状态"""
    PENDING = "pending"             # 待审批
    APPROVED = "approved"           # 已批准
    REJECTED = "rejected"           # 已拒绝
    TIMEOUT = "timeout"             # 超时
    ESCALATED = "escalated"         # 已升级


class EscalationReason(str, Enum):
    """升级原因"""
    LOW_CONFIDENCE = "low_confidence"
    HIGH_RISK = "high_risk"
    POLICY_REQUIRED = "policy_required"
    USER_REQUESTED = "user_requested"
    SYSTEM_ERROR = "system_error"


# === 反馈相关模型 ===

class FeedbackSubmission(BaseModel):
    """反馈提交请求"""
    decision_id: str = Field(..., description="决策ID")
    feedback_type: FeedbackType = Field(..., description="反馈类型")
    score: int = Field(ge=1, le=5, description="评分(1-5)")
    comments: str | None = Field(None, description="评论")
    correction_data: dict[str, Any] | None = Field(None, description="修正数据")
    user_id: str | None = Field(None, description="用户ID")


class FeedbackResult(BaseModel):
    """反馈结果"""
    success: bool
    feedback_id: UUID = Field(default_factory=uuid4)
    correction_applied: bool = False
    message: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now())


class FeedbackRecord(BaseModel):
    """反馈记录"""
    id: UUID = Field(default_factory=uuid4)
    decision_id: str
    feedback_type: FeedbackType
    score: int
    comments: str | None = None
    correction_data: dict[str, Any] | None = None
    user_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now())
    processed: bool = False
    applied_to_model: bool = False


# === 协同相关模型 ===

class ApprovalRequest(BaseModel):
    """审批请求"""
    task_id: str = Field(..., description="任务ID")
    task_type: str = Field(..., description="任务类型")
    details: dict[str, Any] = Field(default_factory=dict, description="任务详情")
    priority: str = Field(default="normal", description="优先级")
    requester_id: str | None = None


class ApprovalResponse(BaseModel):
    """审批响应"""
    approval_id: UUID = Field(default_factory=uuid4)
    task_id: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now())
    expires_at: datetime | None = None
    assigned_to: str | None = None


class EscalationRequest(BaseModel):
    """升级请求"""
    agent_id: str = Field(..., description="智能体ID")
    reason: EscalationReason = Field(..., description="升级原因")
    context: dict[str, Any] = Field(default_factory=dict, description="上下文")
    original_task_id: str | None = None


class EscalationResult(BaseModel):
    """升级结果"""
    escalated: bool
    escalation_id: UUID = Field(default_factory=uuid4)
    assigned_to: str | None = None
    priority: str = "high"
    timestamp: datetime = Field(default_factory=lambda: datetime.now())


# === API 模型 ===

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    service: str
    version: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now())


class FeedbackStats(BaseModel):
    """反馈统计"""
    total_count: int = 0
    approval_rate: float = 0.0
    average_score: float = 0.0
    correction_count: int = 0
    period_start: datetime | None = None
    period_end: datetime | None = None


class CollaborationStats(BaseModel):
    """协同统计"""
    pending_approvals: int = 0
    approved_today: int = 0
    rejected_today: int = 0
    escalated_today: int = 0
    average_response_time_seconds: float = 0.0
