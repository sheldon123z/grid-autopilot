"""Unit tests for NotificationManager.

Tests cover:
- Connection pool management (add, remove, get count)
- Broadcast to multiple connections
- Connection limit enforcement
- Subscription filtering
- PostgreSQL LISTEN/NOTIFY handling
"""

import asyncio
import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Any

import pytest

from chat.services.notification_manager import ConnectionInfo, NotificationManager


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def mock_pool():
    """Mock asyncpg connection pool."""
    pool = AsyncMock()
    return pool


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket."""
    ws = AsyncMock()
    ws.send_json = AsyncMock()
    ws.close = AsyncMock()
    return ws


def create_mock_websocket():
    """Factory function to create mock WebSocket instances."""
    ws = AsyncMock()
    ws.send_json = AsyncMock()
    ws.close = AsyncMock()
    return ws


# ============================================================================
# Connection Management Tests
# ============================================================================


class TestConnectionManagement:
    """Tests for WebSocket connection management."""

    @pytest.mark.asyncio
    async def test_add_connection(self, mock_pool, mock_websocket):
        """Test adding a connection for a user."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        conn_info = await manager.add_connection(user_id, mock_websocket)

        assert conn_info is not None
        assert conn_info.websocket is mock_websocket
        assert conn_info.subscribe_all is True
        assert manager.get_connection_count(user_id) == 1

    @pytest.mark.asyncio
    async def test_add_multiple_connections_same_user(self, mock_pool):
        """Test adding multiple connections for the same user."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()
        ws3 = create_mock_websocket()

        await manager.add_connection(user_id, ws1)
        await manager.add_connection(user_id, ws2)
        await manager.add_connection(user_id, ws3)

        assert manager.get_connection_count(user_id) == 3

    @pytest.mark.asyncio
    async def test_add_connections_different_users(self, mock_pool):
        """Test connections are tracked separately per user."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()

        await manager.add_connection("user-1", ws1)
        await manager.add_connection("user-2", ws2)

        assert manager.get_connection_count("user-1") == 1
        assert manager.get_connection_count("user-2") == 1
        assert manager.get_connection_count() == 2  # Total

    @pytest.mark.asyncio
    async def test_remove_connection(self, mock_pool, mock_websocket):
        """Test removing a connection."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        await manager.add_connection(user_id, mock_websocket)
        assert manager.get_connection_count(user_id) == 1

        await manager.remove_connection(user_id, mock_websocket)
        assert manager.get_connection_count(user_id) == 0

    @pytest.mark.asyncio
    async def test_remove_connection_cleans_up_user_entry(self, mock_pool):
        """Test removing last connection removes user entry."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)
        await manager.remove_connection(user_id, ws)

        # User entry should be cleaned up
        assert user_id not in manager._connections

    @pytest.mark.asyncio
    async def test_remove_nonexistent_connection(self, mock_pool):
        """Test removing a connection that doesn't exist."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        ws = create_mock_websocket()

        # Should not raise
        await manager.remove_connection("nonexistent-user", ws)


# ============================================================================
# Connection Limit Tests
# ============================================================================


class TestConnectionLimits:
    """Tests for connection limit enforcement."""

    @pytest.mark.asyncio
    async def test_connection_limit_enforced(self, mock_pool):
        """Test oldest connection is closed when limit exceeded."""
        manager = NotificationManager(mock_pool, max_connections_per_user=2)
        user_id = "user-1"

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()
        ws3 = create_mock_websocket()

        # Add first two connections
        await manager.add_connection(user_id, ws1)
        await asyncio.sleep(0.01)  # Ensure different timestamps
        await manager.add_connection(user_id, ws2)

        # Add third connection - should close ws1 (oldest)
        await manager.add_connection(user_id, ws3)

        # Oldest connection should have been closed
        ws1.close.assert_called_once()
        assert manager.get_connection_count(user_id) == 2

    @pytest.mark.asyncio
    async def test_connection_limit_close_with_reason(self, mock_pool):
        """Test closed connection receives proper close code and reason."""
        manager = NotificationManager(mock_pool, max_connections_per_user=1)
        user_id = "user-1"

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()

        await manager.add_connection(user_id, ws1)
        await manager.add_connection(user_id, ws2)

        ws1.close.assert_called_once_with(
            code=4002, reason="Connection limit reached"
        )


# ============================================================================
# Broadcast Tests
# ============================================================================


class TestBroadcasting:
    """Tests for message broadcasting."""

    @pytest.mark.asyncio
    async def test_broadcast_to_user(self, mock_pool):
        """Test broadcasting to all user connections."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()

        await manager.add_connection(user_id, ws1)
        await manager.add_connection(user_id, ws2)

        message = {"type": "test", "data": "hello"}
        sent_count = await manager.broadcast_to_user(user_id, message)

        assert sent_count == 2
        ws1.send_json.assert_called_once_with(message)
        ws2.send_json.assert_called_once_with(message)

    @pytest.mark.asyncio
    async def test_broadcast_to_nonexistent_user(self, mock_pool):
        """Test broadcasting to user with no connections."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)

        message = {"type": "test"}
        sent_count = await manager.broadcast_to_user("no-such-user", message)

        assert sent_count == 0

    @pytest.mark.asyncio
    async def test_broadcast_handles_send_failure(self, mock_pool):
        """Test failed sends are handled gracefully."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws1 = create_mock_websocket()
        ws2 = create_mock_websocket()
        ws2.send_json = AsyncMock(side_effect=Exception("Connection closed"))

        await manager.add_connection(user_id, ws1)
        await manager.add_connection(user_id, ws2)

        message = {"type": "test"}
        sent_count = await manager.broadcast_to_user(user_id, message)

        # Only ws1 succeeded
        assert sent_count == 1
        # Failed connection should be removed
        assert manager.get_connection_count(user_id) == 1

    @pytest.mark.asyncio
    async def test_broadcast_execution_update(self, mock_pool):
        """Test broadcasting execution update message."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)

        sent_count = await manager.broadcast_execution_update(
            user_id=user_id,
            execution_id="exec-123",
            status="running",
            progress=50.0,
            title="Test Task",
            step_title="Processing",
        )

        assert sent_count == 1

        # Verify message format
        call_args = ws.send_json.call_args[0][0]
        assert call_args["type"] == "execution_update"
        assert call_args["payload"]["execution_id"] == "exec-123"
        assert call_args["payload"]["status"] == "running"
        assert call_args["payload"]["progress"] == 50.0

    @pytest.mark.asyncio
    async def test_broadcast_execution_complete(self, mock_pool):
        """Test broadcasting execution complete message."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)

        completed_at = datetime.now(timezone.utc).isoformat()
        sent_count = await manager.broadcast_execution_update(
            user_id=user_id,
            execution_id="exec-123",
            status="completed",
            completed_at=completed_at,
        )

        assert sent_count == 1

        # Verify message type is execution_complete when completed_at is set
        call_args = ws.send_json.call_args[0][0]
        assert call_args["type"] == "execution_complete"
        assert call_args["payload"]["completed_at"] == completed_at


