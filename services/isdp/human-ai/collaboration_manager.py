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
