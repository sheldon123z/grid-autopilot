# -*- coding: utf-8 -*-
"""
WebSocket Notification Integration Tests

Tests cover:
- Multi-user broadcast isolation: messages only reach intended user
- Subscription filtering: specific IDs vs subscribe-all behavior
- Connection limit behavior: eviction, edge cases, concurrent add/remove
- Reconnection recovery: state cleanup, subscription reset on reconnect
- Notification processing: PostgreSQL NOTIFY → broadcast pipeline
- Heartbeat: success/failure flows
- Callback error isolation
"""

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from chat.services.notification_manager import ConnectionInfo, NotificationManager


# ============================================================================
# Helpers
# ============================================================================


def _make_ws(**overrides):
    """Create a mock WebSocket with configurable behavior."""
    ws = AsyncMock()
    ws.send_json = AsyncMock()
    ws.close = AsyncMock()
    for k, v in overrides.items():
        setattr(ws, k, v)
    return ws


def _make_manager(pool=None, max_connections=5, channel="execution_updates"):
    """Create a NotificationManager with mock pool."""
    if pool is None:
        pool = AsyncMock()
    return NotificationManager(pool, max_connections_per_user=max_connections, channel=channel)


# ============================================================================
# Multi-User Broadcast Isolation
# ============================================================================


class TestMultiUserBroadcastIsolation:
    """Verify that broadcasts to one user never leak to another user."""

    @pytest.mark.asyncio
    async def test_broadcast_isolated_between_users(self):
        """Broadcast to user-A must not reach user-B."""
        manager = _make_manager()
        ws_a = _make_ws()
        ws_b = _make_ws()

        await manager.add_connection("user-a", ws_a)
        await manager.add_connection("user-b", ws_b)

        msg = {"type": "execution_update", "payload": {"status": "running"}}
        sent = await manager.broadcast_to_user("user-a", msg)

        assert sent == 1
        ws_a.send_json.assert_called_once_with(msg)
        ws_b.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_broadcast_to_multiple_users_independently(self):
        """Each user receives only their own broadcast."""
        manager = _make_manager()
        ws_a = _make_ws()
        ws_b = _make_ws()
        ws_c = _make_ws()

        await manager.add_connection("user-a", ws_a)
        await manager.add_connection("user-b", ws_b)
        await manager.add_connection("user-c", ws_c)

        msg_a = {"type": "update", "data": "for-a"}
        msg_b = {"type": "update", "data": "for-b"}

        await manager.broadcast_to_user("user-a", msg_a)
        await manager.broadcast_to_user("user-b", msg_b)

        ws_a.send_json.assert_called_once_with(msg_a)
        ws_b.send_json.assert_called_once_with(msg_b)
        ws_c.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_broadcast_execution_update_isolated(self):
        """broadcast_execution_update delivers only to the target user."""
        manager = _make_manager()
        ws_target = _make_ws()
        ws_other = _make_ws()

        await manager.add_connection("target", ws_target)
        await manager.add_connection("other", ws_other)

        sent = await manager.broadcast_execution_update(
            user_id="target",
            execution_id="exec-1",
            status="running",
            progress=30.0,
        )

        assert sent == 1
        ws_target.send_json.assert_called_once()
        ws_other.send_json.assert_not_called()

        payload = ws_target.send_json.call_args[0][0]
        assert payload["type"] == "execution_update"
        assert payload["payload"]["execution_id"] == "exec-1"

    @pytest.mark.asyncio
    async def test_user_removal_does_not_affect_others(self):
        """Removing all of user-A's connections leaves user-B intact."""
        manager = _make_manager()
        ws_a = _make_ws()
        ws_b = _make_ws()

        await manager.add_connection("user-a", ws_a)
        await manager.add_connection("user-b", ws_b)

        await manager.remove_connection("user-a", ws_a)

        assert manager.get_connection_count("user-a") == 0
        assert manager.get_connection_count("user-b") == 1

        msg = {"type": "test"}
        sent_a = await manager.broadcast_to_user("user-a", msg)
        sent_b = await manager.broadcast_to_user("user-b", msg)

        assert sent_a == 0
        assert sent_b == 1

    @pytest.mark.asyncio
    async def test_broadcast_with_many_users(self):
        """Broadcasting to one user in a pool of many users."""
        manager = _make_manager()
        user_ws = {}

        for i in range(10):
            uid = f"user-{i}"
            ws = _make_ws()
            await manager.add_connection(uid, ws)
            user_ws[uid] = ws

        msg = {"type": "targeted"}
        sent = await manager.broadcast_to_user("user-5", msg)

        assert sent == 1
        user_ws["user-5"].send_json.assert_called_once_with(msg)
        for uid, ws in user_ws.items():
            if uid != "user-5":
                ws.send_json.assert_not_called()


