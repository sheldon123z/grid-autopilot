import pytest
from datetime import datetime, timedelta

from services.isdp.chat.executions.config import ExecutionConfig
from services.isdp.chat.executions.models import ExecutionSource, ExecutionSummary
from services.isdp.chat.executions.store import ExecutionLimitError, InMemoryExecutionStore


def build_summary(
    execution_id: str,
    status: str,
    user_id: str = "user-1",
    session_id: str = "session-1",
    timestamp: str | None = None,
    completed_at: str | None = None,
) -> ExecutionSummary:
    now = timestamp or datetime.now().isoformat()
    return ExecutionSummary(
        execution_id=execution_id,
        session_id=session_id,
        user_id=user_id,
        source=ExecutionSource.CHAT_AGENT,
        source_ref=session_id,
        title="Test Execution",
        status=status,
        created_at=now,
        updated_at=now,
        completed_at=completed_at,
    )


def test_execution_limits_enforced():
    config = ExecutionConfig(
        retention_hours=24,
        event_buffer_size=50,
        max_concurrent_per_user=1,
        max_concurrent_per_session=1,
        cleanup_interval_seconds=60,
    )
    store = InMemoryExecutionStore(config)
    summary = build_summary("exec-1", status="running")
    store.create(summary)

    with pytest.raises(ExecutionLimitError):
        store.ensure_can_start("user-1", "session-1")


def test_execution_retention_cleanup():
    config = ExecutionConfig(
        retention_hours=1,
        event_buffer_size=50,
        max_concurrent_per_user=5,
        max_concurrent_per_session=5,
        cleanup_interval_seconds=60,
    )
    store = InMemoryExecutionStore(config)

    expired_time = (datetime.now() - timedelta(hours=2)).isoformat()
    summary = build_summary(
        "exec-expired",
        status="completed",
        timestamp=expired_time,
        completed_at=expired_time,
    )
    store.create(summary)

    results = store.list()
    assert results == []


def test_event_replay_returns_cursor():
    config = ExecutionConfig(
        retention_hours=24,
        event_buffer_size=3,
        max_concurrent_per_user=5,
        max_concurrent_per_session=5,
        cleanup_interval_seconds=60,
    )
    store = InMemoryExecutionStore(config)
    summary = build_summary("exec-events", status="running")
    store.create(summary)

    store.append_event("exec-events", "status", datetime.now().isoformat(), {"status": "routing"})
    store.append_event("exec-events", "status", datetime.now().isoformat(), {"status": "planning"})
    store.append_event("exec-events", "status", datetime.now().isoformat(), {"status": "executing"})

    events, cursor = store.get_events("exec-events", after_cursor=1)
    assert len(events) == 2
    assert cursor == events[-1].cursor
