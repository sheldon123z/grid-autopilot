"""
Human Intervention Decider

根据多种规则判断是否需要人工干预:
- 关键操作检测 (停电、倒闸、跳闸等)
- 低置信度结果
- 多次失败升级
- 用户显式确认请求
- LLM 建议的干预
"""

import logging
import re
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from .config import HumanInterventionConfig
from .state import InterventionRequest

logger = logging.getLogger(__name__)


class InterventionDecision:
    """干预决策结果"""

    def __init__(
        self,
        should_intervene: bool,
        reason: str = "",
        trigger_type: str = "",
        urgency: str = "medium",
        options: Optional[list[str]] = None,
        recommended_option: Optional[str] = None,
        confidence_score: Optional[float] = None,
        context_details: Optional[dict[str, Any]] = None,
    ):
        self.should_intervene = should_intervene
        self.reason = reason
        self.trigger_type = trigger_type
        self.urgency = urgency
        self.options = options or []
        self.recommended_option = recommended_option
        self.confidence_score = confidence_score
        self.context_details = context_details or {}

    def to_intervention_request(
        self,
        context_summary: str = "",
        timeout_minutes: int = 10,
    ) -> InterventionRequest:
        """转换为 InterventionRequest"""
        return InterventionRequest(
            id=str(uuid4()),
            trigger_reason=self.trigger_type,
            trigger_type=self.trigger_type,
            context_summary=context_summary or self.reason,
            options=self.options,
            recommended_option=self.recommended_option,
            confidence_score=self.confidence_score,
            urgency=self.urgency,
            created_at=datetime.now().isoformat(),
            timeout_minutes=timeout_minutes,
            resolved=False,
            user_response=None,
            user_comment=None,
            resolved_at=None,
        )