# ============================================================================
# Subscription Filtering
# ============================================================================


class TestSubscriptionFiltering:
    """Advanced subscription filter scenarios."""

    @pytest.mark.asyncio
    async def test_subscribe_all_receives_any_execution(self):
        """Default subscribe_all connections receive all execution updates."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        for exec_id in ["exec-1", "exec-2", "exec-3"]:
            msg = {"type": "update", "exec": exec_id}
            await manager.broadcast_to_user("user-1", msg, execution_id=exec_id)

        assert ws.send_json.call_count == 3

    @pytest.mark.asyncio
    async def test_specific_subscription_filters_correctly(self):
        """Connection subscribed to exec-1 only receives exec-1."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)
        await manager.update_subscription("user-1", ws, execution_ids=["exec-1"])

        await manager.broadcast_to_user(
            "user-1", {"type": "yes"}, execution_id="exec-1"
        )
        await manager.broadcast_to_user(
            "user-1", {"type": "no"}, execution_id="exec-2"
        )

        assert ws.send_json.call_count == 1
        assert ws.send_json.call_args[0][0]["type"] == "yes"

    @pytest.mark.asyncio
    async def test_mixed_subscription_connections(self):
        """User with both subscribe-all and specific connections."""
        manager = _make_manager()
        ws_all = _make_ws()
        ws_exec1 = _make_ws()
        ws_exec2 = _make_ws()

        await manager.add_connection("user-1", ws_all)
        await manager.add_connection("user-1", ws_exec1)
        await manager.add_connection("user-1", ws_exec2)

        await manager.update_subscription(
            "user-1", ws_exec1, execution_ids=["exec-1"]
        )
        await manager.update_subscription(
            "user-1", ws_exec2, execution_ids=["exec-2"]
        )

        # Broadcast for exec-1: ws_all + ws_exec1 receive, ws_exec2 doesn't
        sent = await manager.broadcast_to_user(
            "user-1", {"type": "for-exec-1"}, execution_id="exec-1"
        )
        assert sent == 2
        ws_all.send_json.assert_called_once()
        ws_exec1.send_json.assert_called_once()
        ws_exec2.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_subscription_update_replaces_previous(self):
        """Updating subscription replaces the old filter."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        # First subscribe to exec-1
        await manager.update_subscription("user-1", ws, execution_ids=["exec-1"])
        # Then change to exec-2
        await manager.update_subscription("user-1", ws, execution_ids=["exec-2"])

        # exec-1 should not be received
        await manager.broadcast_to_user(
            "user-1", {"type": "x"}, execution_id="exec-1"
        )
        assert ws.send_json.call_count == 0

        # exec-2 should be received
        await manager.broadcast_to_user(
            "user-1", {"type": "y"}, execution_id="exec-2"
        )
        assert ws.send_json.call_count == 1

    @pytest.mark.asyncio
    async def test_unsubscribe_reverts_to_all(self):
        """Setting execution_ids=None reverts to subscribe_all."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        # Subscribe to specific
        await manager.update_subscription("user-1", ws, execution_ids=["exec-1"])
        # Revert to all
        await manager.update_subscription("user-1", ws, execution_ids=None)

        # Should receive any execution
        sent = await manager.broadcast_to_user(
            "user-1", {"type": "any"}, execution_id="exec-999"
        )
        assert sent == 1

    @pytest.mark.asyncio
    async def test_broadcast_without_execution_id_ignores_filter(self):
        """Broadcast without execution_id sends to all, regardless of subscription."""
        manager = _make_manager()
        ws_specific = _make_ws()
        ws_all = _make_ws()

        await manager.add_connection("user-1", ws_specific)
        await manager.add_connection("user-1", ws_all)

        await manager.update_subscription(
            "user-1", ws_specific, execution_ids=["exec-1"]
        )

        # No execution_id → no filter applied
        msg = {"type": "system"}
        sent = await manager.broadcast_to_user("user-1", msg)
        assert sent == 2

    @pytest.mark.asyncio
    async def test_update_subscription_nonexistent_user(self):
        """Updating subscription for non-existent user is no-op."""
        manager = _make_manager()
        ws = _make_ws()

        # Should not raise
        await manager.update_subscription("ghost", ws, execution_ids=["exec-1"])

    @pytest.mark.asyncio
    async def test_multi_id_subscription(self):
        """Connection subscribed to multiple execution IDs."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)
        await manager.update_subscription(
            "user-1", ws, execution_ids=["exec-1", "exec-2", "exec-3"]
        )

        # exec-2 is in the list
        sent = await manager.broadcast_to_user(
            "user-1", {"type": "yes"}, execution_id="exec-2"
        )
        assert sent == 1

        # exec-99 is not in the list
        ws.send_json.reset_mock()
        sent = await manager.broadcast_to_user(
            "user-1", {"type": "no"}, execution_id="exec-99"
        )
        assert sent == 0


# ============================================================================
# Connection Limit Behavior
# ============================================================================


class TestConnectionLimitBehavior:
    """Edge cases and detailed behavior of connection limits."""

    @pytest.mark.asyncio
    async def test_limit_of_one_evicts_immediately(self):
        """With max=1, each new connection evicts the previous one."""
        manager = _make_manager(max_connections=1)
        ws1 = _make_ws()
        ws2 = _make_ws()
        ws3 = _make_ws()

        await manager.add_connection("user-1", ws1)
        await manager.add_connection("user-1", ws2)
        await manager.add_connection("user-1", ws3)

        assert manager.get_connection_count("user-1") == 1
        ws1.close.assert_called_once()
        ws2.close.assert_called_once()
        ws3.close.assert_not_called()

    @pytest.mark.asyncio
    async def test_limit_per_user_not_global(self):
        """Connection limit applies per user, not globally."""
        manager = _make_manager(max_connections=2)

        # User-A fills their limit
        ws_a1 = _make_ws()
        ws_a2 = _make_ws()
        await manager.add_connection("user-a", ws_a1)
        await asyncio.sleep(0.01)
        await manager.add_connection("user-a", ws_a2)

        # User-B can still connect
        ws_b1 = _make_ws()
        ws_b2 = _make_ws()
        await manager.add_connection("user-b", ws_b1)
        await manager.add_connection("user-b", ws_b2)

        assert manager.get_connection_count("user-a") == 2
        assert manager.get_connection_count("user-b") == 2
        assert manager.get_connection_count() == 4

    @pytest.mark.asyncio
    async def test_evicted_connection_receives_close_code(self):
        """Evicted connection gets code=4002 and reason."""
        manager = _make_manager(max_connections=1)
        ws_old = _make_ws()
        ws_new = _make_ws()

        await manager.add_connection("user-1", ws_old)
        await manager.add_connection("user-1", ws_new)

        ws_old.close.assert_called_once_with(
            code=4002, reason="Connection limit reached"
        )

    @pytest.mark.asyncio
    async def test_close_failure_during_eviction_handled(self):
        """If closing evicted connection fails, new connection still added."""
        manager = _make_manager(max_connections=1)
        ws_old = _make_ws()
        ws_old.close = AsyncMock(side_effect=Exception("Already closed"))
        ws_new = _make_ws()

        await manager.add_connection("user-1", ws_old)
        await manager.add_connection("user-1", ws_new)

        # New connection should still be added
        assert manager.get_connection_count("user-1") == 1

    @pytest.mark.asyncio
    async def test_remove_then_add_stays_within_limit(self):
        """Removing a connection frees a slot for a new one."""
        manager = _make_manager(max_connections=2)
        ws1 = _make_ws()
        ws2 = _make_ws()
        ws3 = _make_ws()

        await manager.add_connection("user-1", ws1)
        await asyncio.sleep(0.01)
        await manager.add_connection("user-1", ws2)

        # At limit now. Remove ws1, then add ws3
        await manager.remove_connection("user-1", ws1)
        await manager.add_connection("user-1", ws3)

        assert manager.get_connection_count("user-1") == 2
        # Neither ws2 nor ws3 should have been evicted
        ws2.close.assert_not_called()
        ws3.close.assert_not_called()

    @pytest.mark.asyncio
    async def test_total_connection_count_across_users(self):
        """get_connection_count() without user_id returns total."""
        manager = _make_manager()

        await manager.add_connection("u1", _make_ws())
        await manager.add_connection("u2", _make_ws())
        await manager.add_connection("u2", _make_ws())
        await manager.add_connection("u3", _make_ws())

        assert manager.get_connection_count() == 4
        assert manager.get_connection_count("u1") == 1
        assert manager.get_connection_count("u2") == 2
        assert manager.get_connection_count("u3") == 1


# ============================================================================
# Reconnection Recovery
# ============================================================================


class TestReconnectionRecovery:
    """Test behavior when clients disconnect and reconnect."""

    @pytest.mark.asyncio
    async def test_reconnect_after_disconnect(self):
        """User can reconnect after a clean disconnect."""
        manager = _make_manager()
        ws1 = _make_ws()

        await manager.add_connection("user-1", ws1)
        await manager.remove_connection("user-1", ws1)

        assert manager.get_connection_count("user-1") == 0

        ws2 = _make_ws()
        await manager.add_connection("user-1", ws2)

        assert manager.get_connection_count("user-1") == 1

        # Verify new connection receives broadcasts
        msg = {"type": "hello"}
        sent = await manager.broadcast_to_user("user-1", msg)
        assert sent == 1
        ws2.send_json.assert_called_once_with(msg)

    @pytest.mark.asyncio
    async def test_reconnect_gets_fresh_subscribe_all(self):
        """New connection after reconnect defaults to subscribe_all."""
        manager = _make_manager()
        ws1 = _make_ws()

        conn1 = await manager.add_connection("user-1", ws1)
        # Set specific subscription
        await manager.update_subscription("user-1", ws1, execution_ids=["exec-1"])
        # Disconnect
        await manager.remove_connection("user-1", ws1)

        # Reconnect
        ws2 = _make_ws()
        conn2 = await manager.add_connection("user-1", ws2)

        # New connection should be subscribe_all
        assert conn2.subscribe_all is True
        assert len(conn2.subscriptions) == 0

    @pytest.mark.asyncio
    async def test_failed_send_removes_connection_allows_reconnect(self):
        """Failed broadcast removes bad connection; user can reconnect."""
        manager = _make_manager()
        ws_bad = _make_ws()
        ws_bad.send_json = AsyncMock(side_effect=Exception("Connection reset"))

        await manager.add_connection("user-1", ws_bad)

        # Broadcast triggers failure and cleanup
        msg = {"type": "test"}
        sent = await manager.broadcast_to_user("user-1", msg)
        assert sent == 0
        assert manager.get_connection_count("user-1") == 0

        # Reconnect with new connection
        ws_good = _make_ws()
        await manager.add_connection("user-1", ws_good)
        sent = await manager.broadcast_to_user("user-1", msg)
        assert sent == 1

    @pytest.mark.asyncio
    async def test_partial_failure_keeps_good_connections(self):
        """One bad connection doesn't affect other good connections."""
        manager = _make_manager()
        ws_good = _make_ws()
        ws_bad = _make_ws()
        ws_bad.send_json = AsyncMock(side_effect=Exception("Broken pipe"))

        await manager.add_connection("user-1", ws_good)
        await manager.add_connection("user-1", ws_bad)

        msg = {"type": "test"}
        sent = await manager.broadcast_to_user("user-1", msg)

        assert sent == 1
        assert manager.get_connection_count("user-1") == 1
        ws_good.send_json.assert_called_once_with(msg)

    @pytest.mark.asyncio
    async def test_remove_nonexistent_ws_from_existing_user(self):
        """Removing a WebSocket that isn't registered is a no-op."""
        manager = _make_manager()
        ws_real = _make_ws()
        ws_ghost = _make_ws()

        await manager.add_connection("user-1", ws_real)
        await manager.remove_connection("user-1", ws_ghost)

        # Real connection still there
        assert manager.get_connection_count("user-1") == 1


