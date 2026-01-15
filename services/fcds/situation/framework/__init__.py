"""
Situation Awareness Framework - Model-agnostic interface for spatio-temporal models.

This framework provides:
- Protocol definitions for situation awareness models
- Model backend registry for pluggable implementations
- Configuration-driven model selection
"""

from .base import (
    SituationAwarenessModel,
    NodeEmbeddings,
    RiskScores,
    Trajectories,
    AttentionWeights,
)
from .registry import ModelRegistry, get_model

__all__ = [
    "SituationAwarenessModel",
    "NodeEmbeddings",
    "RiskScores",
    "Trajectories",
    "AttentionWeights",
    "ModelRegistry",
    "get_model",
]
