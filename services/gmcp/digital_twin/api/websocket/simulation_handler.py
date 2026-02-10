"""
WebSocket handler for simulation frame streaming.
"""

import logging
from datetime import datetime
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from .connection_manager import ConnectionManager

logger = logging.getLogger(__name__)


class SimulationWebSocketHandler:
    """
    Handler for simulation streaming WebSocket connections.

    Manages simulation playback control and frame streaming.
    """

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def handle_connection(
        self,
        websocket: WebSocket,
        simulation_id: str,
    ) -> None:
        """
        Handle a WebSocket connection for simulation streaming.

        Args:
            websocket: WebSocket connection
            simulation_id: Simulation identifier
        """
        connection_id = await self.connection_manager.connect_simulation(websocket, simulation_id)

        try:
            # Send connection acknowledgment
            await websocket.send_json(
                {
                    "type": "connected",
                    "payload": {
                        "connection_id": connection_id,
                        "simulation_id": simulation_id,
                        "server_time": datetime.now().isoformat(),
                    },
                }
            )

            # Process messages
            while True:
                data = await websocket.receive_json()
                await self._process_message(connection_id, simulation_id, data, websocket)

        except WebSocketDisconnect:
            logger.info(f"Simulation WebSocket disconnected: {connection_id}")
        except Exception as e:
            logger.error(f"Simulation WebSocket error for {connection_id}: {e}")
        finally:
            await self.connection_manager.disconnect(connection_id)

    async def _process_message(
        self,
        connection_id: str,
        simulation_id: str,
        data: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Process incoming WebSocket message."""
        message_type = data.get("type")
        payload = data.get("payload", {})

        if message_type == "ping":
            await self._handle_ping(websocket, payload)

        elif message_type == "simulation_control":
            await self._handle_control(simulation_id, payload, websocket)

        elif message_type == "event_injection":
            await self._handle_event_injection(simulation_id, payload, websocket)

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

    async def _handle_control(
        self,
        simulation_id: str,
        payload: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Handle simulation control message."""
        action = payload.get("action")

        # In production, this would interact with simulation engine
        # For now, acknowledge the control action

        if action == "play":
            status = "running"
        elif action == "pause":
            status = "paused"
        elif action == "stop":
            status = "stopped"
        elif action == "seek":
            status = "running"
        elif action == "set_speed":
            status = "running"
        else:
            await websocket.send_json(
                {
                    "type": "error",
                    "payload": {
                        "error_code": "INVALID_ACTION",
                        "message": f"Invalid control action: {action}",
                    },
                }
            )
            return

        await websocket.send_json(
            {
                "type": "simulation_status",
                "payload": {
                    "simulation_id": simulation_id,
                    "status": status,
                    "current_time_ms": payload.get("seek_time_ms", 0),
                    "playback_speed": payload.get("playback_speed", 1.0),
                },
            }
        )

    async def _handle_event_injection(
        self,
        simulation_id: str,
        payload: dict[str, Any],
        websocket: WebSocket,
    ) -> None:
        """Handle event injection request (what-if analysis)."""
        event_type = payload.get("event_type")
        target_equipment = payload.get("target_equipment")
        payload.get("parameters", {})

        # In production, this would inject the event into the simulation
        # For now, acknowledge the injection

        await websocket.send_json(
            {
                "type": "event_injected",
                "payload": {
                    "simulation_id": simulation_id,
                    "event_type": event_type,
                    "target_equipment": target_equipment,
                    "injection_time_ms": int(datetime.now().timestamp() * 1000),
                },
            }
        )

    async def broadcast_frame(
        self,
        simulation_id: str,
        frame_index: int,
        timestamp_ms: int,
        state_updates: list[dict[str, Any]],
        power_flow_result: dict[str, Any] | None = None,
        is_keyframe: bool = False,
    ) -> int:
        """
        Broadcast a simulation frame to connected clients.

        Args:
            simulation_id: Simulation identifier
            frame_index: Frame number
            timestamp_ms: Simulation time in milliseconds
            state_updates: List of state changes in this frame
            power_flow_result: Optional power flow calculation result
            is_keyframe: Whether this is a full state frame

        Returns:
            Number of connections notified
        """
        message = {
            "type": "simulation_frame",
            "payload": {
                "simulation_id": simulation_id,
                "frame_index": frame_index,
                "timestamp_ms": timestamp_ms,
                "state_updates": state_updates,
                "power_flow_result": power_flow_result,
                "is_keyframe": is_keyframe,
            },
        }

        return await self.connection_manager.broadcast_to_simulation(simulation_id, message)

    async def broadcast_status(
        self,
        simulation_id: str,
        status: str,
        current_time_ms: int,
        playback_speed: float,
        error_message: str | None = None,
    ) -> int:
        """
        Broadcast simulation status change.

        Args:
            simulation_id: Simulation identifier
            status: New status
            current_time_ms: Current simulation time
            playback_speed: Current playback speed
            error_message: Optional error message

        Returns:
            Number of connections notified
        """
        message = {
            "type": "simulation_status",
            "payload": {
                "simulation_id": simulation_id,
                "status": status,
                "current_time_ms": current_time_ms,
                "playback_speed": playback_speed,
                "error_message": error_message,
            },
        }

        return await self.connection_manager.broadcast_to_simulation(simulation_id, message)
