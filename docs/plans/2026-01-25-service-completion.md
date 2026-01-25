# Grid AutoPilot 服务完善实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 补全项目缺失服务、完善现有服务的测试和依赖配置，使整个系统达到生产就绪状态。

**Architecture:** 采用分阶段实施策略，首先完成缺失的核心服务（human-ai, explanation, execution），然后为现有服务补充测试和依赖配置。每个服务遵循统一的目录结构和代码风格。

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, pytest, Kafka, PostgreSQL

---

## Phase 1: 缺失服务创建 (P0 - 严重缺失)

### Task 1: 创建 human-ai 服务骨架

**Files:**
- Create: `services/isdp/human-ai/main.py`
- Create: `services/isdp/human-ai/config.py`
- Create: `services/isdp/human-ai/models.py`
- Create: `services/isdp/human-ai/feedback_collector.py`
- Create: `services/isdp/human-ai/collaboration_manager.py`
- Create: `services/isdp/human-ai/requirements.txt`
- Create: `services/isdp/human-ai/README.md`
- Test: `tests/unit/isdp/test_human_ai.py`

**Step 1: Write the failing test**

```python
# tests/unit/isdp/test_human_ai.py
import pytest
from unittest.mock import AsyncMock, MagicMock


class TestFeedbackCollector:
    """测试人类反馈收集器"""

    def test_submit_feedback_success(self):
        """测试提交反馈成功"""
        from services.isdp.human_ai.feedback_collector import FeedbackCollector

        collector = FeedbackCollector()
        result = collector.submit_feedback(
            decision_id="dec-001",
            feedback_type="approval",
            score=5,
            comments="决策合理"
        )
        assert result.success is True
        assert result.feedback_id is not None

    def test_submit_feedback_with_correction(self):
        """测试提交带修正的反馈"""
        from services.isdp.human_ai.feedback_collector import FeedbackCollector

        collector = FeedbackCollector()
        result = collector.submit_feedback(
            decision_id="dec-001",
            feedback_type="correction",
            score=2,
            comments="需要调整参数",
            correction_data={"load_limit": 0.8}
        )
        assert result.success is True
        assert result.correction_applied is True


class TestCollaborationManager:
    """测试人机协同管理器"""

    def test_request_human_approval(self):
        """测试请求人工审批"""
        from services.isdp.human_ai.collaboration_manager import CollaborationManager

        manager = CollaborationManager()
        request = manager.request_approval(
            task_id="task-001",
            task_type="high_risk_operation",
            details={"operation": "断路器合闸"}
        )
        assert request.status == "pending"
        assert request.approval_id is not None

    def test_escalate_to_human(self):
        """测试升级到人工处理"""
        from services.isdp.human_ai.collaboration_manager import CollaborationManager

        manager = CollaborationManager()
        escalation = manager.escalate(
            agent_id="autopilot-001",
            reason="confidence_below_threshold",
            context={"confidence": 0.3}
        )
        assert escalation.escalated is True
        assert escalation.assigned_to is not None
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/xiaodongzheng/exps/grid-autopilot && python -m pytest tests/unit/isdp/test_human_ai.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'services.isdp.human_ai'"

**Step 3: Create config.py**

```python
# services/isdp/human-ai/config.py
"""Human-AI 服务配置"""
from pydantic import Field
from pydantic_settings import BaseSettings


class HumanAISettings(BaseSettings):
    """人机协同服务配置"""

    # 服务配置
    service_name: str = "human-ai"
    service_version: str = "0.1.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8112

    # 数据库配置
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/human_ai",
        description="PostgreSQL连接URL"
    )

    # Redis配置
    redis_url: str = Field(
        default="redis://localhost:6379/4",
        description="Redis连接URL"
    )

    # 反馈配置
    feedback_retention_days: int = Field(
        default=90,
        description="反馈数据保留天数"
    )

    # 协同配置
    approval_timeout_seconds: int = Field(
        default=300,
        description="审批超时时间(秒)"
    )
    auto_escalate_after_seconds: int = Field(
        default=60,
        description="自动升级等待时间(秒)"
    )
    confidence_threshold: float = Field(
        default=0.7,
        description="自动执行置信度阈值"
    )

    # 通知配置
    notification_webhook_url: str | None = None
    enable_email_notifications: bool = False

    # 遥测配置
    jaeger_endpoint: str | None = None
    enable_tracing: bool = True

    model_config = {
        "env_prefix": "HUMAN_AI_",
        "env_file": ".env",
        "extra": "ignore"
    }


