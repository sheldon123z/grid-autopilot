"""Duration estimation service for execution tasks.

This module provides estimated execution duration based on task type,
helping users understand how long tasks will take before deciding
to wait or leave the page.
"""

from enum import Enum, StrEnum
from typing import Optional


class TaskType(StrEnum):
    """Known task types with predefined duration estimates."""

    # Quick operations (< 1 minute)
    QUERY = "query"  # Simple data queries
    LOOKUP = "lookup"  # Knowledge base lookups

    # Medium operations (1-3 minutes)
    ANALYSIS = "analysis"  # Data analysis tasks
    TICKET = "ticket"  # Ticket generation
    SUMMARY = "summary"  # Report summaries

    # Long operations (3-5 minutes)
    DIAGNOSIS = "diagnosis"  # Fault diagnosis
    REPORT = "report"  # Full report generation
    SCHEDULING = "scheduling"  # Schedule optimization

    # Very long operations (5+ minutes)
    SIMULATION = "simulation"  # Digital twin simulation
    COMPREHENSIVE = "comprehensive"  # Multi-step comprehensive tasks


# Default duration estimates in seconds
DEFAULT_ESTIMATES: dict[str, int] = {
    # Quick operations
    TaskType.QUERY.value: 30,
    TaskType.LOOKUP.value: 20,
    # Medium operations
    TaskType.ANALYSIS.value: 90,
    TaskType.TICKET.value: 60,
    TaskType.SUMMARY.value: 45,
    # Long operations
    TaskType.DIAGNOSIS.value: 120,
    TaskType.REPORT.value: 180,
    TaskType.SCHEDULING.value: 150,
    # Very long operations
    TaskType.SIMULATION.value: 300,
    TaskType.COMPREHENSIVE.value: 240,
}

# Keywords used to detect task type from user input
TASK_TYPE_KEYWORDS: dict[str, list[str]] = {
    TaskType.QUERY.value: [
        "查询",
        "query",
        "查找",
        "搜索",
        "获取",
        "查看",
        "显示",
        "列出",
        "统计",
        "count",
        "list",
    ],
    TaskType.LOOKUP.value: [
        "知识",
        "knowledge",
        "规程",
        "标准",
        "规范",
        "手册",
        "文档",
        "doc",
        "说明",
    ],
    TaskType.ANALYSIS.value: [
        "分析",
        "analysis",
        "analyze",
        "趋势",
        "对比",
        "评估",
        "evaluate",
        "assess",
    ],
    TaskType.TICKET.value: [
        "票",
        "ticket",
        "工单",
        "任务单",
        "操作票",
        "工作票",
        "倒闸",
    ],
    TaskType.SUMMARY.value: [
        "总结",
        "summary",
        "概要",
        "摘要",
        "简报",
        "汇总",
        "brief",
    ],
    TaskType.DIAGNOSIS.value: [
        "诊断",
        "diagnosis",
        "故障",
        "fault",
        "异常",
        "排查",
        "定位",
        "troubleshoot",
        "问题",
    ],
    TaskType.REPORT.value: [
        "报告",
        "report",
        "报表",
        "详细分析",
        "完整",
        "comprehensive",
        "详尽",
    ],
    TaskType.SCHEDULING.value: [
        "调度",
        "schedule",
        "计划",
        "plan",
        "排程",
        "优化",
        "optimize",
        "编排",
    ],
    TaskType.SIMULATION.value: [
        "仿真",
        "simulation",
        "模拟",
        "simulate",
        "孪生",
        "digital twin",
        "潮流",
        "power flow",
    ],
    TaskType.COMPREHENSIVE.value: [
        "综合",
        "全面",
        "多步骤",
        "完整流程",
        "端到端",
        "end-to-end",
        "全流程",
    ],
}


