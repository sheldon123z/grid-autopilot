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
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import JWTAuth, get_jwt_auth

from ...services.notification_manager import NotificationManager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Security constants
MAX_MESSAGE_SIZE = 4096  # Maximum incoming message size in bytes
MAX_SUBSCRIPTION_IDS = 50  # Maximum execution IDs per subscription
MAX_TOTAL_CONNECTIONS = 500  # System-wide WebSocket connection limit
CONNECTION_RATE_WINDOW = 60  # Seconds for rate tracking
MAX_CONNECTIONS_PER_USER_PER_WINDOW = 10  # Max connection attempts per user per window

# Global notification manager instance (set during app startup)
_notification_manager: NotificationManager | None = None

# Connection rate tracking for DoS detection: {user_id: [timestamps]}
_connection_attempts: dict[str, list[float]] = {}
_connection_attempts_lock = asyncio.Lock()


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

    # Validate JWT token before accepting the WebSocket connection.
    # We must accept() first because Starlette requires it before close().
    try:
        token_data = jwt_auth.verify_token(token, expected_type="access")
        user_id = token_data.user_id
        if not user_id:
            raise ValueError("Token missing user_id")
    except Exception:
        # Log without exposing token content
        logger.warning("WebSocket auth failed: invalid or expired token")
        await websocket.accept()
        await websocket.close(code=WSCloseCode.UNAUTHORIZED, reason="Invalid token")
        return

    # Check system-wide connection limit
    total_connections = manager.get_connection_count()
    if total_connections >= MAX_TOTAL_CONNECTIONS:
        logger.error(
            "System WebSocket connection limit reached: %d/%d. "
            "Rejecting connection for user %s. POTENTIAL DoS ALERT.",
            total_connections,
            MAX_TOTAL_CONNECTIONS,
            user_id,
        )
        await websocket.accept()
        await websocket.close(
            code=WSCloseCode.CONNECTION_LIMIT,
            reason="Server connection limit reached",
        )
        return

    # Check per-user connection rate (DoS detection)
    now = time.monotonic()
    async with _connection_attempts_lock:
        attempts = _connection_attempts.get(user_id, [])
        # Clean old entries
        cutoff = now - CONNECTION_RATE_WINDOW
        attempts = [t for t in attempts if t > cutoff]
        attempts.append(now)
        _connection_attempts[user_id] = attempts

        if len(attempts) > MAX_CONNECTIONS_PER_USER_PER_WINDOW:
            logger.warning(
                "Excessive WebSocket connection rate for user %s: "
                "%d attempts in %ds window. POTENTIAL DoS ALERT.",
                user_id,
                len(attempts),
                CONNECTION_RATE_WINDOW,
            )
            await websocket.accept()
            await websocket.close(
                code=WSCloseCode.CONNECTION_LIMIT,
                reason="Too many connection attempts",
            )
            return

    # Accept the connection
    await websocket.accept()

    # Register connection with manager
    conn_info = await manager.add_connection(user_id, websocket)

    logger.info(
        "WebSocket connected: user=%s total_connections=%d user_connections=%d",
        user_id,
        manager.get_connection_count(),
        manager.get_connection_count(user_id),
    )

    # Send connected message
    await websocket.send_json(
        {
            "type": "connected",
            "payload": {
                "user_id": user_id,
                "message": "WebSocket connection established",
            },
        }
    )

    # Pong event for heartbeat verification
    pong_received = asyncio.Event()

    # Heartbeat task
    heartbeat_task = asyncio.create_task(
        _heartbeat_loop(websocket, user_id, manager, pong_received)
    )

    try:
        await _handle_messages(websocket, user_id, manager, pong_received)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        # Cancel heartbeat task and handle any exceptions
        heartbeat_task.cancel()
        try:
            await heartbeat_task
        except asyncio.CancelledError:
            pass
        except Exception as e:
            # Log any unexpected errors from heartbeat task
            logger.error(f"Heartbeat task error for user {user_id}: {e}")

        # Remove connection from manager
        await manager.remove_connection(user_id, websocket)


def _validate_uuid(value: str) -> bool:
    """Check if a string is a valid UUID format.

    Args:
        value: The string to validate

    Returns:
        True if value is a valid UUID
    """
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError):
        return False