settings = HumanAISettings()
```

**Step 4: Create models.py**

```python
# services/isdp/human-ai/models.py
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
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FeedbackRecord(BaseModel):
    """反馈记录"""
    id: UUID = Field(default_factory=uuid4)
    decision_id: str
    feedback_type: FeedbackType
    score: int
    comments: str | None = None
    correction_data: dict[str, Any] | None = None
    user_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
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
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# === API 模型 ===

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    service: str
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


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
```

**Step 5: Create feedback_collector.py**

```python
# services/isdp/human-ai/feedback_collector.py
"""人类反馈收集器"""
import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from .models import (
    FeedbackRecord,
    FeedbackResult,
    FeedbackStats,
    FeedbackSubmission,
    FeedbackType,
)

logger = logging.getLogger(__name__)


class FeedbackCollector:
    """人类反馈收集器

    负责收集和管理用户对AI决策的反馈,包括:
    - 批准/拒绝反馈
    - 修正建议
    - 评分和评论
    """

    def __init__(self):
        self._feedback_store: dict[UUID, FeedbackRecord] = {}
        self._decision_feedback: dict[str, list[UUID]] = {}

    def submit_feedback(
        self,
        decision_id: str,
        feedback_type: str | FeedbackType,
        score: int,
        comments: str | None = None,
        correction_data: dict[str, Any] | None = None,
        user_id: str | None = None,
    ) -> FeedbackResult:
        """提交反馈

        Args:
            decision_id: 决策ID
            feedback_type: 反馈类型
            score: 评分(1-5)
            comments: 评论
            correction_data: 修正数据
            user_id: 用户ID

        Returns:
            FeedbackResult: 反馈结果
        """
        if isinstance(feedback_type, str):
            feedback_type = FeedbackType(feedback_type)

        record = FeedbackRecord(
            decision_id=decision_id,
            feedback_type=feedback_type,
            score=score,
            comments=comments,
            correction_data=correction_data,
            user_id=user_id,
        )

        self._feedback_store[record.id] = record

        if decision_id not in self._decision_feedback:
            self._decision_feedback[decision_id] = []
        self._decision_feedback[decision_id].append(record.id)

        correction_applied = False
        if correction_data and feedback_type == FeedbackType.CORRECTION:
            correction_applied = self._apply_correction(decision_id, correction_data)
            record.processed = True

        logger.info(
            f"Feedback submitted: decision={decision_id}, type={feedback_type}, "
            f"score={score}, correction_applied={correction_applied}"
        )

        return FeedbackResult(
            success=True,
            feedback_id=record.id,
            correction_applied=correction_applied,
            message="Feedback recorded successfully"
        )

    def _apply_correction(
        self,
        decision_id: str,
        correction_data: dict[str, Any]
    ) -> bool:
        """应用修正数据

        TODO: 实际实现应该将修正发送到相关服务
        """
        logger.info(f"Applying correction to decision {decision_id}: {correction_data}")
        return True

    def get_feedback(self, feedback_id: UUID) -> FeedbackRecord | None:
        """获取单个反馈记录"""
        return self._feedback_store.get(feedback_id)

    def get_decision_feedback(self, decision_id: str) -> list[FeedbackRecord]:
        """获取决策的所有反馈"""
        feedback_ids = self._decision_feedback.get(decision_id, [])
        return [
            self._feedback_store[fid]
            for fid in feedback_ids
            if fid in self._feedback_store
        ]

    def get_stats(
        self,
        period_days: int = 7
    ) -> FeedbackStats:
        """获取反馈统计

        Args:
            period_days: 统计周期(天)

        Returns:
            FeedbackStats: 反馈统计
        """
        now = datetime.utcnow()
        period_start = now - timedelta(days=period_days)

        records = [
            r for r in self._feedback_store.values()
            if r.created_at >= period_start
        ]

        if not records:
            return FeedbackStats(
                period_start=period_start,
                period_end=now
            )

        total = len(records)
        approvals = sum(1 for r in records if r.feedback_type == FeedbackType.APPROVAL)
        corrections = sum(1 for r in records if r.feedback_type == FeedbackType.CORRECTION)
        avg_score = sum(r.score for r in records) / total

        return FeedbackStats(
            total_count=total,
            approval_rate=approvals / total if total > 0 else 0.0,
            average_score=avg_score,
            correction_count=corrections,
            period_start=period_start,
            period_end=now
        )

    def mark_as_applied_to_model(self, feedback_id: UUID) -> bool:
        """标记反馈已应用到模型训练"""
        if feedback_id in self._feedback_store:
            self._feedback_store[feedback_id].applied_to_model = True
            return True
        return False