# ============================================================================
# Notification Processing Pipeline
# ============================================================================


class TestNotificationProcessingPipeline:
    """Test the full PostgreSQL NOTIFY → broadcast pipeline."""

    @pytest.mark.asyncio
    async def test_process_notification_full_pipeline(self):
        """Notification with all fields reaches the user."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-42", ws)

        await manager._process_notification({
            "user_id": "user-42",
            "execution_id": "exec-100",
            "status": "running",
            "progress": 75.0,
            "title": "Data Analysis",
            "step_title": "Processing records",
        })

        ws.send_json.assert_called_once()
        payload = ws.send_json.call_args[0][0]
        assert payload["type"] == "execution_update"
        assert payload["payload"]["execution_id"] == "exec-100"
        assert payload["payload"]["progress"] == 75.0
        assert payload["payload"]["title"] == "Data Analysis"
        assert "timestamp" in payload

    @pytest.mark.asyncio
    async def test_process_notification_completed_with_timestamp(self):
        """Completed notification uses execution_complete type."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        completed_at = datetime.now().isoformat()
        await manager._process_notification({
            "user_id": "user-1",
            "execution_id": "exec-done",
            "status": "completed",
            "completed_at": completed_at,
        })

        payload = ws.send_json.call_args[0][0]
        assert payload["type"] == "execution_complete"
        assert payload["payload"]["completed_at"] == completed_at

    @pytest.mark.asyncio
    async def test_process_notification_missing_user_id(self):
        """Notification without user_id is silently ignored."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        # No user_id → should not broadcast
        await manager._process_notification({
            "execution_id": "exec-1",
            "status": "running",
        })

        ws.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_notification_missing_execution_id(self):
        """Notification without execution_id is skipped."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        await manager._process_notification({
            "user_id": "user-1",
            "status": "running",
        })

        ws.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_notification_to_disconnected_user(self):
        """Notification for user with no connections is silently handled."""
        manager = _make_manager()

        # No error expected
        await manager._process_notification({
            "user_id": "offline-user",
            "execution_id": "exec-1",
            "status": "running",
        })

    @pytest.mark.asyncio
    async def test_notification_triggers_callbacks(self):
        """External callbacks are invoked by process_notification."""
        manager = _make_manager()
        callback = AsyncMock()
        manager.add_notification_callback(callback)

        data = {
            "user_id": "user-1",
            "execution_id": "exec-1",
            "status": "running",
        }
        await manager._process_notification(data)

        callback.assert_called_once_with(data)

    @pytest.mark.asyncio
    async def test_callback_failure_does_not_break_broadcast(self):
        """A failing callback doesn't prevent broadcast to user."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        failing_cb = AsyncMock(side_effect=RuntimeError("boom"))
        good_cb = AsyncMock()
        manager.add_notification_callback(failing_cb)
        manager.add_notification_callback(good_cb)

        data = {
            "user_id": "user-1",
            "execution_id": "exec-1",
            "status": "running",
        }
        await manager._process_notification(data)

        # Broadcast should have happened before callbacks
        ws.send_json.assert_called_once()
        # Both callbacks called (failing one doesn't stop good one)
        failing_cb.assert_called_once()
        good_cb.assert_called_once()

    def test_handle_notification_valid_json(self):
        """_handle_notification parses JSON and creates a task."""
        manager = _make_manager()

        with patch("asyncio.create_task") as mock_task:
            manager._handle_notification(
                connection=MagicMock(),
                pid=1234,
                channel="execution_updates",
                payload='{"user_id": "u1", "execution_id": "e1", "status": "ok"}',
            )
            mock_task.assert_called_once()

    def test_handle_notification_invalid_json_no_crash(self):
        """_handle_notification with bad JSON doesn't crash."""
        manager = _make_manager()

        # No exception expected
        manager._handle_notification(
            connection=MagicMock(),
            pid=1234,
            channel="execution_updates",
            payload="{invalid",
        )

    def test_on_notification_task_done_cancelled(self):
        """Cancelled task doesn't log errors."""
        manager = _make_manager()
        task = MagicMock()
        task.cancelled.return_value = True

        # Should not raise
        manager._on_notification_task_done(task)
        task.exception.assert_not_called()

    def test_on_notification_task_done_with_exception(self):
        """Failed task logs the exception."""
        manager = _make_manager()
        task = MagicMock()
        task.cancelled.return_value = False
        task.exception.return_value = RuntimeError("oops")

        # Should not raise (just logs)
        manager._on_notification_task_done(task)