async def _handle_messages(
    websocket: WebSocket,
    user_id: str,
    manager: NotificationManager,
    pong_received: asyncio.Event,
) -> None:
    """Handle incoming WebSocket messages.

    Args:
        websocket: The WebSocket connection
        user_id: The authenticated user's ID
        manager: The notification manager
        pong_received: Event to signal pong response received
    """
    while True:
        try:
            raw = await websocket.receive_text()
        except Exception:
            raise

        # Enforce message size limit to prevent memory exhaustion
        if len(raw) > MAX_MESSAGE_SIZE:
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {"message": f"Message too large (max {MAX_MESSAGE_SIZE} bytes)"},
                }
            )
            continue

        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {"message": "Invalid JSON"},
                }
            )
            continue

        if not isinstance(data, dict):
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {"message": "Message must be a JSON object"},
                }
            )
            continue

        message_type = data.get("type")

        if message_type == "ping":
            # Respond to heartbeat
            await websocket.send_json({"type": "pong"})

        elif message_type == "pong":
            # Client responded to our ping - signal heartbeat loop
            pong_received.set()

        elif message_type == "subscribe":
            # Subscribe to specific executions
            payload = data.get("payload", {})
            if not isinstance(payload, dict):
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {"message": "Invalid payload format"},
                    }
                )
                continue

            execution_ids = payload.get("execution_ids", [])

            # Validate execution_ids is a list of strings
            if not isinstance(execution_ids, list):
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {"message": "execution_ids must be a list"},
                    }
                )
                continue

            # Enforce subscription limit
            if len(execution_ids) > MAX_SUBSCRIPTION_IDS:
                await websocket.send_json(
                    {
                        "type": "error",
                        "payload": {
                            "message": f"Too many subscription IDs (max {MAX_SUBSCRIPTION_IDS})",
                        },
                    }
                )
                continue

            # Validate each ID is a string (UUID format preferred)
            valid_ids = []
            for eid in execution_ids:
                if isinstance(eid, str) and len(eid) <= 64:
                    valid_ids.append(eid)

            await manager.update_subscription(user_id, websocket, valid_ids)
            await websocket.send_json(
                {
                    "type": "subscribed",
                    "payload": {"execution_ids": valid_ids},
                }
            )

        elif message_type == "unsubscribe":
            # Reset to all executions
            await manager.update_subscription(user_id, websocket, None)
            await websocket.send_json(
                {
                    "type": "unsubscribed",
                    "payload": {"message": "Receiving all execution updates"},
                }
            )

        else:
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {
                        "message": f"Unknown message type: {message_type}",
                        "valid_types": ["ping", "pong", "subscribe", "unsubscribe"],
                    },
                }
            )


async def _heartbeat_loop(
    websocket: WebSocket,
    user_id: str,
    manager: NotificationManager,
    pong_received: asyncio.Event,
    interval: int = 30,
    timeout: int = 15,
) -> None:
    """Send periodic heartbeat pings and verify pong responses.

    Args:
        websocket: The WebSocket connection
        user_id: The user's ID
        manager: The notification manager
        pong_received: Event signaled when pong is received
        interval: Seconds between heartbeats
        timeout: Seconds to wait for pong response
    """
    missed_pongs = 0
    max_missed_pongs = 2  # Close after 2 consecutive missed pongs

    while True:
        await asyncio.sleep(interval)

        try:
            # Clear event before sending ping
            pong_received.clear()

            # Send ping
            await websocket.send_json({"type": "ping"})

            # Wait for pong response with timeout
            try:
                await asyncio.wait_for(pong_received.wait(), timeout=timeout)
                missed_pongs = 0  # Reset on successful pong
            except TimeoutError:
                missed_pongs += 1
                logger.warning(
                    f"Pong timeout for user {user_id}, missed: {missed_pongs}/{max_missed_pongs}"
                )
                if missed_pongs >= max_missed_pongs:
                    logger.warning(f"Closing connection for user {user_id} due to pong timeout")
                    try:
                        await websocket.close(
                            code=WSCloseCode.HEARTBEAT_TIMEOUT,
                            reason="Heartbeat timeout",
                        )
                    except Exception:
                        pass
                    break

        except Exception as e:
            logger.warning(f"Heartbeat send failed for user {user_id}: {e}")
            # Connection is dead, close it
            try:
                await websocket.close(
                    code=WSCloseCode.HEARTBEAT_TIMEOUT,
                    reason="Connection error",
                )
            except Exception:
                pass
            break