```

**Step 6: Create collaboration_manager.py**

```python
# services/isdp/human-ai/collaboration_manager.py
"""人机协同管理器"""
import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from .config import settings
from .models import (
    ApprovalRequest,
    ApprovalResponse,
    ApprovalStatus,
    CollaborationStats,
    EscalationReason,
    EscalationRequest,
    EscalationResult,
)

logger = logging.getLogger(__name__)


class CollaborationManager:
    """人机协同管理器

    负责管理人类与AI系统之间的协作流程:
    - 审批请求管理
    - 任务升级处理
    - 协同状态跟踪
    """

    def __init__(self):
        self._approval_requests: dict[UUID, ApprovalResponse] = {}
        self._task_approvals: dict[str, UUID] = {}
        self._escalations: dict[UUID, EscalationResult] = {}
        self._operator_assignments: dict[str, list[UUID]] = {}

    def request_approval(
        self,
        task_id: str,
        task_type: str,
        details: dict[str, Any] | None = None,
        priority: str = "normal",
        requester_id: str | None = None,
    ) -> ApprovalResponse:
        """请求人工审批

        Args:
            task_id: 任务ID
            task_type: 任务类型
            details: 任务详情
            priority: 优先级
            requester_id: 请求者ID

        Returns:
            ApprovalResponse: 审批响应
        """
        expires_at = datetime.utcnow() + timedelta(
            seconds=settings.approval_timeout_seconds
        )

        assigned_operator = self._get_available_operator(task_type, priority)

        response = ApprovalResponse(
            task_id=task_id,
            status=ApprovalStatus.PENDING,
            expires_at=expires_at,
            assigned_to=assigned_operator,
        )

        self._approval_requests[response.approval_id] = response
        self._task_approvals[task_id] = response.approval_id

        if assigned_operator:
            if assigned_operator not in self._operator_assignments:
                self._operator_assignments[assigned_operator] = []
            self._operator_assignments[assigned_operator].append(response.approval_id)

        logger.info(
            f"Approval requested: task={task_id}, type={task_type}, "
            f"assigned_to={assigned_operator}"
        )

        return response

    def _get_available_operator(
        self,
        task_type: str,
        priority: str
    ) -> str | None:
        """获取可用的操作员

        TODO: 实际实现应该查询操作员排班系统
        """
        return f"operator-{task_type[:3]}-001"

    def approve(
        self,
        approval_id: UUID,
        approver_id: str,
        comments: str | None = None
    ) -> bool:
        """批准任务"""
        if approval_id not in self._approval_requests:
            return False

        request = self._approval_requests[approval_id]
        request.status = ApprovalStatus.APPROVED

        logger.info(f"Task approved: {request.task_id} by {approver_id}")
        return True

    def reject(
        self,
        approval_id: UUID,
        rejector_id: str,
        reason: str | None = None
    ) -> bool:
        """拒绝任务"""
        if approval_id not in self._approval_requests:
            return False

        request = self._approval_requests[approval_id]
        request.status = ApprovalStatus.REJECTED

        logger.info(f"Task rejected: {request.task_id} by {rejector_id}, reason={reason}")
        return True

    def escalate(
        self,
        agent_id: str,
        reason: str | EscalationReason,
        context: dict[str, Any] | None = None,
        original_task_id: str | None = None,
    ) -> EscalationResult:
        """升级到人工处理

        Args:
            agent_id: 智能体ID
            reason: 升级原因
            context: 上下文信息
            original_task_id: 原始任务ID

        Returns:
            EscalationResult: 升级结果
        """
        if isinstance(reason, str):
            reason = EscalationReason(reason)

        priority = self._determine_escalation_priority(reason, context or {})
        assigned_to = self._assign_escalation_handler(reason, priority)

        result = EscalationResult(
            escalated=True,
            assigned_to=assigned_to,
            priority=priority,
        )

        self._escalations[result.escalation_id] = result

        logger.warning(
            f"Task escalated: agent={agent_id}, reason={reason}, "
            f"assigned_to={assigned_to}, priority={priority}"
        )

        return result

    def _determine_escalation_priority(
        self,
        reason: EscalationReason,
        context: dict[str, Any]
    ) -> str:
        """确定升级优先级"""
        if reason == EscalationReason.HIGH_RISK:
            return "critical"
        elif reason == EscalationReason.SYSTEM_ERROR:
            return "high"
        elif reason == EscalationReason.LOW_CONFIDENCE:
            confidence = context.get("confidence", 0.5)
            return "high" if confidence < 0.3 else "normal"
        return "normal"

    def _assign_escalation_handler(
        self,
        reason: EscalationReason,
        priority: str
    ) -> str | None:
        """分配升级处理人员

        TODO: 实际实现应该查询值班系统
        """
        if priority == "critical":
            return "duty-manager-001"
        return "senior-operator-001"

    def get_approval_status(self, task_id: str) -> ApprovalStatus | None:
        """获取任务审批状态"""
        approval_id = self._task_approvals.get(task_id)
        if approval_id and approval_id in self._approval_requests:
            return self._approval_requests[approval_id].status
        return None

    def get_stats(self) -> CollaborationStats:
        """获取协同统计"""
        today = datetime.utcnow().date()

        pending = sum(
            1 for r in self._approval_requests.values()
            if r.status == ApprovalStatus.PENDING
        )

        today_requests = [
            r for r in self._approval_requests.values()
            if r.created_at.date() == today
        ]

        approved_today = sum(
            1 for r in today_requests
            if r.status == ApprovalStatus.APPROVED
        )

        rejected_today = sum(
            1 for r in today_requests
            if r.status == ApprovalStatus.REJECTED
        )

        escalated_today = sum(
            1 for e in self._escalations.values()
            if e.timestamp.date() == today
        )

        return CollaborationStats(
            pending_approvals=pending,
            approved_today=approved_today,
            rejected_today=rejected_today,
            escalated_today=escalated_today,
            average_response_time_seconds=0.0  # TODO: 实际计算
        )