# ============================================================================
# Subscription Tests
# ============================================================================


class TestSubscriptionFiltering:
    """Tests for subscription-based filtering."""

    @pytest.mark.asyncio
    async def test_default_subscribe_all(self, mock_pool, mock_websocket):
        """Test new connections subscribe to all by default."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)

        conn_info = await manager.add_connection("user-1", mock_websocket)

        assert conn_info.subscribe_all is True
        assert len(conn_info.subscriptions) == 0

    @pytest.mark.asyncio
    async def test_update_subscription_specific_ids(self, mock_pool):
        """Test updating subscription to specific execution IDs."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)

        await manager.update_subscription(
            user_id, ws, execution_ids=["exec-1", "exec-2"]
        )

        # Check the connection info was updated
        user_conns = manager._connections.get(user_id, set())
        conn = next(iter(user_conns))
        assert conn.subscribe_all is False
        assert conn.subscriptions == {"exec-1", "exec-2"}

    @pytest.mark.asyncio
    async def test_update_subscription_to_all(self, mock_pool):
        """Test updating subscription back to all."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)

        # First set specific subscriptions
        await manager.update_subscription(
            user_id, ws, execution_ids=["exec-1"]
        )

        # Then update to all (None)
        await manager.update_subscription(user_id, ws, execution_ids=None)

        user_conns = manager._connections.get(user_id, set())
        conn = next(iter(user_conns))
        assert conn.subscribe_all is True
        assert len(conn.subscriptions) == 0

    @pytest.mark.asyncio
    async def test_broadcast_respects_subscription_filter(self, mock_pool):
        """Test broadcast only sends to subscribed connections."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws_all = create_mock_websocket()
        ws_specific = create_mock_websocket()

        await manager.add_connection(user_id, ws_all)
        await manager.add_connection(user_id, ws_specific)

        # Set ws_specific to only receive exec-2
        await manager.update_subscription(
            user_id, ws_specific, execution_ids=["exec-2"]
        )

        # Broadcast for exec-1
        message = {"type": "test"}
        sent_count = await manager.broadcast_to_user(
            user_id, message, execution_id="exec-1"
        )

        # Only ws_all should receive it
        assert sent_count == 1
        ws_all.send_json.assert_called_once()
        ws_specific.send_json.assert_not_called()

    @pytest.mark.asyncio
    async def test_broadcast_to_subscribed_execution(self, mock_pool):
        """Test broadcast reaches connection subscribed to the execution."""
        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = "user-1"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)
        await manager.update_subscription(user_id, ws, execution_ids=["exec-1"])

        message = {"type": "test"}
        sent_count = await manager.broadcast_to_user(
            user_id, message, execution_id="exec-1"
        )

        assert sent_count == 1
        ws.send_json.assert_called_once()


