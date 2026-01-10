"""
Feedback data models.

Defines structures for different types of user feedback.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class FeedbackType(str, Enum):
    """Types of feedback."""

    RATING = "rating"
    CORRECTION = "correction"
    REJECTION = "rejection"
    IMPLICIT_SUCCESS = "implicit_success"
    IMPLICIT_FAILURE = "implicit_failure"


class FeedbackTag(str, Enum):
    """Quick feedback tags."""

    HELPFUL = "helpful"
    INCORRECT = "incorrect"
    INCOMPLETE = "incomplete"
    SLOW = "slow"
    CONFUSING = "confusing"
    ACCURATE = "accurate"


class Rating(BaseModel):
    """Star rating feedback."""

    stars: int = Field(..., ge=1, le=5, description="1-5 star rating")
    tags: list[FeedbackTag] = Field(default_factory=list, description="Quick feedback tags")
    comment: Optional[str] = Field(None, description="Optional text comment")


class Correction(BaseModel):
    """User correction of agent output."""

    original_suggestion: str = Field(..., description="Original agent suggestion")
    user_correction: str = Field(..., description="User's corrected version")
    correction_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Context of the change",
    )
    field_path: Optional[str] = Field(None, description="Path to corrected field")


class Rejection(BaseModel):
    """Rejection of agent recommendation."""

    reason: Optional[str] = Field(None, description="Rejection reason")
    alternative_action: Optional[str] = Field(None, description="Alternative action taken")
    task_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Task context for pattern analysis",
    )


class ImplicitSignal(BaseModel):
    """Implicit success/failure signal."""

    signal_type: str = Field(..., description="Type of implicit signal")
    task_completed: bool = Field(..., description="Whether task was completed")
    followed_guidance: bool = Field(True, description="Whether user followed agent guidance")
    duration_seconds: Optional[float] = Field(None, description="Time to complete task")
    steps_taken: int = Field(0, description="Number of steps taken")


class Feedback(BaseModel):
    """Complete feedback record."""

    feedback_id: str = Field(..., description="Unique feedback identifier")
    feedback_type: FeedbackType = Field(..., description="Type of feedback")
    session_id: str = Field(..., description="Session where feedback originated")
    task_id: str = Field(..., description="Task the feedback relates to")
    agent_id: str = Field(..., description="Agent that produced the output")
    prompt_template_id: Optional[str] = Field(None, description="Prompt template used")
    user_id: Optional[str] = Field(None, description="User providing feedback")

    # Specific feedback data (one of these will be populated)
    rating: Optional[Rating] = None
    correction: Optional[Correction] = None
    rejection: Optional[Rejection] = None
    implicit_signal: Optional[ImplicitSignal] = None

    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    weight: float = Field(1.0, ge=0.0, le=1.0, description="Feedback weight")
    processed: bool = Field(False, description="Whether feedback has been processed")
    context: dict[str, Any] = Field(default_factory=dict, description="Additional context")

    def get_normalized_score(self) -> Optional[float]:
        """Get normalized score (0-1) from feedback.

        Returns:
            Normalized score or None if not applicable
        """
        if self.rating:
            return (self.rating.stars - 1) / 4.0  # 1-5 -> 0-1

        if self.correction:
            return 0.3  # Corrections indicate moderate issues

        if self.rejection:
            return 0.0  # Rejections indicate major issues

        if self.implicit_signal:
            if self.implicit_signal.task_completed and self.implicit_signal.followed_guidance:
                return 0.7  # Good implicit signal
            elif self.implicit_signal.task_completed:
                return 0.5  # Task completed but didn't follow guidance
            else:
                return 0.2  # Task not completed

        return None