```

**Step 7: Create main.py**

```python
# services/isdp/human-ai/main.py
"""Human-AI 人机协同服务

提供人类反馈收集和人机协作功能的REST API。
"""
import logging
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .models import (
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
from .feedback_collector import FeedbackCollector
from .collaboration_manager import CollaborationManager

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

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


@app.get("/v1/feedback/decision/{decision_id}", response_model=list[FeedbackRecord])
async def get_decision_feedback(decision_id: str):
    """获取决策的所有反馈"""
    if feedback_collector is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback collector not initialized"
        )

    return feedback_collector.get_decision_feedback(decision_id)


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

    status = collaboration_manager.get_approval_status(task_id)
    if status is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No approval found for task {task_id}"
        )
    return {"task_id": task_id, "status": status}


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
```

**Step 8: Create requirements.txt**

```txt
# services/isdp/human-ai/requirements.txt
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
httpx>=0.26.0
redis>=5.0.0
sqlalchemy>=2.0.0
asyncpg>=0.29.0
opentelemetry-api>=1.22.0
opentelemetry-sdk>=1.22.0
opentelemetry-instrumentation-fastapi>=0.43b0
```

**Step 9: Create __init__.py**

```python
# services/isdp/human-ai/__init__.py
"""Human-AI 人机协同服务"""
```

**Step 10: Run test to verify it passes**

Run: `cd /Users/xiaodongzheng/exps/grid-autopilot && python -m pytest tests/unit/isdp/test_human_ai.py -v`
Expected: PASS (4 tests)

**Step 11: Commit**

```bash
git add services/isdp/human-ai/ tests/unit/isdp/test_human_ai.py
git commit -m "feat(isdp): add human-ai service for feedback collection and collaboration

