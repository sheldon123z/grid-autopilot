"""
Base role interface for multi-agent orchestration.

Defines the common interface and context that all agent roles implement.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class RoleType(str, Enum):
    """Types of agent roles."""

    PLANNER = "planner"
    EXECUTOR = "executor"
    CRITIC = "critic"
    REVIEWER = "reviewer"


class RoleContext(BaseModel):
    """Context passed to a role during execution."""

    session_id: str = Field(..., description="Session identifier")
    task_id: str = Field(..., description="Current task identifier")
    user_intent: str = Field(..., description="Original user intent")
    previous_actions: list[dict[str, Any]] = Field(
        default_factory=list, description="Actions taken by previous roles"
    )
    previous_results: list[dict[str, Any]] = Field(
        default_factory=list, description="Results from previous roles"
    )
    accumulated_context: dict[str, Any] = Field(
        default_factory=dict, description="Accumulated context from the chain"
    )
    remaining_goals: list[str] = Field(
        default_factory=list, description="Goals not yet achieved"
    )
    confidence_assessments: dict[str, float] = Field(
        default_factory=dict, description="Confidence scores from previous roles"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    def add_action(self, action: dict[str, Any]) -> None:
        """Add an action to the history."""
        self.previous_actions.append({
            **action,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def add_result(self, result: dict[str, Any]) -> None:
        """Add a result to the history."""
        self.previous_results.append({
            **result,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def update_confidence(self, key: str, value: float) -> None:
        """Update a confidence assessment."""
        self.confidence_assessments[key] = value

    def mark_goal_complete(self, goal: str) -> None:
        """Mark a goal as completed."""
        if goal in self.remaining_goals:
            self.remaining_goals.remove(goal)


class RoleOutput(BaseModel):
    """Output from a role execution."""

    role: RoleType = Field(..., description="Role that produced this output")
    success: bool = Field(..., description="Whether execution succeeded")
    actions: list[dict[str, Any]] = Field(
        default_factory=list, description="Actions performed"
    )
    results: list[dict[str, Any]] = Field(
        default_factory=list, description="Results produced"
    )
    recommendations: list[str] = Field(
        default_factory=list, description="Recommendations for next role"
    )
    issues: list[str] = Field(
        default_factory=list, description="Issues or concerns identified"
    )
    confidence: float = Field(0.8, ge=0.0, le=1.0, description="Confidence in output")
    next_role: Optional[RoleType] = Field(None, description="Suggested next role")
    should_terminate: bool = Field(False, description="Whether to terminate the chain")
    context_updates: dict[str, Any] = Field(
        default_factory=dict, description="Updates to accumulated context"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def to_context_update(self) -> dict[str, Any]:
        """Convert output to context update for next role."""
        return {
            "last_role": self.role.value,
            "last_actions": self.actions,
            "last_results": self.results,
            "last_confidence": self.confidence,
            "issues_raised": self.issues,
            **self.context_updates,
        }


class BaseRole(ABC):
    """Abstract base class for agent roles."""

    def __init__(self, role_type: RoleType, config: Optional[dict[str, Any]] = None):
        """Initialize role.

        Args:
            role_type: Type of this role
            config: Optional configuration dictionary
        """
        self.role_type = role_type
        self.config = config or {}

    @property
    def name(self) -> str:
        """Get role name."""
        return self.role_type.value

    @abstractmethod
    async def execute(self, context: RoleContext) -> RoleOutput:
        """Execute the role's responsibilities.

        Args:
            context: Current context including history and goals

        Returns:
            RoleOutput with actions, results, and recommendations
        """
        pass

    @abstractmethod
    async def validate_prerequisites(self, context: RoleContext) -> tuple[bool, list[str]]:
        """Check if prerequisites for this role are met.

        Args:
            context: Current context

        Returns:
            Tuple of (is_valid, list of missing prerequisites)
        """
        pass

    def can_proceed(self, context: RoleContext) -> bool:
        """Quick check if role can proceed without detailed validation."""
        return True

    async def on_enter(self, context: RoleContext) -> None:
        """Called when entering this role. Override for setup logic."""
        pass

    async def on_exit(self, output: RoleOutput) -> None:
        """Called when exiting this role. Override for cleanup logic."""
        pass