# ============================================================================
# Heartbeat Tests
# ============================================================================


class TestHeartbeatBehavior:
    """Tests for heartbeat ping/pong mechanism."""

    @pytest.mark.asyncio
    async def test_heartbeat_success(self):
        """Successful heartbeat returns True."""
        manager = _make_manager()
        ws = _make_ws()

        result = await manager.send_heartbeat("user-1", ws)

        assert result is True
        ws.send_json.assert_called_once()
        msg = ws.send_json.call_args[0][0]
        assert msg["type"] == "ping"
        assert "timestamp" in msg

    @pytest.mark.asyncio
    async def test_heartbeat_failure_returns_false(self):
        """Failed heartbeat returns False."""
        manager = _make_manager()
        ws = _make_ws()
        ws.send_json = AsyncMock(side_effect=ConnectionError("gone"))

        result = await manager.send_heartbeat("user-1", ws)
        assert result is False


# ============================================================================
# Listen Loop Lifecycle
# ============================================================================


class TestListenLoopLifecycle:
    """Tests for start/stop listening lifecycle."""

    @pytest.mark.asyncio
    async def test_start_sets_running_flag(self):
        """start_listening sets _running=True and creates task."""
        pool = AsyncMock()
        pool.acquire = AsyncMock(return_value=AsyncMock())
        manager = _make_manager(pool=pool)

        await manager.start_listening()

        assert manager._running is True
        assert manager._listen_task is not None

        await manager.stop_listening()

    @pytest.mark.asyncio
    async def test_stop_clears_state(self):
        """stop_listening clears _running, _listen_task, _listen_connection."""
        pool = AsyncMock()
        pool.acquire = AsyncMock(return_value=AsyncMock())
        manager = _make_manager(pool=pool)

        await manager.start_listening()
        await manager.stop_listening()

        assert manager._running is False
        assert manager._listen_task is None
        assert manager._listen_connection is None

    @pytest.mark.asyncio
    async def test_double_start_idempotent(self):
        """Calling start_listening twice doesn't create a second task."""
        pool = AsyncMock()
        pool.acquire = AsyncMock(return_value=AsyncMock())
        manager = _make_manager(pool=pool)

        await manager.start_listening()
        task1 = manager._listen_task

        await manager.start_listening()  # Second call
        task2 = manager._listen_task

        assert task1 is task2

        await manager.stop_listening()

    @pytest.mark.asyncio
    async def test_stop_without_start_safe(self):
        """Calling stop_listening without start doesn't raise."""
        manager = _make_manager()
        await manager.stop_listening()  # No error