- Add FeedbackCollector for human feedback on AI decisions
- Add CollaborationManager for approval workflow and escalation
- Add FastAPI endpoints for feedback and collaboration APIs
- Add comprehensive data models with Pydantic v2
- Add unit tests for core functionality"
```

---

### Task 2: 创建 explanation 服务

**Files:**
- Create: `services/fcds/explanation/main.py`
- Create: `services/fcds/explanation/config.py`
- Create: `services/fcds/explanation/models.py`
- Create: `services/fcds/explanation/explainer.py`
- Create: `services/fcds/explanation/requirements.txt`
- Test: `tests/unit/fcds/test_explanation.py`

> 详细步骤参照 Task 1 模式，创建方案解释服务，支持:
> - 决策推理链可视化
> - 自然语言解释生成
> - 风险因素分析
> - 对比方案说明

---

### Task 3: 创建 execution 服务

**Files:**
- Create: `services/fcds/execution/main.py`
- Create: `services/fcds/execution/config.py`
- Create: `services/fcds/execution/models.py`
- Create: `services/fcds/execution/executor.py`
- Create: `services/fcds/execution/monitor.py`
- Create: `services/fcds/execution/requirements.txt`
- Test: `tests/unit/fcds/test_execution.py`

> 详细步骤参照 Task 1 模式，创建执行监控服务，支持:
> - 方案执行状态跟踪
> - 步骤完成确认
> - 异常检测和回滚
> - 执行日志记录

---

## Phase 2: GMCP 服务依赖配置补全 (P1)

### Task 4: 为 GMCP 服务添加 requirements.txt

**Files:**
- Create: `services/gmcp/data-ingestion/requirements.txt`
- Create: `services/gmcp/time-series/requirements.txt`
- Create: `services/gmcp/topology/requirements.txt`
- Create: `services/gmcp/consistency/requirements.txt`
- Create: `services/gmcp/knowledge/requirements.txt`

**Step 1: Create data-ingestion/requirements.txt**

```txt
# services/gmcp/data-ingestion/requirements.txt
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
aiokafka>=0.10.0
redis>=5.0.0
httpx>=0.26.0
opentelemetry-api>=1.22.0
opentelemetry-sdk>=1.22.0
opentelemetry-instrumentation-fastapi>=0.43b0
```

**Step 2: Create time-series/requirements.txt**

```txt
# services/gmcp/time-series/requirements.txt
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
torch>=2.1.0
numpy>=1.26.0
pandas>=2.1.0
scikit-learn>=1.3.0
timescaledb>=0.6.0
opentelemetry-api>=1.22.0
opentelemetry-sdk>=1.22.0
```

**Step 3-5: 类似创建其他服务的 requirements.txt**

**Step 6: Commit**

```bash
git add services/gmcp/*/requirements.txt
git commit -m "chore(gmcp): add requirements.txt for all GMCP services

- Add dependency specifications for data-ingestion
- Add dependency specifications for time-series
- Add dependency specifications for topology
- Add dependency specifications for consistency
- Add dependency specifications for knowledge"
```

---

## Phase 3: 单元测试补全 (P1)

### Task 5: 为 GMCP 服务添加测试目录和基础测试

**Files:**
- Create: `services/gmcp/data-ingestion/tests/__init__.py`
- Create: `services/gmcp/data-ingestion/tests/test_adapters.py`
- Create: `services/gmcp/time-series/tests/__init__.py`
- Create: `services/gmcp/time-series/tests/test_anomaly_detector.py`
- ... (为每个服务创建)

> 每个服务添加至少3个基础测试用例，覆盖:
> - 健康检查端点
> - 核心业务逻辑
> - 错误处理

---

## Phase 4: 文档更新 (P2)

### Task 6: 更新 TODO.md 反映实际状态

**Files:**
- Modify: `TODO.md`

> 根据审查结果更新完成度百分比

### Task 7: 更新 CLAUDE.md 添加新服务

**Files:**
- Modify: `CLAUDE.md`

> 添加 human-ai, explanation, execution 服务的描述

---

## 执行检查清单

- [ ] Phase 1 完成后运行: `make test`
- [ ] Phase 2 完成后验证: `pip install -r requirements.txt` 对每个服务
- [ ] Phase 3 完成后验证: `pytest --cov` 达到 80%
- [ ] Phase 4 完成后验证: 文档与代码一致

---

## 时间线

| Phase | 任务数 | 预期输出 |
|-------|--------|----------|
| Phase 1 | 3 | 3个新服务完全实现 |
| Phase 2 | 1 | 5个 requirements.txt |
| Phase 3 | 1 | 8+ 测试文件 |
| Phase 4 | 2 | 更新的文档 |

---

**Plan complete and saved to `docs/plans/2026-01-25-service-completion.md`**
