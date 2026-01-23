"""
Decision Policy Framework - Model-agnostic interface for decision generation.

This framework provides:
- Protocol definitions for decision policies
- Policy backend registry for pluggable implementations
- Configuration-driven policy selection
"""

from .base import (
    ActionResult,
    DecisionPolicy,
    PolicyConfig,
    TrainingMetrics,
)
from .registry import PolicyRegistry, get_policy

__all__ = [
    "DecisionPolicy",
    "ActionResult",
    "TrainingMetrics",
    "PolicyConfig",
    "PolicyRegistry",
    "get_policy",
]
