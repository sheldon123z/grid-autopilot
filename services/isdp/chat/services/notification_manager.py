"""Notification manager for real-time WebSocket broadcasting.

This module provides the NotificationManager that:
- Maintains a connection pool per user (Map<user_id, Set<WebSocket>>)
- Listens to PostgreSQL NOTIFY events on 'execution_updates' channel
- Broadcasts execution updates to all connected WebSocket clients
- Enforces connection limits (5 per user by default)
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Callable, Optional

if TYPE_CHECKING:
    import asyncpg
    from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass(eq=False)
class ConnectionInfo:
    """Information about a WebSocket connection."""

    websocket: "WebSocket"
    connected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    subscriptions: set[str] = field(default_factory=set)  # Specific execution IDs
    subscribe_all: bool = True  # Subscribe to all user's executions

    def __hash__(self) -> int:
        """Hash based on object identity (WebSocket is unique per connection)."""
        return id(self)

    def __eq__(self, other: object) -> bool:
        """Compare by identity."""
        return self is other


class NotificationManager:
    """Manages WebSocket connections and broadcasts execution notifications.

    This manager:
    - Maintains user → connections mapping for multi-device support
    - Listens to PostgreSQL NOTIFY for real-time updates
    - Broadcasts to all user connections when executions update
    - Enforces per-user connection limits

    Usage:
        manager = NotificationManager(pool, max_connections_per_user=5)
        await manager.start_listening()  # Start in app startup

        # In WebSocket endpoint:
        await manager.add_connection(user_id, websocket)
        try:
            # Handle messages...
        finally:
            await manager.remove_connection(user_id, websocket)

        await manager.stop_listening()  # Stop in app shutdown
    """

    DEFAULT_CHANNEL = "execution_updates"
    DEFAULT_MAX_CONNECTIONS = 5
    HEARTBEAT_INTERVAL = 30  # seconds

    def __init__(
        self,
        pool: "asyncpg.Pool",
        max_connections_per_user: int = DEFAULT_MAX_CONNECTIONS,
        channel: str = DEFAULT_CHANNEL,
    ) -> None:
        """Initialize the notification manager.

        Args:
            pool: asyncpg connection pool for LISTEN
            max_connections_per_user: Maximum WebSocket connections per user
            channel: PostgreSQL NOTIFY channel name
        """
        self._pool = pool
        self._max_connections = max_connections_per_user
        self._channel = channel

        # User ID → Set of ConnectionInfo
        self._connections: dict[str, set[ConnectionInfo]] = {}
        self._lock = asyncio.Lock()

        # LISTEN state
        self._listen_connection: Optional["asyncpg.Connection"] = None
        self._listen_task: Optional[asyncio.Task] = None
        self._running = False

        # Callbacks for external notification handlers
        self._notification_callbacks: list[Callable[[dict], asyncio.Future]] = []

    # =========================================================================
    # Connection Management
    # =========================================================================

    async def add_connection(
        self, user_id: str, websocket: "WebSocket"
    ) -> ConnectionInfo:
        """Add a WebSocket connection for a user.

        If the user has reached the connection limit, the oldest connection
        is closed to make room for the new one.

        Args:
            user_id: The user's ID
            websocket: The WebSocket connection

        Returns:
            ConnectionInfo for the new connection
        """
        async with self._lock:
            if user_id not in self._connections:
                self._connections[user_id] = set()

            user_conns = self._connections[user_id]

            # Check connection limit and close oldest if needed
            if len(user_conns) >= self._max_connections:
                oldest = min(user_conns, key=lambda c: c.connected_at)
                await self._close_connection(
                    oldest, code=4002, reason="Connection limit reached"
                )
                user_conns.discard(oldest)

            # Add new connection
            conn_info = ConnectionInfo(websocket=websocket)
            user_conns.add(conn_info)

            logger.info(
                f"Added WebSocket connection for user {user_id}, "
                f"total connections: {len(user_conns)}"
            )
            return conn_info

    async def remove_connection(
        self, user_id: str, websocket: "WebSocket"
    ) -> None:
        """Remove a WebSocket connection for a user.

        Args:
            user_id: The user's ID
            websocket: The WebSocket connection to remove
        """
        async with self._lock:
            if user_id not in self._connections:
                return

            user_conns = self._connections[user_id]
            to_remove = None
            for conn in user_conns:
                if conn.websocket is websocket:
                    to_remove = conn
                    break

            if to_remove:
                user_conns.discard(to_remove)
                logger.info(
                    f"Removed WebSocket connection for user {user_id}, "
                    f"remaining: {len(user_conns)}"
                )

            # Clean up empty user entry
            if not user_conns:
                del self._connections[user_id]

    async def update_subscription(
        self,
        user_id: str,
        websocket: "WebSocket",
        execution_ids: Optional[list[str]] = None,
    ) -> None:
        """Update subscription filter for a connection.

        Args:
            user_id: The user's ID
            websocket: The WebSocket connection
            execution_ids: Specific execution IDs to subscribe to, or None for all
        """
        async with self._lock:
            if user_id not in self._connections:
                return

            for conn in self._connections[user_id]:
                if conn.websocket is websocket:
                    if execution_ids is None:
                        conn.subscribe_all = True
                        conn.subscriptions.clear()
                    else:
                        conn.subscribe_all = False
                        conn.subscriptions = set(execution_ids)
                    break

    def get_connection_count(self, user_id: Optional[str] = None) -> int:
        """Get the number of active connections.

        Args:
            user_id: If provided, count only this user's connections

        Returns:
            Number of active connections
        """
        if user_id:
            return len(self._connections.get(user_id, set()))
        return sum(len(conns) for conns in self._connections.values())

    # =========================================================================
    # Broadcasting
    # =========================================================================

    async def broadcast_to_user(
        self,
        user_id: str,
        message: dict[str, Any],
        execution_id: Optional[str] = None,
    ) -> int:
        """Broadcast a message to all connections for a user.

        Args:
            user_id: The user's ID
            message: The message to send
            execution_id: If provided, only send to connections subscribed to this ID

        Returns:
            Number of connections the message was sent to
        """
        async with self._lock:
            connections = self._connections.get(user_id, set()).copy()

        if not connections:
            return 0

        sent_count = 0
        failed_connections = []

        for conn in connections:
            # Check subscription filter
            if execution_id and not conn.subscribe_all:
                if execution_id not in conn.subscriptions:
                    continue

            try:
                await conn.websocket.send_json(message)
                sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to send to WebSocket: {e}")
                failed_connections.append(conn)

        # Clean up failed connections
        if failed_connections:
            async with self._lock:
                if user_id in self._connections:
                    for conn in failed_connections:
                        self._connections[user_id].discard(conn)

        return sent_count

    async def broadcast_execution_update(
        self,
        user_id: str,
        execution_id: str,
        status: str,
        progress: Optional[float] = None,
        title: Optional[str] = None,
        step_title: Optional[str] = None,
        completed_at: Optional[str] = None,
    ) -> int:
        """Broadcast an execution update notification.

        Args:
            user_id: The user's ID
            execution_id: The execution ID
            status: Current execution status
            progress: Progress percentage (0-100)
            title: Execution title
            step_title: Current step title
            completed_at: Completion timestamp if finished

        Returns:
            Number of connections notified
        """
        message_type = "execution_complete" if completed_at else "execution_update"

        message = {
            "type": message_type,
            "payload": {
                "execution_id": execution_id,
                "status": status,
                "progress": progress,
                "title": title,
                "step_title": step_title,
                "completed_at": completed_at,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        return await self.broadcast_to_user(
            user_id, message, execution_id=execution_id
        )

    # =========================================================================
    # PostgreSQL LISTEN
    # =========================================================================

    async def start_listening(self) -> None:
        """Start listening to PostgreSQL NOTIFY events.

        This should be called during application startup.
        """
        if self._running:
            return

        self._running = True
        self._listen_task = asyncio.create_task(self._listen_loop())
        logger.info(f"Started LISTEN on channel: {self._channel}")

    async def stop_listening(self) -> None:
        """Stop listening to PostgreSQL NOTIFY events.

        This should be called during application shutdown.
        """
        self._running = False

        if self._listen_task:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
            self._listen_task = None

        if self._listen_connection:
            try:
                await self._listen_connection.close()
            except Exception:
                pass
            self._listen_connection = None

        logger.info("Stopped LISTEN loop")

    async def _listen_loop(self) -> None:
        """Main LISTEN loop with automatic reconnection.

        Features:
        - Exponential backoff on connection failures (1s -> 60s max)
        - Maximum retry limit (10 consecutive failures) before giving up
        - Uses asyncio.Event for efficient shutdown signaling
        """
        backoff = 1
        max_consecutive_failures = 10
        consecutive_failures = 0

        while self._running:
            try:
                # Acquire a dedicated connection for LISTEN
                self._listen_connection = await self._pool.acquire()

                # Set up LISTEN
                await self._listen_connection.add_listener(
                    self._channel, self._handle_notification
                )

                logger.info(f"Listening on channel: {self._channel}")
                backoff = 1  # Reset backoff on successful connection
                consecutive_failures = 0  # Reset failure count on success

                # Keep the connection alive with efficient sleep
                while self._running:
                    await asyncio.sleep(5)  # Check every 5s instead of 1s for efficiency

            except asyncio.CancelledError:
                break
            except Exception as e:
                consecutive_failures += 1
                if consecutive_failures >= max_consecutive_failures:
                    logger.error(
                        f"LISTEN failed {max_consecutive_failures} consecutive times, "
                        f"stopping listener. Last error: {e}"
                    )
                    self._running = False
                    break
                logger.error(
                    f"LISTEN error: {e}, reconnecting in {backoff}s "
                    f"(attempt {consecutive_failures}/{max_consecutive_failures})"
                )
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60)  # Max 60s backoff
            finally:
                if self._listen_connection:
                    # Separate try blocks to ensure release happens even if remove_listener fails
                    try:
                        await self._listen_connection.remove_listener(
                            self._channel, self._handle_notification
                        )
                    except Exception as e:
                        logger.warning(f"Failed to remove LISTEN listener: {e}")

                    try:
                        await self._pool.release(self._listen_connection)
                    except Exception as e:
                        logger.error(f"Failed to release LISTEN connection to pool: {e}")
                    finally:
                        self._listen_connection = None

    def _handle_notification(
        self,
        connection: "asyncpg.Connection",
        pid: int,
        channel: str,
        payload: str,
    ) -> None:
        """Handle incoming PostgreSQL NOTIFY.

        This is called synchronously by asyncpg, so we schedule
        the async broadcast as a task.
        """
        try:
            data = json.loads(payload)
            task = asyncio.create_task(self._process_notification(data))
            # Add exception handler to prevent silent failures
            task.add_done_callback(self._on_notification_task_done)
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON in NOTIFY payload: {e}")
        except Exception as e:
            logger.error(f"Error handling notification: {e}")

    def _on_notification_task_done(self, task: asyncio.Task) -> None:
        """Handle completion of notification processing task.

        Logs any exceptions that occurred during notification processing
        to prevent silent failures.
        """
        if task.cancelled():
            return
        exc = task.exception()
        if exc:
            logger.error(f"Notification task failed: {exc}", exc_info=exc)

    async def _process_notification(self, data: dict[str, Any]) -> None:
        """Process a notification from PostgreSQL NOTIFY.

        Args:
            data: The notification payload
        """
        user_id = data.get("user_id")
        if not user_id:
            logger.warning("Notification missing user_id")
            return

        execution_id = data.get("execution_id")
        if not execution_id:
            logger.warning("Notification missing execution_id, skipping broadcast")
            return

        # Broadcast to user's connections
        await self.broadcast_execution_update(
            user_id=str(user_id),
            execution_id=str(execution_id),
            status=data.get("status", ""),
            progress=data.get("progress"),
            title=data.get("title"),
            step_title=data.get("step_title"),
            completed_at=data.get("completed_at"),
        )

        # Call registered callbacks (snapshot to avoid mutation during iteration)
        for callback in list(self._notification_callbacks):
            try:
                await callback(data)
            except Exception as e:
                logger.error(f"Notification callback error: {e}")

    # =========================================================================
    # Callback Registration
    # =========================================================================

    def add_notification_callback(
        self, callback: Callable[[dict], asyncio.Future]
    ) -> None:
        """Register a callback for notifications.

        Args:
            callback: Async function to call with notification data
        """
        self._notification_callbacks.append(callback)

    def remove_notification_callback(
        self, callback: Callable[[dict], asyncio.Future]
    ) -> None:
        """Remove a registered callback.

        Args:
            callback: The callback to remove
        """
        try:
            self._notification_callbacks.remove(callback)
        except ValueError:
            pass

    # =========================================================================
    # Helper Methods
    # =========================================================================

    async def _close_connection(
        self, conn: ConnectionInfo, code: int = 1000, reason: str = ""
    ) -> None:
        """Close a WebSocket connection.

        Args:
            conn: The connection to close
            code: WebSocket close code
            reason: Close reason message
        """
        try:
            await conn.websocket.close(code=code, reason=reason)
        except Exception as e:
            logger.debug(f"Error closing WebSocket: {e}")

    async def send_heartbeat(self, user_id: str, websocket: "WebSocket") -> bool:
        """Send a heartbeat ping to a connection.

        Args:
            user_id: The user's ID
            websocket: The WebSocket connection

        Returns:
            True if ping was sent successfully
        """
        try:
            await websocket.send_json({
                "type": "ping",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            return True
        except Exception:
            return False