# ============================================================================
# PostgreSQL LISTEN Tests
# ============================================================================


class TestPostgresListenNotify:
    """Tests for PostgreSQL LISTEN/NOTIFY handling."""

    @pytest.mark.asyncio
    async def test_start_listening(self, mock_pool):
        """Test starting LISTEN loop."""
        mock_connection = AsyncMock()
        mock_pool.acquire = AsyncMock(return_value=mock_connection)

        manager = NotificationManager(mock_pool)

        await manager.start_listening()

        assert manager._running is True
        assert manager._listen_task is not None

        # Clean up
        await manager.stop_listening()

    @pytest.mark.asyncio
    async def test_stop_listening(self, mock_pool):
        """Test stopping LISTEN loop."""
        mock_connection = AsyncMock()
        mock_pool.acquire = AsyncMock(return_value=mock_connection)

        manager = NotificationManager(mock_pool)
        await manager.start_listening()
        await manager.stop_listening()

        assert manager._running is False
        assert manager._listen_task is None

    @pytest.mark.asyncio
    async def test_handle_notification_broadcasts_to_user(self, mock_pool):
        """Test notification handler broadcasts to correct user."""
        manager = NotificationManager(mock_pool)
        user_id = "user-123"

        ws = create_mock_websocket()
        await manager.add_connection(user_id, ws)

        # Simulate PostgreSQL notification
        notification_data = {
            "user_id": user_id,
            "execution_id": "exec-456",
            "status": "running",
            "progress": 50.0,
            "title": "Test Task",
        }

        await manager._process_notification(notification_data)

        # Verify broadcast was sent
        ws.send_json.assert_called_once()
        call_args = ws.send_json.call_args[0][0]
        assert call_args["type"] == "execution_update"
        assert call_args["payload"]["execution_id"] == "exec-456"

    @pytest.mark.asyncio
    async def test_handle_notification_without_user_id(self, mock_pool):
        """Test notification without user_id is logged and ignored."""
        manager = NotificationManager(mock_pool)

        # Should not raise
        await manager._process_notification({"execution_id": "exec-1"})

    def test_handle_notification_json_parsing(self, mock_pool):
        """Test JSON payload parsing in notification handler."""
        manager = NotificationManager(mock_pool)

        # Mock connection and task creation
        with patch("asyncio.create_task") as mock_create_task:
            payload = json.dumps({
                "user_id": "user-1",
                "execution_id": "exec-1",
                "status": "running",
            })

            manager._handle_notification(
                connection=MagicMock(),
                pid=12345,
                channel="execution_updates",
                payload=payload,
            )

            mock_create_task.assert_called_once()

    def test_handle_notification_invalid_json(self, mock_pool):
        """Test handling of invalid JSON in notification."""
        manager = NotificationManager(mock_pool)

        # Should not raise, just log warning
        manager._handle_notification(
            connection=MagicMock(),
            pid=12345,
            channel="execution_updates",
            payload="not valid json",
        )


