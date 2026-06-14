from services.isdp.chat.services.feedback_service import (
    FeedbackService, FeedbackServiceConfig)
from shared.feedback.optimization.aggregator import (AggregationConfig,
                                                     FeedbackAggregator)


def test_full_feedback_loop(tmp_path):
    storage_path = tmp_path / "feedback.json"
    service = FeedbackService(config=FeedbackServiceConfig(storage_path=str(storage_path)))

    service.collect_rating(
        session_id="session-1",
        task_id="task-1",
        agent_id="agent-1",
        stars=4,
        tags=["helpful"],
        comment="Good response",
        context={"task_type": "diagnosis"},
    )
    service.collect_correction(
        session_id="session-1",
        task_id="task-1",
        agent_id="agent-1",
        original_suggestion="Open breaker A",
        user_correction="Open breaker B",
        context={"task_type": "diagnosis"},
    )
    service.collect_rejection(
        session_id="session-1",
        task_id="task-1",
        agent_id="agent-1",
        reason="Unsafe sequence",
        context={"task_type": "diagnosis"},
    )

    feedback_items = service.store.list_feedback()
    aggregator = FeedbackAggregator(config=AggregationConfig(min_samples=1, time_window_days=30))
    result = aggregator.aggregate(feedback_items)

    assert result.total_feedback_count >= 3
    assert result.template_metrics or result.recommendations
