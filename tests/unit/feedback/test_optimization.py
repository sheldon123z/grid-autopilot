"""Unit tests for feedback optimization."""

import pytest

from shared.feedback.collection.models import (Feedback, FeedbackType, Rating,
                                               Rejection)
from shared.feedback.optimization.aggregator import (AggregationConfig,
                                                     AggregationResult,
                                                     FeedbackAggregator)
from shared.feedback.optimization.prompt_optimizer import (PromptOptimizer,
                                                           PromptStatus)


class TestFeedbackAggregator:
    """Tests for FeedbackAggregator."""

    @pytest.fixture
    def aggregator(self):
        """Create an aggregator with low sample requirement."""
        config = AggregationConfig(min_samples=5)
        return FeedbackAggregator(config=config)

    @pytest.fixture
    def sample_feedback(self):
        """Create sample feedback items."""
        items = []
        for i in range(10):
            items.append(
                Feedback(
                    feedback_id=f"fb_{i}",
                    feedback_type=FeedbackType.RATING,
                    session_id=f"s{i}",
                    task_id=f"t{i}",
                    agent_id="agent-1",
                    prompt_template_id="template-A",
                    rating=Rating(stars=4 if i % 2 == 0 else 3),
                )
            )
        return items

    def test_aggregate_with_sufficient_samples(self, aggregator, sample_feedback):
        """Test aggregation with sufficient samples."""
        result = aggregator.aggregate(sample_feedback)

        assert isinstance(result, AggregationResult)
        assert result.total_feedback_count == 10
        assert len(result.template_metrics) > 0

    def test_aggregate_insufficient_samples(self, aggregator):
        """Test aggregation with insufficient samples."""
        items = [
            Feedback(
                feedback_id="fb_1",
                feedback_type=FeedbackType.RATING,
                session_id="s1",
                task_id="t1",
                agent_id="a1",
                rating=Rating(stars=5),
            )
        ]

        result = aggregator.aggregate(items)
        assert "more samples" in result.recommendations[0]

    def test_identify_underperforming(self, aggregator):
        """Test identification of underperforming templates."""
        items = []
        # Create feedback that would result in low scores
        for i in range(10):
            if i < 7:
                # Create rejection feedback with actual rejection data
                items.append(
                    Feedback(
                        feedback_id=f"fb_{i}",
                        feedback_type=FeedbackType.REJECTION,
                        session_id=f"s{i}",
                        task_id=f"t{i}",
                        agent_id="agent-1",
                        prompt_template_id="bad-template",
                        rejection=Rejection(reason="Not useful"),
                    )
                )
            else:
                items.append(
                    Feedback(
                        feedback_id=f"fb_{i}",
                        feedback_type=FeedbackType.RATING,
                        session_id=f"s{i}",
                        task_id=f"t{i}",
                        agent_id="agent-1",
                        prompt_template_id="bad-template",
                        rating=Rating(stars=1),
                    )
                )

        result = aggregator.aggregate(items)
        # With high rejection rate, template should be underperforming
        assert any(m.rejection_rate > 0.5 for m in result.template_metrics)


class TestPromptOptimizer:
    """Tests for PromptOptimizer."""

    @pytest.fixture
    def optimizer(self):
        """Create a prompt optimizer."""
        return PromptOptimizer()

    def test_create_version(self, optimizer):
        """Test creating a prompt version."""
        version = optimizer.create_version(
            template_id="template-A",
            prompt_text="Original prompt text",
        )

        assert version.template_id == "template-A"
        assert version.version_number == 1
        assert version.status == PromptStatus.DRAFT

    def test_version_numbering(self, optimizer):
        """Test automatic version numbering."""
        v1 = optimizer.create_version(
            template_id="template-A",
            prompt_text="Version 1",
        )
        v2 = optimizer.create_version(
            template_id="template-A",
            prompt_text="Version 2",
            parent_version_id=v1.version_id,
        )

        assert v1.version_number == 1
        assert v2.version_number == 2

    def test_activate_version(self, optimizer):
        """Test activating a version."""
        v1 = optimizer.create_version(
            template_id="template-A",
            prompt_text="Version 1",
        )

        activated = optimizer.activate_version(v1.version_id)

        assert activated is not None
        assert activated.status == PromptStatus.ACTIVE
        assert activated.activated_at is not None

    def test_rollback_version(self, optimizer):
        """Test rolling back to previous version."""
        v1 = optimizer.create_version(
            template_id="template-A",
            prompt_text="Version 1",
        )
        optimizer.activate_version(v1.version_id)

        v2 = optimizer.create_version(
            template_id="template-A",
            prompt_text="Version 2",
        )
        optimizer.activate_version(v2.version_id)

        rolled_back = optimizer.rollback_version("template-A")

        assert rolled_back is not None
        assert rolled_back.version_id == v1.version_id
        assert rolled_back.status == PromptStatus.ACTIVE

    def test_get_version_history(self, optimizer):
        """Test getting version history."""
        optimizer.create_version("template-A", "V1")
        optimizer.create_version("template-A", "V2")
        optimizer.create_version("template-A", "V3")

        history = optimizer.get_version_history("template-A")

        assert len(history) == 3
        assert history[0].version_number < history[1].version_number

    def test_create_ab_test(self, optimizer):
        """Test creating an A/B test."""
        v1 = optimizer.create_version("template-A", "Control")
        optimizer.activate_version(v1.version_id)
        v2 = optimizer.create_version("template-A", "Variant")

        test = optimizer.create_ab_test(
            control_version_id=v1.version_id,
            variant_version_id=v2.version_id,
            traffic_split=0.5,
        )

        assert test.control_version_id == v1.version_id
        assert test.variant_version_id == v2.version_id
        assert test.traffic_split == 0.5

        # Variant should be in testing status
        v2_updated = None
        for versions in optimizer._versions.values():
            for v in versions:
                if v.version_id == v2.version_id:
                    v2_updated = v
                    break
        assert v2_updated.status == PromptStatus.TESTING
