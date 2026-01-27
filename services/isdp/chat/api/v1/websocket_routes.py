"""WebSocket routes for real-time notifications.

This module provides WebSocket endpoints for:
- Real-time execution status updates
- Multi-device notification broadcasting
- Heartbeat-based connection health management
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import JWTAuth, get_jwt_auth

from ...services.notification_manager import NotificationManager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Global notification manager instance (set during app startup)
_notification_manager: Optional[NotificationManager] = None


def set_notification_manager(manager: NotificationManager) -> None:
    """Set the global notification manager instance.

    This should be called during application startup.
    """
    global _notification_manager
    _notification_manager = manager


def get_notification_manager() -> NotificationManager:
    """Get the notification manager instance."""
    if _notification_manager is None:
        raise RuntimeError("NotificationManager not initialized")
    return _notification_manager


# WebSocket close codes
class WSCloseCode:
    """WebSocket close codes for different scenarios."""

    UNAUTHORIZED = 4001
    CONNECTION_LIMIT = 4002
    INVALID_MESSAGE = 4003
    HEARTBEAT_TIMEOUT = 4004


@router.websocket("/ws/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token"),
) -> None:
    """WebSocket endpoint for real-time execution notifications.

    Connect with a valid JWT token to receive:
    - `execution_update`: Progress/status changes
    - `execution_complete`: Task finished (success or failure)
    - `pong`: Heartbeat response

    Send messages:
    - `{"type": "ping"}`: Request heartbeat response
    - `{"type": "subscribe", "payload": {"execution_ids": ["id1", "id2"]}}`: Filter to specific executions
    - `{"type": "unsubscribe"}`: Receive all user's executions

    Query Parameters:
        token: JWT access token for authentication
    """
    manager = get_notification_manager()
    jwt_auth: JWTAuth = get_jwt_auth()

    # Validate JWT token
    try:
        token_data = jwt_auth.verify_token(token, expected_type="access")
        user_id = token_data.user_id
    except Exception as e:
        logger.warning(f"WebSocket auth failed: {e}")
        await websocket.close(code=WSCloseCode.UNAUTHORIZED, reason="Invalid token")
        return

    # Accept the connection
    await websocket.accept()

    # Register connection with manager
    conn_info = await manager.add_connection(user_id, websocket)

    # Send connected message
    await websocket.send_json({
        "type": "connected",
        "payload": {
            "user_id": user_id,
            "message": "WebSocket connection established",
        },
    })

    # Heartbeat task
    heartbeat_task = asyncio.create_task(
        _heartbeat_loop(websocket, user_id, manager)
    )

    try:
        await _handle_messages(websocket, user_id, manager)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        # Cancel heartbeat task
        heartbeat_task.cancel()
        try:
            await heartbeat_task
        except asyncio.CancelledError:
            pass

        # Remove connection from manager
        await manager.remove_connection(user_id, websocket)


async def _handle_messages(
    websocket: WebSocket,
    user_id: str,
    manager: NotificationManager,
) -> None:
    """Handle incoming WebSocket messages.

    Args:
        websocket: The WebSocket connection
        user_id: The authenticated user's ID
        manager: The notification manager
    """
    while True:
        try:
            data = await websocket.receive_json()
        except json.JSONDecodeError:
            await websocket.send_json({
                "type": "error",
                "payload": {"message": "Invalid JSON"},
            })
            continue

        message_type = data.get("type")

        if message_type == "ping":
            # Respond to heartbeat
            await websocket.send_json({"type": "pong"})

        elif message_type == "subscribe":
            # Subscribe to specific executions
            payload = data.get("payload", {})
            execution_ids = payload.get("execution_ids", [])
            await manager.update_subscription(user_id, websocket, execution_ids)
            await websocket.send_json({
                "type": "subscribed",
                "payload": {"execution_ids": execution_ids},
            })

        elif message_type == "unsubscribe":
            # Reset to all executions
            await manager.update_subscription(user_id, websocket, None)
            await websocket.send_json({
                "type": "unsubscribed",
                "payload": {"message": "Receiving all execution updates"},
            })

        else:
            await websocket.send_json({
                "type": "error",
                "payload": {
                    "message": f"Unknown message type: {message_type}",
                    "valid_types": ["ping", "subscribe", "unsubscribe"],
                },
            })


async def _heartbeat_loop(
    websocket: WebSocket,
    user_id: str,
    manager: NotificationManager,
    interval: int = 30,
    timeout: int = 30,
) -> None:
    """Send periodic heartbeat pings and check for responses.

    Args:
        websocket: The WebSocket connection
        user_id: The user's ID
        manager: The notification manager
        interval: Seconds between heartbeats
        timeout: Seconds to wait for pong response
    """
    while True:
        await asyncio.sleep(interval)

        try:
            # Send ping
            await websocket.send_json({"type": "ping"})

            # Note: We don't wait for pong here since the message handler
            # will process it. The connection health is monitored by
            # catching exceptions when sending.
        except Exception as e:
            logger.warning(f"Heartbeat failed for user {user_id}: {e}")
            # Connection is dead, close it
            try:
                await websocket.close(
                    code=WSCloseCode.HEARTBEAT_TIMEOUT,
                    reason="Heartbeat timeout",
                )
            except Exception:
                pass
            break