class DurationEstimator:
    """Service for estimating task execution duration.

    This estimator uses:
    1. Task type detection from user input keywords
    2. Step count adjustments (if known)
    3. Historical data (future enhancement)

    Usage:
        estimator = DurationEstimator()

        # Estimate from user message
        seconds = estimator.estimate_from_message("帮我生成今天的调度报告")
        # Returns: 180 (report task)

        # Estimate from task type
        seconds = estimator.estimate_by_type(TaskType.DIAGNOSIS)
        # Returns: 120

        # Refine estimate with step count
        seconds = estimator.refine_estimate(TaskType.DIAGNOSIS, total_steps=5)
        # Returns: adjusted estimate based on step count
    """

    # Seconds per step for step-based estimation
    DEFAULT_SECONDS_PER_STEP = 15

    def __init__(
        self,
        custom_estimates: dict[str, int] | None = None,
        seconds_per_step: int = DEFAULT_SECONDS_PER_STEP,
    ) -> None:
        """Initialize the duration estimator.

        Args:
            custom_estimates: Override default estimates for specific task types
            seconds_per_step: Seconds per step for step-based estimation
        """
        self._estimates = {**DEFAULT_ESTIMATES}
        if custom_estimates:
            self._estimates.update(custom_estimates)
        self._seconds_per_step = seconds_per_step

    def detect_task_type(self, message: str) -> TaskType | None:
        """Detect task type from user message content.

        Args:
            message: User's input message

        Returns:
            Detected TaskType or None if unknown
        """
        message_lower = message.lower()

        # Score each task type based on keyword matches
        scores: dict[str, int] = {}
        for task_type, keywords in TASK_TYPE_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in message_lower)
            if score > 0:
                scores[task_type] = score

        if not scores:
            return None

        # Return the task type with highest score
        best_type = max(scores, key=scores.get)
        try:
            return TaskType(best_type)
        except ValueError:
            return None

    def estimate_by_type(self, task_type: TaskType) -> int:
        """Get duration estimate for a task type.

        Args:
            task_type: The task type

        Returns:
            Estimated duration in seconds
        """
        return self._estimates.get(task_type.value, 60)

    def estimate_from_message(self, message: str) -> int | None:
        """Estimate duration from user message.

        Args:
            message: User's input message

        Returns:
            Estimated duration in seconds, or None if task type unknown
        """
        task_type = self.detect_task_type(message)
        if task_type:
            return self.estimate_by_type(task_type)
        return None

    def refine_estimate(
        self,
        task_type: TaskType | None = None,
        total_steps: int | None = None,
        base_estimate: int | None = None,
    ) -> int:
        """Refine duration estimate based on additional information.

        This can be called during execution when more information
        is available (e.g., after planning phase reveals step count).

        Args:
            task_type: The task type (if known)
            total_steps: Total number of steps (if known)
            base_estimate: Override base estimate

        Returns:
            Refined duration estimate in seconds
        """
        # Start with base estimate
        if base_estimate is not None:
            estimate = base_estimate
        elif task_type:
            estimate = self.estimate_by_type(task_type)
        else:
            estimate = 60  # Default 1 minute

        # Adjust based on step count if known
        if total_steps is not None and total_steps > 0:
            step_based = total_steps * self._seconds_per_step
            # Use weighted average: 40% type-based, 60% step-based
            estimate = int(0.4 * estimate + 0.6 * step_based)

        return estimate

    def get_display_text(self, seconds: int | None) -> str:
        """Convert seconds to human-readable display text.

        Args:
            seconds: Duration in seconds

        Returns:
            Human-readable duration string (Chinese)
        """
        if seconds is None:
            return "估计时间未知"

        if seconds < 60:
            return f"约 {seconds} 秒"
        if seconds < 120:
            return "约 1 分钟"
        if seconds < 300:
            minutes = seconds // 60
            return f"约 {minutes} 分钟"
        if seconds < 600:
            return "约 5 分钟"
        minutes = seconds // 60
        return f"约 {minutes} 分钟"


# Global estimator instance
_estimator: DurationEstimator | None = None


def get_duration_estimator() -> DurationEstimator:
    """Get or create the global duration estimator instance."""
    global _estimator
    if _estimator is None:
        _estimator = DurationEstimator()
    return _estimator
