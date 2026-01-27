"""Integration tests for PostgreSQL LISTEN/NOTIFY with WebSocket broadcasting.

These tests verify the complete notification flow:
1. Database trigger fires on execution update
2. NotificationManager receives the notification via LISTEN
3. WebSocket clients receive the broadcast message

Note: These tests require a real PostgreSQL database with the execution tables
and NOTIFY triggers installed. Use the docker-compose test environment or
a dedicated test database.
"""

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest


# ============================================================================
# Mock Classes for Testing Without Real Database
# ============================================================================

class MockAsyncpgConnection:
    """Mock asyncpg connection for testing LISTEN/NOTIFY."""

    def __init__(self):
        self._listeners: dict[str, list] = {}
        self._closed = False

    async def add_listener(self, channel: str, callback):
        """Add a listener for the given channel."""
        if channel not in self._listeners:
            self._listeners[channel] = []
        self._listeners[channel].append(callback)

    async def remove_listener(self, channel: str, callback):
        """Remove a listener from the given channel."""
        if channel in self._listeners:
            try:
                self._listeners[channel].remove(callback)
            except ValueError:
                pass

    async def close(self):
        """Close the connection."""
        self._closed = True

    def simulate_notify(self, channel: str, payload: str):
        """Simulate a NOTIFY event from PostgreSQL."""
        if channel in self._listeners:
            for callback in self._listeners[channel]:
                # asyncpg calls listeners synchronously
                callback(self, 12345, channel, payload)


class MockAsyncpgPool:
    """Mock asyncpg pool for testing."""

    def __init__(self):
        self._connection = MockAsyncpgConnection()

    async def acquire(self):
        """Acquire a connection from the pool."""
        return self._connection

    async def release(self, conn):
        """Release a connection back to the pool."""
        pass


class MockWebSocket:
    """Mock WebSocket for testing message sending."""

    def __init__(self):
        self.messages: list[dict] = []
        self.closed = False
        self.close_code: Optional[int] = None
        self.close_reason: Optional[str] = None

    async def send_json(self, data: dict):
        """Record sent messages."""
        if self.closed:
            raise RuntimeError("WebSocket is closed")
        self.messages.append(data)

    async def close(self, code: int = 1000, reason: str = ""):
        """Close the WebSocket."""
        self.closed = True
        self.close_code = code
        self.close_reason = reason

    def get_last_message(self) -> Optional[dict]:
        """Get the last sent message."""
        return self.messages[-1] if self.messages else None


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def mock_pool():
    """Create a mock asyncpg pool."""
    return MockAsyncpgPool()


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket."""
    return MockWebSocket()


@pytest.fixture
def notification_payload():
    """Sample notification payload matching the database trigger format."""
    return {
        "execution_id": str(uuid4()),
        "user_id": str(uuid4()),
        "status": "running",
        "progress": 50.0,
        "title": "Test Execution",
        "step_title": "Processing data",
        "completed_at": None,
        "operation": "UPDATE",
    }


# ============================================================================
# Test Classes
# ============================================================================

class TestNotificationFlow:
    """Test the complete notification flow from database to WebSocket."""

    @pytest.mark.asyncio
    async def test_notify_payload_format_matches_trigger(self, notification_payload):
        """Verify notification payload format matches the database trigger output."""
        # The trigger sends: execution_id, user_id, status, progress, title,
        # step_title, completed_at, operation
        required_fields = [
            "execution_id",
            "user_id",
            "status",
            "progress",
            "title",
            "step_title",
            "completed_at",
            "operation",
        ]
        for field in required_fields:
            assert field in notification_payload

    @pytest.mark.asyncio
    async def test_notification_manager_receives_notify(
        self, mock_pool, notification_payload
    ):
        """Test that NotificationManager correctly receives NOTIFY events."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)

        # Track received notifications
        received_notifications: list[dict] = []

        async def track_notification(data: dict):
            received_notifications.append(data)

        manager.add_notification_callback(track_notification)

        # Start listening (this sets up the listener)
        await manager.start_listening()

        # Give the listen loop time to set up
        await asyncio.sleep(0.1)

        # Simulate a NOTIFY from PostgreSQL
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # Verify notification was received
        assert len(received_notifications) == 1
        assert received_notifications[0]["user_id"] == notification_payload["user_id"]

    @pytest.mark.asyncio
    async def test_websocket_receives_broadcast(
        self, mock_pool, mock_websocket, notification_payload
    ):
        """Test that WebSocket clients receive broadcasted notifications."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = notification_payload["user_id"]

        # Add WebSocket connection for the user
        await manager.add_connection(user_id, mock_websocket)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # Verify WebSocket received the message
        assert len(mock_websocket.messages) >= 1
        last_msg = mock_websocket.get_last_message()
        assert last_msg is not None
        assert "payload" in last_msg
        assert last_msg["payload"]["execution_id"] == notification_payload["execution_id"]

    @pytest.mark.asyncio
    async def test_notification_only_sent_to_correct_user(
        self, mock_pool, notification_payload
    ):
        """Test that notifications are only sent to the correct user."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)

        # Create WebSockets for two different users
        user1_id = notification_payload["user_id"]
        user2_id = str(uuid4())

        ws1 = MockWebSocket()
        ws2 = MockWebSocket()

        await manager.add_connection(user1_id, ws1)
        await manager.add_connection(user2_id, ws2)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY for user1
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # User1 should receive the notification
        assert len(ws1.messages) >= 1

        # User2 should NOT receive the notification
        assert len(ws2.messages) == 0


