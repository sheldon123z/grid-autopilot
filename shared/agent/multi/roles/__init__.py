"""Agent roles for multi-agent orchestration."""

from .base import BaseRole, RoleContext, RoleOutput, RoleType
from .planner import PlannerRole, PlannerConfig, ExecutionPlan, PlanStep
from .executor import ExecutorRole, ExecutorConfig, ToolResult
from .critic import CriticRole, CriticConfig, ValidationResult, ValidationIssue
from .reviewer import ReviewerRole, ReviewerConfig, ReviewSummary, FinalOutput

__all__ = [
    # Base
    "BaseRole",
    "RoleContext",
    "RoleOutput",
    "RoleType",
    # Planner
    "PlannerRole",
    "PlannerConfig",
    "ExecutionPlan",
    "PlanStep",
    # Executor
    "ExecutorRole",
    "ExecutorConfig",
    "ToolResult",
    # Critic
    "CriticRole",
    "CriticConfig",
    "ValidationResult",
    "ValidationIssue",
    # Reviewer
    "ReviewerRole",
    "ReviewerConfig",
    "ReviewSummary",
    "FinalOutput",
]
