"""
Feedback collector for gathering user feedback.

Implements non-blocking, optional feedback collection.
"""

import logging
import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from .models import (
    Feedback,
    FeedbackType,
    Rating,
    Correction,
    Rejection,
    ImplicitSignal,
    FeedbackTag,
)

logger = logging.getLogger(__name__)


class FeedbackConfig(BaseModel):
    """Configuration for feedback collector."""

    enable_implicit_signals: bool = Field(True, description="Collect implicit feedback")
    implicit_signal_weight: float = Field(0.5, description="Weight for implicit signals")
    queue_size: int = Field(1000, description="Max pending feedback items")
    auto_process_threshold: int = Field(100, description="Auto-process after N items")


class FeedbackCollector:
    """Collects user feedback on agent outputs.

    Provides non-blocking, optional feedback collection with:
    - Star ratings with quick tags
    - Correction tracking
    - Rejection tracking
    - Implicit success signals
    """

    def __init__(
        self,
        config: Optional[FeedbackConfig] = None,
        storage: Optional[Any] = None,
    ):
        """Initialize feedback collector.

        Args:
            config: Collector configuration
            storage: Optional storage backend
        """
        self.config = config or FeedbackConfig()
        self.storage = storage
        self._pending_feedback: list[Feedback] = []
        self._session_cache: dict[str, dict[str, Any]] = {}

    def collect_rating(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        stars: int,
        tags: Optional[list[str]] = None,
        comment: Optional[str] = None,
        prompt_template_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Feedback:
        """Collect star rating feedback.

        Args:
            session_id: Session identifier
            task_id: Task identifier
            agent_id: Agent identifier
            stars: 1-5 star rating
            tags: Quick feedback tags
            comment: Optional text comment
            prompt_template_id: Optional prompt template ID
            user_id: Optional user ID

        Returns:
            Created feedback record
        """
        # Convert string tags to FeedbackTag enums
        feedback_tags = []
        if tags:
            for tag in tags:
                try:
                    feedback_tags.append(FeedbackTag(tag.lower()))
                except ValueError:
                    logger.warning(f"Unknown feedback tag: {tag}")

        rating = Rating(
            stars=stars,
            tags=feedback_tags,
            comment=comment,
        )

        feedback = Feedback(
            feedback_id=f"fb_{uuid.uuid4().hex[:12]}",
            feedback_type=FeedbackType.RATING,
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
            rating=rating,
        )

        self._queue_feedback(feedback)
        return feedback

    def collect_correction(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        original_suggestion: str,
        user_correction: str,
        context: Optional[dict[str, Any]] = None,
        field_path: Optional[str] = None,
        prompt_template_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Feedback:
        """Collect user correction feedback.

        Args:
            session_id: Session identifier
            task_id: Task identifier
            agent_id: Agent identifier
            original_suggestion: Original agent suggestion
            user_correction: User's corrected version
            context: Context of the change
            field_path: Path to corrected field
            prompt_template_id: Optional prompt template ID
            user_id: Optional user ID

        Returns:
            Created feedback record
        """
        correction = Correction(
            original_suggestion=original_suggestion,
            user_correction=user_correction,
            correction_context=context or {},
            field_path=field_path,
        )

        feedback = Feedback(
            feedback_id=f"fb_{uuid.uuid4().hex[:12]}",
            feedback_type=FeedbackType.CORRECTION,
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
            correction=correction,
            weight=1.0,  # Corrections are high-value feedback
        )

        self._queue_feedback(feedback)
        return feedback

    def collect_rejection(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        reason: Optional[str] = None,
        alternative_action: Optional[str] = None,
        task_context: Optional[dict[str, Any]] = None,
        prompt_template_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Feedback:
        """Collect rejection feedback.

        Args:
            session_id: Session identifier
            task_id: Task identifier
            agent_id: Agent identifier
            reason: Rejection reason
            alternative_action: Alternative action taken
            task_context: Task context for pattern analysis
            prompt_template_id: Optional prompt template ID
            user_id: Optional user ID

        Returns:
            Created feedback record
        """
        rejection = Rejection(
            reason=reason,
            alternative_action=alternative_action,
            task_context=task_context or {},
        )

        feedback = Feedback(
            feedback_id=f"fb_{uuid.uuid4().hex[:12]}",
            feedback_type=FeedbackType.REJECTION,
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
            rejection=rejection,
            weight=1.0,  # Rejections are high-value feedback
        )

        self._queue_feedback(feedback)
        return feedback

    def collect_implicit_signal(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        task_completed: bool,
        followed_guidance: bool = True,
        signal_type: str = "task_completion",
        duration_seconds: Optional[float] = None,
        steps_taken: int = 0,
        prompt_template_id: Optional[str] = None,
    ) -> Optional[Feedback]:
        """Collect implicit success/failure signal.

        Args:
            session_id: Session identifier
            task_id: Task identifier
            agent_id: Agent identifier
            task_completed: Whether task was completed
            followed_guidance: Whether user followed agent guidance
            signal_type: Type of implicit signal
            duration_seconds: Time to complete task
            steps_taken: Number of steps taken
            prompt_template_id: Optional prompt template ID

        Returns:
            Created feedback record or None if disabled
        """
        if not self.config.enable_implicit_signals:
            return None

        implicit_signal = ImplicitSignal(
            signal_type=signal_type,
            task_completed=task_completed,
            followed_guidance=followed_guidance,
            duration_seconds=duration_seconds,
            steps_taken=steps_taken,
        )

        feedback_type = (
            FeedbackType.IMPLICIT_SUCCESS
            if task_completed and followed_guidance
            else FeedbackType.IMPLICIT_FAILURE
        )

        feedback = Feedback(
            feedback_id=f"fb_{uuid.uuid4().hex[:12]}",
            feedback_type=feedback_type,
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            prompt_template_id=prompt_template_id,
            implicit_signal=implicit_signal,
            weight=self.config.implicit_signal_weight,  # Lower weight for implicit
        )

        self._queue_feedback(feedback)
        return feedback

    def _queue_feedback(self, feedback: Feedback) -> None:
        """Queue feedback for processing.

        Args:
            feedback: Feedback to queue
        """
        if len(self._pending_feedback) >= self.config.queue_size:
            logger.warning("Feedback queue full, dropping oldest item")
            self._pending_feedback.pop(0)

        self._pending_feedback.append(feedback)
        logger.debug(f"Queued feedback: {feedback.feedback_id}")

        # Check if we should auto-process
        if len(self._pending_feedback) >= self.config.auto_process_threshold:
            self._trigger_processing()

    def _trigger_processing(self) -> None:
        """Trigger feedback processing (async would be better in production)."""
        logger.info(f"Triggering feedback processing for {len(self._pending_feedback)} items")
        # In production, this would enqueue to a background worker
        # For now, just mark as needing processing

    def get_pending_feedback(self) -> list[Feedback]:
        """Get all pending feedback.

        Returns:
            List of pending feedback items
        """
        return self._pending_feedback.copy()

    def mark_processed(self, feedback_ids: list[str]) -> int:
        """Mark feedback items as processed.

        Args:
            feedback_ids: IDs of feedback to mark processed

        Returns:
            Number of items marked
        """
        count = 0
        for fb in self._pending_feedback:
            if fb.feedback_id in feedback_ids:
                fb.processed = True
                count += 1

        # Remove processed items
        self._pending_feedback = [
            fb for fb in self._pending_feedback if not fb.processed
        ]

        return count

    def get_feedback_by_session(self, session_id: str) -> list[Feedback]:
        """Get all feedback for a session.

        Args:
            session_id: Session identifier

        Returns:
            List of feedback for the session
        """
        return [fb for fb in self._pending_feedback if fb.session_id == session_id]

    def get_feedback_by_template(self, prompt_template_id: str) -> list[Feedback]:
        """Get all feedback for a prompt template.

        Args:
            prompt_template_id: Prompt template identifier

        Returns:
            List of feedback for the template
        """
        return [
            fb for fb in self._pending_feedback
            if fb.prompt_template_id == prompt_template_id
        ]
