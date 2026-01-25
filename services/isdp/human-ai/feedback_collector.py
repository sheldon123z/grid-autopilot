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