# ============================================================================
# Edge Cases
# ============================================================================


class TestEdgeCases:
    """Miscellaneous edge cases."""

    @pytest.mark.asyncio
    async def test_connection_count_empty(self):
        """Connection count is 0 for fresh manager."""
        manager = _make_manager()
        assert manager.get_connection_count() == 0
        assert manager.get_connection_count("any-user") == 0

    @pytest.mark.asyncio
    async def test_broadcast_empty_message(self):
        """Broadcasting an empty dict doesn't crash."""
        manager = _make_manager()
        ws = _make_ws()
        await manager.add_connection("user-1", ws)

        sent = await manager.broadcast_to_user("user-1", {})
        assert sent == 1
        ws.send_json.assert_called_once_with({})

    @pytest.mark.asyncio
    async def test_connection_info_hash_uniqueness(self):
        """Two ConnectionInfo objects have different hashes."""
        ws1 = _make_ws()
        ws2 = _make_ws()

        c1 = ConnectionInfo(websocket=ws1)
        c2 = ConnectionInfo(websocket=ws2)

        assert hash(c1) != hash(c2)
        assert c1 != c2

    @pytest.mark.asyncio
    async def test_connection_info_equality_is_identity(self):
        """ConnectionInfo equality is based on object identity."""
        ws = _make_ws()
        c1 = ConnectionInfo(websocket=ws)
        c2 = ConnectionInfo(websocket=ws)  # Same ws, different object

        assert c1 != c2
        assert c1 == c1

    @pytest.mark.asyncio
    async def test_add_remove_callback_idempotent(self):
        """Adding and removing the same callback is clean."""
        manager = _make_manager()
        cb = AsyncMock()

        manager.add_notification_callback(cb)
        manager.add_notification_callback(cb)  # Duplicate
        assert manager._notification_callbacks.count(cb) == 2

        manager.remove_notification_callback(cb)  # Removes first occurrence
        assert manager._notification_callbacks.count(cb) == 1

        manager.remove_notification_callback(cb)  # Removes second
        assert cb not in manager._notification_callbacks

    @pytest.mark.asyncio
    async def test_remove_nonexistent_callback_no_error(self):
        """Removing unregistered callback doesn't raise."""
        manager = _make_manager()
        manager.remove_notification_callback(AsyncMock())
