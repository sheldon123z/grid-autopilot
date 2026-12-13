"""
Multi-Agent Orchestration Module

Provides role-based agent collaboration with:
- Specialized agent roles (Planner, Executor, Critic, Reviewer)
- Task decomposition and tool assignment
- Consensus mechanism for conflict resolution
- LangGraph StateGraph integration
"""

from .consensus.mechanism import (ConflictType, ConsensusConfig,
                                  ConsensusMechanism, ConsensusResult, Vote)
from .decomposition.strategy import (DecompositionConfig, DecompositionResult,
                                     DecompositionStrategy, SubTask,
                                     TaskDecomposer)
from .orchestrator.graph import (MultiAgentOrchestrator, OrchestrationConfig,
                                 OrchestrationState)
from .roles.base import BaseRole, RoleContext, RoleOutput, RoleType
from .roles.critic import (CriticConfig, CriticRole, ValidationIssue,
                           ValidationResult)
from .roles.executor import ExecutorConfig, ExecutorRole, ToolResult
from .roles.planner import ExecutionPlan, PlannerConfig, PlannerRole, PlanStep
from .roles.reviewer import (FinalOutput, ReviewerConfig, ReviewerRole,
                             ReviewSummary)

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
