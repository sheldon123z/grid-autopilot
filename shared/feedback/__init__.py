"""
Feedback Loop & Continuous Learning Module

Provides:
- User feedback collection (ratings, corrections, rejections)
- Feedback-driven prompt optimization
- Knowledge base synchronization and updates
- Learning pipeline governance with audit trails
"""

from .collection.collector import FeedbackCollector, FeedbackConfig
from .collection.models import (
    Feedback,
    FeedbackType,
    Rating,
    Correction,
    Rejection,
    ImplicitSignal,
)
from .optimization.aggregator import FeedbackAggregator, AggregationResult
from .optimization.prompt_optimizer import PromptOptimizer, PromptVersion
from .knowledge.sync import KnowledgeSync, SyncConfig
from .knowledge.case_store import CaseStore, ExperienceCase
from .governance.approval import ApprovalWorkflow, ApprovalRequest, ApprovalStatus
from .governance.audit import LearningAudit, AuditEntry, AuditAction

__all__ = [
    # Collection
    "FeedbackCollector",
    "FeedbackConfig",
    "Feedback",
    "FeedbackType",
    "Rating",
    "Correction",
    "Rejection",
    "ImplicitSignal",
    # Optimization
    "FeedbackAggregator",
    "AggregationResult",
    "PromptOptimizer",
    "PromptVersion",
    # Knowledge
    "KnowledgeSync",
    "SyncConfig",
    "CaseStore",
    "ExperienceCase",
    # Governance
    "ApprovalWorkflow",
    "ApprovalRequest",
    "ApprovalStatus",
    "LearningAudit",
    "AuditEntry",
    "AuditAction",
]