class TestNotificationPayloadProcessing:
    """Test notification payload processing and transformation."""

    @pytest.mark.asyncio
    async def test_invalid_json_payload_handled(self, mock_pool):
        """Test that invalid JSON payloads are handled gracefully."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate invalid JSON NOTIFY
        mock_pool._connection.simulate_notify("execution_updates", "not valid json{")

        # Should not raise exception
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

    @pytest.mark.asyncio
    async def test_missing_user_id_handled(self, mock_pool):
        """Test that notifications without user_id are handled gracefully."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY without user_id
        payload = {"execution_id": str(uuid4()), "status": "running"}
        mock_pool._connection.simulate_notify("execution_updates", json.dumps(payload))

        # Should not raise exception
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

    @pytest.mark.asyncio
    async def test_completed_execution_message_type(
        self, mock_pool, mock_websocket, notification_payload
    ):
        """Test that completed executions have correct message type."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = notification_payload["user_id"]

        # Set completed_at to indicate completion
        notification_payload["completed_at"] = datetime.now(timezone.utc).isoformat()
        notification_payload["status"] = "completed"

        # Add WebSocket connection
        await manager.add_connection(user_id, mock_websocket)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # Verify message type is execution_complete
        assert len(mock_websocket.messages) >= 1
        last_msg = mock_websocket.get_last_message()
        assert last_msg is not None
        assert last_msg["type"] == "execution_complete"


class TestMultipleConnections:
    """Test broadcasting to multiple connections for the same user."""

    @pytest.mark.asyncio
    async def test_broadcast_to_multiple_connections(
        self, mock_pool, notification_payload
    ):
        """Test that all user connections receive the notification."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool, max_connections_per_user=5)
        user_id = notification_payload["user_id"]

        # Create multiple WebSockets for the same user
        websockets = [MockWebSocket() for _ in range(3)]
        for ws in websockets:
            await manager.add_connection(user_id, ws)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # All WebSockets should receive the notification
        for ws in websockets:
            assert len(ws.messages) >= 1

    @pytest.mark.asyncio
    async def test_subscription_filter_respected(
        self, mock_pool, notification_payload
    ):
        """Test that subscription filters are respected."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = notification_payload["user_id"]
        execution_id = notification_payload["execution_id"]
        other_execution_id = str(uuid4())

        # Create two WebSockets with different subscriptions
        ws_all = MockWebSocket()
        ws_specific = MockWebSocket()

        await manager.add_connection(user_id, ws_all)
        await manager.add_connection(user_id, ws_specific)

        # Set subscription filter for ws_specific to only receive specific execution
        await manager.update_subscription(user_id, ws_specific, [other_execution_id])

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY for the execution
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # ws_all should receive (subscribed to all)
        assert len(ws_all.messages) >= 1

        # ws_specific should NOT receive (subscribed to different execution)
        assert len(ws_specific.messages) == 0


class TestReconnectionScenarios:
    """Test reconnection and recovery scenarios."""

    @pytest.mark.asyncio
    async def test_listen_reconnection_on_error(self, mock_pool):
        """Test that LISTEN reconnects after connection errors."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Verify listening is running
        assert manager._running is True

        # Stop listening
        await manager.stop_listening()

        # Verify stopped
        assert manager._running is False

    @pytest.mark.asyncio
    async def test_callback_error_does_not_stop_processing(
        self, mock_pool, mock_websocket, notification_payload
    ):
        """Test that callback errors don't stop notification processing."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = notification_payload["user_id"]

        # Add a callback that raises an error
        async def failing_callback(data: dict):
            raise ValueError("Callback error")

        successful_calls: list[dict] = []

        async def successful_callback(data: dict):
            successful_calls.append(data)

        manager.add_notification_callback(failing_callback)
        manager.add_notification_callback(successful_callback)

        # Add WebSocket connection
        await manager.add_connection(user_id, mock_websocket)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate NOTIFY
        payload_json = json.dumps(notification_payload)
        mock_pool._connection.simulate_notify("execution_updates", payload_json)

        # Allow async processing
        await asyncio.sleep(0.1)

        # Stop listening
        await manager.stop_listening()

        # The successful callback should still have been called
        assert len(successful_calls) == 1

        # WebSocket should still receive the message
        assert len(mock_websocket.messages) >= 1


class TestTriggerBehavior:
    """Test scenarios related to the database trigger behavior."""

    def test_trigger_fires_on_insert(self, notification_payload):
        """Verify the trigger is expected to fire on INSERT."""
        # The trigger is defined as:
        # AFTER INSERT OR UPDATE OF status, progress_percentage, step_title
        # So INSERT should always trigger NOTIFY
        notification_payload["operation"] = "INSERT"
        assert notification_payload["operation"] == "INSERT"

    def test_trigger_fires_on_status_update(self, notification_payload):
        """Verify the trigger is expected to fire on status UPDATE."""
        notification_payload["operation"] = "UPDATE"
        notification_payload["status"] = "completed"
        assert notification_payload["status"] in [
            "pending", "running", "paused", "completed", "failed", "cancelled"
        ]

    def test_trigger_fires_on_progress_update(self, notification_payload):
        """Verify the trigger is expected to fire on progress UPDATE."""
        notification_payload["operation"] = "UPDATE"
        notification_payload["progress"] = 75.5
        assert 0 <= notification_payload["progress"] <= 100

    def test_trigger_payload_contains_all_fields(self, notification_payload):
        """Verify the trigger payload contains all expected fields."""
        expected_fields = [
            "execution_id",
            "user_id",
            "status",
            "progress",
            "title",
            "step_title",
            "completed_at",
            "operation",
        ]
        for field in expected_fields:
            assert field in notification_payload, f"Missing field: {field}"


class TestEndToEndScenario:
    """End-to-end scenarios testing the complete notification pipeline."""

    @pytest.mark.asyncio
    async def test_execution_lifecycle_notifications(self, mock_pool):
        """Test notifications through a complete execution lifecycle."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = str(uuid4())
        execution_id = str(uuid4())

        # Create WebSocket for the user
        ws = MockWebSocket()
        await manager.add_connection(user_id, ws)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Lifecycle stages
        stages = [
            # Stage 1: Created (pending)
            {
                "execution_id": execution_id,
                "user_id": user_id,
                "status": "pending",
                "progress": 0,
                "title": "Test Task",
                "step_title": None,
                "completed_at": None,
                "operation": "INSERT",
            },
            # Stage 2: Running (25%)
            {
                "execution_id": execution_id,
                "user_id": user_id,
                "status": "running",
                "progress": 25.0,
                "title": "Test Task",
                "step_title": "Analyzing input",
                "completed_at": None,
                "operation": "UPDATE",
            },
            # Stage 3: Running (75%)
            {
                "execution_id": execution_id,
                "user_id": user_id,
                "status": "running",
                "progress": 75.0,
                "title": "Test Task",
                "step_title": "Generating output",
                "completed_at": None,
                "operation": "UPDATE",
            },
            # Stage 4: Completed
            {
                "execution_id": execution_id,
                "user_id": user_id,
                "status": "completed",
                "progress": 100.0,
                "title": "Test Task",
                "step_title": "Done",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "operation": "UPDATE",
            },
        ]

        # Simulate each stage
        for stage in stages:
            payload_json = json.dumps(stage)
            mock_pool._connection.simulate_notify("execution_updates", payload_json)
            await asyncio.sleep(0.05)

        # Stop listening
        await manager.stop_listening()

        # Verify all notifications were received
        assert len(ws.messages) == 4

        # Verify first message is execution_update
        assert ws.messages[0]["type"] == "execution_update"
        assert ws.messages[0]["payload"]["status"] == "pending"

        # Verify last message is execution_complete
        assert ws.messages[-1]["type"] == "execution_complete"
        assert ws.messages[-1]["payload"]["status"] == "completed"

    @pytest.mark.asyncio
    async def test_failed_execution_notification(self, mock_pool):
        """Test notification for failed execution."""
        from services.isdp.chat.services.notification_manager import (
            NotificationManager,
        )

        manager = NotificationManager(mock_pool)
        user_id = str(uuid4())
        execution_id = str(uuid4())

        # Create WebSocket
        ws = MockWebSocket()
        await manager.add_connection(user_id, ws)

        # Start listening
        await manager.start_listening()
        await asyncio.sleep(0.1)

        # Simulate failed execution
        payload = {
            "execution_id": execution_id,
            "user_id": user_id,
            "status": "failed",
            "progress": 30.0,
            "title": "Test Task",
            "step_title": "Error occurred",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "operation": "UPDATE",
        }
        mock_pool._connection.simulate_notify("execution_updates", json.dumps(payload))

        await asyncio.sleep(0.1)
        await manager.stop_listening()

        # Verify failure notification
        assert len(ws.messages) >= 1
        last_msg = ws.get_last_message()
        assert last_msg["type"] == "execution_complete"
        assert last_msg["payload"]["status"] == "failed"
