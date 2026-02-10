"""
WebSocket handler for real-time equipment state updates.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from .connection_manager import ConnectionManager

logger = logging.getLogger(__name__)


class StateWebSocketHandler:
    """
    Handler for state update WebSocket connections.

    Manages subscriptions, processes client messages, and broadcasts
    equipment state updates.
    """

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
        self._state_buffer: dict[str, list[dict]] = {}  # Buffered updates
        self._buffer_lock = asyncio.Lock()
        self._batch_interval_ms = 100  # Batch interval for updates

    async def handle_connection(
        self,
        websocket: WebSocket,
        scene_id: str,
    ) -> None:
        """
        Handle a WebSocket connection for state updates.

        Args:
            websocket: WebSocket connection
            scene_id: Scene identifier
        """
        connection_id = await self.connection_manager.connect_scene(websocket, scene_id)

        try:
            # Send connection acknowledgment
            await websocket.send_json(
                {
                    "type": "connected",
                    "payload": {
                        "connection_id": connection_id,
                        "scene_id": scene_id,
                        "server_time": datetime.now().isoformat(),
                    },
                }
            )

            # Process messages
            while True:
                data = await websocket.receive_json()
                await self._process_message(connection_id, scene_id, data, websocket)

        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected: {connection_id}")
        except Exception as e:
            logger.error(f"WebSocket error for {connection_id}: {e}")
        finally:
            await self.connection_manager.disconnect(connection_id)

    async def _process_message(
        self,
        connection_id: str,
        scene_id: str,
        data: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Process incoming WebSocket message."""
        message_type = data.get("type")
        payload = data.get("payload", {})

        if message_type == "ping":
            await self._handle_ping(websocket, payload)

        elif message_type == "subscribe":
            await self._handle_subscribe(connection_id, scene_id, payload, websocket)

        elif message_type == "unsubscribe":
            await self._handle_unsubscribe(connection_id, scene_id, payload, websocket)

        elif message_type == "snapshot_request":
            await self._handle_snapshot_request(scene_id, payload, websocket)

        else:
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {
                        "error_code": "UNKNOWN_MESSAGE_TYPE",
                        "message": f"Unknown message type: {message_type}",
                    },
                }
            )

    async def _handle_ping(
        self,
        websocket: WebSocket,
        payload: dict[str, Any],
    ) -> None:
        """Handle ping message."""
        client_timestamp = payload.get("timestamp", 0)
        server_timestamp = int(datetime.now().timestamp() * 1000)

        await websocket.send_json(
            {
                "type": "pong",
                "payload": {
                    "client_timestamp": client_timestamp,
                    "server_timestamp": server_timestamp,
                    "latency_ms": server_timestamp - client_timestamp if client_timestamp else None,
                },
            }
        )

    async def _handle_subscribe(
        self,
        connection_id: str,
        scene_id: str,
        payload: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Handle subscribe message."""
        equipment_ids = payload.get("equipment_ids", [])
        state_types = payload.get("state_types")
        min_interval_ms = payload.get("min_interval_ms", 100)

        self.connection_manager.subscribe_equipment(connection_id, scene_id, equipment_ids)

        await websocket.send_json(
            {
                "type": "subscription_confirmed",
                "payload": {
                    "subscribed_equipment": equipment_ids,
                    "active_filters": {
                        "state_types": state_types,
                        "min_interval_ms": min_interval_ms,
                    },
                },
            }
        )

    async def _handle_unsubscribe(
        self,
        connection_id: str,
        scene_id: str,
        payload: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Handle unsubscribe message."""
        equipment_ids = payload.get("equipment_ids")

        self.connection_manager.unsubscribe_equipment(connection_id, scene_id, equipment_ids)

        await websocket.send_json(
            {
                "type": "unsubscribe_confirmed",
                "payload": {
                    "unsubscribed_equipment": equipment_ids or "all",
                },
            }
        )

    async def _handle_snapshot_request(
        self,
        scene_id: str,
        payload: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Handle snapshot request message."""
        # In production, this would fetch actual state from state manager
        # For now, send a mock snapshot
        await websocket.send_json(
            {
                "type": "state_snapshot",
                "payload": {
                    "scene_id": scene_id,
                    "timestamp": datetime.now().isoformat(),
                    "equipment_states": {},  # Would be populated from state manager
                    "summary": {
                        "total_equipment": 0,
                        "normal_count": 0,
                        "warning_count": 0,
                        "alarm_count": 0,
                        "fault_count": 0,
                    },
                },
            }
        )

    async def broadcast_state_update(
        self,
        scene_id: str,
        equipment_id: str,
        state_type: str,
        property_name: str | None,
        old_value: Any,
        new_value: Any,
        sequence_number: int = 0,
    ) -> int:
        """
        Broadcast a state update to subscribed connections.

        Args:
            scene_id: Scene identifier
            equipment_id: Equipment that changed
            state_type: Type of state change
            property_name: Property that changed
            old_value: Previous value
            new_value: New value
            sequence_number: Update sequence number

        Returns:
            Number of connections notified
        """
        message = {
            "type": "state_update",
            "payload": {
                "equipment_id": equipment_id,
                "state_type": state_type,
                "property_name": property_name,
                "old_value": old_value,
                "new_value": new_value,
                "timestamp": datetime.now().isoformat(),
                "sequence_number": sequence_number,
            },
        }

        return await self.connection_manager.broadcast_to_scene(scene_id, message, equipment_id)

    async def broadcast_batch_update(
        self,
        scene_id: str,
        updates: list[dict[str, Any]],
    ) -> int:
        """
        Broadcast a batch of state updates.

        Args:
            scene_id: Scene identifier
            updates: List of state update payloads

        Returns:
            Number of connections notified
        """
        message = {
            "type": "batch_state_update",
            "payload": {
                "updates": updates,
                "batch_timestamp": datetime.now().isoformat(),
            },
        }

        return await self.connection_manager.broadcast_to_scene(scene_id, message)

    async def buffer_and_broadcast(
        self,
        scene_id: str,
        update: dict[str, Any],
    ) -> None:
        """
        Buffer an update and broadcast when batch is ready.

        Implements update batching for efficiency.

        Args:
            scene_id: Scene identifier
            update: State update to buffer
        """
        async with self._buffer_lock:
            if scene_id not in self._state_buffer:
                self._state_buffer[scene_id] = []
                # Schedule flush
                asyncio.create_task(self._flush_buffer(scene_id))

            self._state_buffer[scene_id].append(update)

    async def _flush_buffer(self, scene_id: str) -> None:
        """Flush buffered updates after batch interval."""
        await asyncio.sleep(self._batch_interval_ms / 1000)

        async with self._buffer_lock:
            if scene_id in self._state_buffer:
                updates = self._state_buffer.pop(scene_id)
                if updates:
                    await self.broadcast_batch_update(scene_id, updates)
