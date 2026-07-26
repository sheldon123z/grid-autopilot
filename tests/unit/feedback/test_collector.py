"""Unit tests for feedback collector."""

import pytest

from shared.feedback.collection.collector import (FeedbackCollector,
                                                  FeedbackConfig)
from shared.feedback.collection.models import Feedback, FeedbackType


class TestFeedbackCollector:
    """Tests for FeedbackCollector."""

    @pytest.fixture
    def collector(self):
        """Create a feedback collector."""
        return FeedbackCollector()

    def test_collect_rating(self, collector):
        """Test collecting star rating feedback."""
        feedback = collector.collect_rating(
            session_id="session-1",
            task_id="task-1",
            agent_id="agent-1",
            stars=4,
            tags=["helpful"],
            comment="Good response",
        )

        assert feedback.feedback_type == FeedbackType.RATING
        assert feedback.rating is not None
        assert feedback.rating.stars == 4
        assert len(feedback.rating.tags) == 1

    def test_collect_correction(self, collector):
        """Test collecting correction feedback."""
        feedback = collector.collect_correction(
            session_id="session-1",
            task_id="task-1",
            agent_id="agent-1",
            original_suggestion="Open breaker CB1",
            user_correction="Open breaker CB2",
        )

        assert feedback.feedback_type == FeedbackType.CORRECTION
        assert feedback.correction is not None
        assert "CB1" in feedback.correction.original_suggestion
        assert "CB2" in feedback.correction.user_correction

    def test_collect_rejection(self, collector):
        """Test collecting rejection feedback."""
        feedback = collector.collect_rejection(
            session_id="session-1",
            task_id="task-1",
            agent_id="agent-1",
            reason="Incorrect diagnosis",
            alternative_action="Manual inspection required",
        )

        assert feedback.feedback_type == FeedbackType.REJECTION
        assert feedback.rejection is not None
        assert "Incorrect" in feedback.rejection.reason

    def test_collect_implicit_signal(self, collector):
        """Test collecting implicit success signal."""
        feedback = collector.collect_implicit_signal(
            session_id="session-1",
            task_id="task-1",
            agent_id="agent-1",
            task_completed=True,
            followed_guidance=True,
            duration_seconds=120.0,
        )

        assert feedback.feedback_type == FeedbackType.IMPLICIT_SUCCESS
        assert feedback.implicit_signal is not None
        assert feedback.implicit_signal.task_completed is True

    def test_implicit_signals_disabled(self):
        """Test that implicit signals can be disabled."""
        config = FeedbackConfig(enable_implicit_signals=False)
        collector = FeedbackCollector(config=config)

        feedback = collector.collect_implicit_signal(
            session_id="session-1",
            task_id="task-1",
            agent_id="agent-1",
            task_completed=True,
        )

        assert feedback is None

    def test_pending_feedback(self, collector):
        """Test getting pending feedback."""
        collector.collect_rating(
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            stars=5,
        )
        collector.collect_rating(
            session_id="s2",
            task_id="t2",
            agent_id="a1",
            stars=3,
        )

        pending = collector.get_pending_feedback()
        assert len(pending) == 2

    def test_mark_processed(self, collector):
        """Test marking feedback as processed."""
        fb1 = collector.collect_rating(
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            stars=5,
        )
        collector.collect_rating(
            session_id="s2",
            task_id="t2",
            agent_id="a1",
            stars=3,
        )

        count = collector.mark_processed([fb1.feedback_id])
        assert count == 1

        pending = collector.get_pending_feedback()
        assert len(pending) == 1

    def test_feedback_by_session(self, collector):
        """Test getting feedback by session."""
        collector.collect_rating(
            session_id="session-A",
            task_id="t1",
            agent_id="a1",
            stars=5,
        )
        collector.collect_rating(
            session_id="session-B",
            task_id="t2",
            agent_id="a1",
            stars=3,
        )

        session_a = collector.get_feedback_by_session("session-A")
        assert len(session_a) == 1
        assert session_a[0].session_id == "session-A"


class TestFeedbackModel:
    """Tests for Feedback model."""

    def test_normalized_score_rating(self):
        """Test normalized score for rating feedback."""
        from shared.feedback.collection.models import Rating

        fb = Feedback(
            feedback_id="test",
            feedback_type=FeedbackType.RATING,
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            rating=Rating(stars=5),
        )

        score = fb.get_normalized_score()
        assert score == 1.0

        fb.rating = Rating(stars=1)
        score = fb.get_normalized_score()
        assert score == 0.0

    def test_normalized_score_correction(self):
        """Test normalized score for correction feedback."""
        from shared.feedback.collection.models import Correction

        fb = Feedback(
            feedback_id="test",
            feedback_type=FeedbackType.CORRECTION,
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            correction=Correction(
                original_suggestion="A",
                user_correction="B",
            ),
        )

        score = fb.get_normalized_score()
        assert score == 0.3  # Corrections indicate issues

    def test_normalized_score_rejection(self):
        """Test normalized score for rejection feedback."""
        from shared.feedback.collection.models import Rejection

        fb = Feedback(
            feedback_id="test",
            feedback_type=FeedbackType.REJECTION,
            session_id="s1",
            task_id="t1",
            agent_id="a1",
            rejection=Rejection(),
        )

        score = fb.get_normalized_score()
        assert score == 0.0  # Rejections are major issues
