"""Feedback collection service for chat agents."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

from shared.feedback.collection.collector import (FeedbackCollector,
                                                  FeedbackConfig)
from shared.feedback.collection.models import Feedback, FeedbackType


class FeedbackServiceConfig(BaseModel):
    """Configuration for feedback storage."""

    enabled: bool = Field(default=True)
    storage_path: str = Field(
        default="data/feedback/feedback.json",
        description="Path for feedback storage file",
    )


class FileFeedbackStore:
    """Simple JSON file-based feedback store."""

    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load_payload(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"items": [], "updated_at": None}
        with open(self.path) as f:
            payload = json.load(f)
        if isinstance(payload, list):
            return {"items": payload, "updated_at": None}
        return payload

    def list_feedback(self) -> list[Feedback]:
        payload = self._load_payload()
        items = payload.get("items", [])
        return [Feedback(**item) for item in items]

    def append(self, feedback: Feedback) -> None:
        payload = self._load_payload()
        payload.setdefault("items", [])
        payload["items"].append(feedback.model_dump())
        payload["updated_at"] = datetime.utcnow().isoformat()
        with open(self.path, "w") as f:
            json.dump(payload, f, indent=2, default=str)


class FeedbackService:
    """Service wrapper for feedback collection and storage."""

    def __init__(
        self,
        config: FeedbackServiceConfig | None = None,
        collector: FeedbackCollector | None = None,
    ):
        self.config = config or FeedbackServiceConfig()
        self.collector = collector or FeedbackCollector(config=FeedbackConfig())
        self.store = FileFeedbackStore(self.config.storage_path)
        self.enabled = self.config.enabled

    def collect_rating(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        stars: int,
        tags: list[str] | None = None,
        comment: str | None = None,
        prompt_template_id: str | None = None,
        user_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> Feedback:
        feedback = self.collector.collect_rating(
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            stars=stars,
            tags=tags,
            comment=comment,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
        )
        if context:
            feedback.context.update(context)
        self.store.append(feedback)
        return feedback

    def collect_correction(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        original_suggestion: str,
        user_correction: str,
        field_path: str | None = None,
        prompt_template_id: str | None = None,
        user_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> Feedback:
        feedback = self.collector.collect_correction(
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            original_suggestion=original_suggestion,
            user_correction=user_correction,
            field_path=field_path,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
            context=context,
        )
        self.store.append(feedback)
        return feedback

    def collect_rejection(
        self,
        session_id: str,
        task_id: str,
        agent_id: str,
        reason: str | None = None,
        alternative_action: str | None = None,
        prompt_template_id: str | None = None,
        user_id: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> Feedback:
        feedback = self.collector.collect_rejection(
            session_id=session_id,
            task_id=task_id,
            agent_id=agent_id,
            reason=reason,
            alternative_action=alternative_action,
            prompt_template_id=prompt_template_id,
            user_id=user_id,
            task_context=context,
        )
        self.store.append(feedback)
        return feedback

    def get_summary(self) -> dict[str, Any]:
        feedback_items = self.store.list_feedback()
        total = len(feedback_items)
        if not feedback_items:
            return {
                "total": 0,
                "ratings_avg": 0.0,
                "correction_rate": 0.0,
                "rejection_rate": 0.0,
            }

        ratings = [fb.rating.stars for fb in feedback_items if fb.rating]
        corrections = [fb for fb in feedback_items if fb.feedback_type == FeedbackType.CORRECTION]
        rejections = [fb for fb in feedback_items if fb.feedback_type == FeedbackType.REJECTION]

        return {
            "total": total,
            "ratings_avg": (sum(ratings) / len(ratings)) if ratings else 0.0,
            "correction_rate": len(corrections) / total,
            "rejection_rate": len(rejections) / total,
        }