# ============================================================================
# Callback Tests
# ============================================================================


class TestNotificationCallbacks:
    """Tests for notification callbacks."""

    @pytest.mark.asyncio
    async def test_add_notification_callback(self, mock_pool):
        """Test registering a notification callback."""
        manager = NotificationManager(mock_pool)

        callback = AsyncMock()
        manager.add_notification_callback(callback)

        assert callback in manager._notification_callbacks

    @pytest.mark.asyncio
    async def test_remove_notification_callback(self, mock_pool):
        """Test removing a notification callback."""
        manager = NotificationManager(mock_pool)

        callback = AsyncMock()
        manager.add_notification_callback(callback)
        manager.remove_notification_callback(callback)

        assert callback not in manager._notification_callbacks

    @pytest.mark.asyncio
    async def test_remove_nonexistent_callback(self, mock_pool):
        """Test removing callback that doesn't exist."""
        manager = NotificationManager(mock_pool)

        callback = AsyncMock()
        # Should not raise
        manager.remove_notification_callback(callback)

    @pytest.mark.asyncio
    async def test_callbacks_invoked_on_notification(self, mock_pool):
        """Test callbacks are invoked when notification received."""
        manager = NotificationManager(mock_pool)

        callback1 = AsyncMock()
        callback2 = AsyncMock()
        manager.add_notification_callback(callback1)
        manager.add_notification_callback(callback2)

        notification_data = {
            "user_id": "user-1",
            "execution_id": "exec-1",
            "status": "running",
        }

        await manager._process_notification(notification_data)

        callback1.assert_called_once_with(notification_data)
        callback2.assert_called_once_with(notification_data)

    @pytest.mark.asyncio
    async def test_callback_error_does_not_stop_others(self, mock_pool):
        """Test one callback error doesn't stop other callbacks."""
        manager = NotificationManager(mock_pool)

        callback1 = AsyncMock(side_effect=Exception("Error"))
        callback2 = AsyncMock()
        manager.add_notification_callback(callback1)
        manager.add_notification_callback(callback2)

        notification_data = {"user_id": "user-1", "execution_id": "exec-1"}

        await manager._process_notification(notification_data)

        # Both callbacks should have been called
        callback1.assert_called_once()
        callback2.assert_called_once()


# ============================================================================
# Heartbeat Tests
# ============================================================================


class TestHeartbeat:
    """Tests for heartbeat functionality."""

    @pytest.mark.asyncio
    async def test_send_heartbeat_success(self, mock_pool, mock_websocket):
        """Test successful heartbeat send."""
        manager = NotificationManager(mock_pool)

        result = await manager.send_heartbeat("user-1", mock_websocket)

        assert result is True
        mock_websocket.send_json.assert_called_once()

        # Verify ping message format
        call_args = mock_websocket.send_json.call_args[0][0]
        assert call_args["type"] == "ping"
        assert "timestamp" in call_args

    @pytest.mark.asyncio
    async def test_send_heartbeat_failure(self, mock_pool):
        """Test heartbeat returns False on failure."""
        manager = NotificationManager(mock_pool)

        ws = create_mock_websocket()
        ws.send_json = AsyncMock(side_effect=Exception("Connection lost"))

        result = await manager.send_heartbeat("user-1", ws)

        assert result is False
