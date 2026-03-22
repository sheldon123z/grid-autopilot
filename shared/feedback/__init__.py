"""
Feedback Loop & Continuous Learning Module

Provides:
- User feedback collection (ratings, corrections, rejections)
- Feedback-driven prompt optimization
- Knowledge base synchronization and updates
- Learning pipeline governance with audit trails
"""

from .collection.collector import FeedbackCollector, FeedbackConfig
from .collection.models import (Correction, Feedback, FeedbackType,
                                ImplicitSignal, Rating, Rejection)
from .governance.approval import (ApprovalRequest, ApprovalStatus,
                                  ApprovalWorkflow)
from .governance.audit import AuditAction, AuditEntry, LearningAudit
from .knowledge.case_store import CaseStore, ExperienceCase
from .knowledge.sync import KnowledgeSync, SyncConfig
from .optimization.aggregator import AggregationResult, FeedbackAggregator
from .optimization.prompt_optimizer import PromptOptimizer, PromptVersion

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