class HumanInterventionDecider:
    """
    人工干预决策器

    根据配置的规则和阈值判断 Agent 执行过程中是否需要暂停并请求人工干预。
    """

    def __init__(self, config: Optional[HumanInterventionConfig] = None):
        self.config = config or HumanInterventionConfig()
        # 预编译关键词正则
        self._critical_pattern = self._compile_keyword_pattern(
            self.config.critical_keywords
        )
        self._confirmation_pattern = self._compile_keyword_pattern(
            self.config.confirmation_keywords
        )

    @staticmethod
    def _compile_keyword_pattern(keywords: list[str]) -> Optional[re.Pattern]:
        """将关键词列表编译为正则表达式"""
        if not keywords:
            return None
        escaped = [re.escape(kw) for kw in keywords]
        return re.compile("|".join(escaped), re.IGNORECASE)

    def should_involve_human(
        self,
        *,
        task_text: str = "",
        confidence_score: Optional[float] = None,
        failure_count: int = 0,
        user_message: str = "",
        agent_metadata: Optional[dict[str, Any]] = None,
        affected_users: int = 0,
        cost_cny: float = 0.0,
    ) -> InterventionDecision:
        """
        综合判断是否需要人工干预

        按优先级依次检查各触发条件，返回第一个匹配的决策。

        Args:
            task_text: 当前任务文本/生成的方案文本
            confidence_score: Agent 输出的置信度分数
            failure_count: 同一任务的累计失败次数
            user_message: 用户原始消息
            agent_metadata: Agent 返回的元数据
            affected_users: 影响的用户数量
            cost_cny: 涉及的费用(人民币)

        Returns:
            InterventionDecision 干预决策
        """
        # 1. 检查 LLM 建议的干预（优先级最高）
        decision = self._check_llm_suggestion(agent_metadata)
        if decision.should_intervene:
            return decision

        # 2. 检查关键操作
        decision = self._check_critical_operations(task_text)
        if decision.should_intervene:
            return decision

        # 3. 检查安全影响
        decision = self._check_safety_impact(affected_users, cost_cny)
        if decision.should_intervene:
            return decision

        # 4. 检查低置信度
        decision = self._check_low_confidence(confidence_score)
        if decision.should_intervene:
            return decision

        # 5. 检查多次失败
        decision = self._check_failure_escalation(failure_count)
        if decision.should_intervene:
            return decision

        # 6. 检查用户显式确认请求
        decision = self._check_user_confirmation(user_message)
        if decision.should_intervene:
            return decision

        return InterventionDecision(should_intervene=False)

    def _check_critical_operations(self, text: str) -> InterventionDecision:
        """检查文本中是否包含关键操作关键词"""
        if not text or not self._critical_pattern:
            return InterventionDecision(should_intervene=False)

        matches = self._critical_pattern.findall(text)
        if matches:
            unique_matches = list(set(matches))
            logger.info(f"检测到关键操作关键词: {unique_matches}")
            return InterventionDecision(
                should_intervene=True,
                reason=f"检测到关键操作: {', '.join(unique_matches)}，需要人工确认后执行",
                trigger_type="critical_operation",
                urgency="high",
                options=["批准执行", "重新调度", "取消操作"],
                recommended_option="批准执行",
                context_details={"matched_keywords": unique_matches},
            )
        return InterventionDecision(should_intervene=False)

    def _check_safety_impact(
        self, affected_users: int, cost_cny: float
    ) -> InterventionDecision:
        """检查安全影响（用户数和费用）"""
        reasons = []
        if affected_users > 1000:
            reasons.append(f"影响用户数: {affected_users}")
        if cost_cny > 10000:
            reasons.append(f"涉及费用: {cost_cny:.0f}元")

        if reasons:
            return InterventionDecision(
                should_intervene=True,
                reason=f"高影响操作 - {'; '.join(reasons)}，需要人工审批",
                trigger_type="safety_impact",
                urgency="high",
                options=["批准", "拒绝", "修改方案"],
                recommended_option=None,
                context_details={
                    "affected_users": affected_users,
                    "cost_cny": cost_cny,
                },
            )
        return InterventionDecision(should_intervene=False)

    def _check_low_confidence(
        self, confidence_score: Optional[float]
    ) -> InterventionDecision:
        """检查置信度是否低于阈值"""
        if confidence_score is None:
            return InterventionDecision(should_intervene=False)

        if confidence_score < self.config.confidence_threshold:
            return InterventionDecision(
                should_intervene=True,
                reason=(
                    f"Agent 置信度 ({confidence_score:.2f}) "
                    f"低于阈值 ({self.config.confidence_threshold})，"
                    "建议人工审核结果"
                ),
                trigger_type="low_confidence",
                urgency="medium",
                options=["确认结果", "提供补充信息", "人工处理"],
                recommended_option="确认结果",
                confidence_score=confidence_score,
            )
        return InterventionDecision(should_intervene=False)

    def _check_failure_escalation(self, failure_count: int) -> InterventionDecision:
        """检查是否超过最大失败次数"""
        if failure_count > self.config.max_failures:
            return InterventionDecision(
                should_intervene=True,
                reason=(
                    f"任务已失败 {failure_count} 次"
                    f"（超过阈值 {self.config.max_failures}），"
                    "需要人工介入"
                ),
                trigger_type="failure_escalation",
                urgency="medium",
                options=["修改参数重试", "跳过任务", "人工执行", "终止流程"],
                recommended_option="修改参数重试",
                context_details={"failure_count": failure_count},
            )
        return InterventionDecision(should_intervene=False)

    def _check_user_confirmation(self, user_message: str) -> InterventionDecision:
        """检查用户是否显式请求确认"""
        if not user_message or not self._confirmation_pattern:
            return InterventionDecision(should_intervene=False)

        if self._confirmation_pattern.search(user_message):
            return InterventionDecision(
                should_intervene=True,
                reason="用户请求了人工确认",
                trigger_type="user_request",
                urgency="low",
                options=["确认继续", "修改方案", "取消"],
                recommended_option="确认继续",
            )
        return InterventionDecision(should_intervene=False)

    def _check_llm_suggestion(
        self, metadata: Optional[dict[str, Any]]
    ) -> InterventionDecision:
        """检查 LLM 是否建议人工干预"""
        if not metadata:
            return InterventionDecision(should_intervene=False)

        if metadata.get("llm_suggests_human"):
            reason = metadata.get("intervention_reason", "LLM 建议人工审核")
            return InterventionDecision(
                should_intervene=True,
                reason=reason,
                trigger_type="llm_suggestion",
                urgency=metadata.get("urgency", "medium"),
                options=metadata.get("options", ["确认", "修改", "拒绝"]),
                recommended_option=metadata.get("recommended_option"),
                context_details={"llm_metadata": metadata},
            )
        return InterventionDecision(should_intervene=False)
