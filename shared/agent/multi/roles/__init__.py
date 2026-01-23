"""Agent roles for multi-agent orchestration."""

from .base import BaseRole, RoleContext, RoleOutput, RoleType
from .critic import CriticConfig, CriticRole, ValidationIssue, ValidationResult
from .executor import ExecutorConfig, ExecutorRole, ToolResult
from .planner import ExecutionPlan, PlannerConfig, PlannerRole, PlanStep
from .reviewer import FinalOutput, ReviewerConfig, ReviewerRole, ReviewSummary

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
