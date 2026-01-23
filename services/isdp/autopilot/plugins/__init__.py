"""Autopilot skill plugins module."""

from .base import SkillContext, SkillPlugin, SkillResult
from .cruise import CruiseOrchestrationSkill
from .diagnosis import DiagnosisSkill
from .disposal import DisposalSkill
from .knowledge import KnowledgeSkill
from .registry import SkillPluginRegistry
from .review import ReviewSkill

__all__ = [
    "SkillPlugin",
    "SkillContext",
    "SkillResult",
    "SkillPluginRegistry",
    "CruiseOrchestrationSkill",
    "DiagnosisSkill",
    "DisposalSkill",
    "KnowledgeSkill",
    "ReviewSkill",
]
