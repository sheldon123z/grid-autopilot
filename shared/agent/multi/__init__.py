"""
Multi-Agent Orchestration Module

Provides role-based agent collaboration with:
- Specialized agent roles (Planner, Executor, Critic, Reviewer)
- Task decomposition and tool assignment
- Consensus mechanism for conflict resolution
- LangGraph StateGraph integration
"""

from .roles.base import BaseRole, RoleContext, RoleOutput, RoleType
from .roles.planner import PlannerRole, PlannerConfig, ExecutionPlan, PlanStep
from .roles.executor import ExecutorRole, ExecutorConfig, ToolResult
from .roles.critic import CriticRole, CriticConfig, ValidationResult, ValidationIssue
from .roles.reviewer import ReviewerRole, ReviewerConfig, ReviewSummary, FinalOutput
from .decomposition.strategy import (
    TaskDecomposer,
    SubTask,
    DecompositionConfig,
    DecompositionStrategy,
    DecompositionResult,
)
from .consensus.mechanism import (
    ConsensusMechanism,
    ConsensusResult,
    ConsensusConfig,
    Vote,
    ConflictType,
)
from .orchestrator.graph import (
    MultiAgentOrchestrator,
    OrchestrationConfig,
    OrchestrationState,
)

__all__ = [
    # Base
    "BaseRole",
    "RoleContext",
    "RoleOutput",
    "RoleType",
    # Roles
    "PlannerRole",
    "PlannerConfig",
    "ExecutionPlan",
    "PlanStep",
    "ExecutorRole",
    "ExecutorConfig",
    "ToolResult",
    "CriticRole",
    "CriticConfig",
    "ValidationResult",
    "ValidationIssue",
    "ReviewerRole",
    "ReviewerConfig",
    "ReviewSummary",
    "FinalOutput",
    # Decomposition
    "TaskDecomposer",
    "SubTask",
    "DecompositionConfig",
    "DecompositionStrategy",
    "DecompositionResult",
    # Consensus
    "ConsensusMechanism",
    "ConsensusResult",
    "ConsensusConfig",
    "Vote",
    "ConflictType",
    # Orchestrator
    "MultiAgentOrchestrator",
    "OrchestrationConfig",
    "OrchestrationState",
]
