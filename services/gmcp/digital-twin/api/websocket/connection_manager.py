"""
WebSocket connection manager for handling multiple client connections.
"""

import asyncio
import logging
from collections import defaultdict
from datetime import datetime
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionInfo:
    """Information about a WebSocket connection."""

    def __init__(
        self,
        websocket: WebSocket,
        scene_id: str | None = None,
        simulation_id: str | None = None,
    ):
        self.websocket = websocket
        self.scene_id = scene_id
        self.simulation_id = simulation_id
        self.connected_at = datetime.now()
        self.subscribed_equipment: set[str] = set()
        self.last_ping: datetime | None = None
        self.message_count = 0


class ConnectionManager:
    """
    Manages WebSocket connections for multiple scenes and simulations.

    Features:
    - Track connections by scene/simulation
    - Subscribe/unsubscribe to equipment updates
    - Broadcast messages to relevant connections
    - Connection health monitoring
    """

    def __init__(self, max_connections_per_scene: int = 100):
        self.max_connections_per_scene = max_connections_per_scene

        # Connections organized by type
        self._scene_connections: dict[str, dict[str, ConnectionInfo]] = defaultdict(dict)
        self._simulation_connections: dict[str, dict[str, ConnectionInfo]] = defaultdict(dict)

        # Connection ID counter
        self._connection_counter = 0
        self._lock = asyncio.Lock()

    def _generate_connection_id(self) -> str:
        """Generate unique connection ID."""
        self._connection_counter += 1
        return f"conn_{self._connection_counter}_{datetime.now().timestamp()}"

    async def connect_scene(
        self,
        websocket: WebSocket,
        scene_id: str,
    ) -> str:
        """
        Accept WebSocket connection for scene state updates.

        Args:
            websocket: WebSocket connection
            scene_id: Scene identifier

        Returns:
            Connection ID
        """
        async with self._lock:
            # Check connection limit
            if len(self._scene_connections[scene_id]) >= self.max_connections_per_scene:
                await websocket.close(code=1008, reason="Connection limit reached")
                raise ConnectionError("Scene connection limit reached")

            await websocket.accept()
            connection_id = self._generate_connection_id()
            self._scene_connections[scene_id][connection_id] = ConnectionInfo(
                websocket=websocket,
                scene_id=scene_id,
            )

            logger.info(f"Scene connection {connection_id} established for scene {scene_id}")
            return connection_id

    async def connect_simulation(
        self,
        websocket: WebSocket,
        simulation_id: str,
    ) -> str:
        """
        Accept WebSocket connection for simulation streaming.

        Args:
            websocket: WebSocket connection
            simulation_id: Simulation identifier

        Returns:
            Connection ID
        """
        async with self._lock:
            await websocket.accept()
            connection_id = self._generate_connection_id()
            self._simulation_connections[simulation_id][connection_id] = ConnectionInfo(
                websocket=websocket,
                simulation_id=simulation_id,
            )

            logger.info(f"Simulation connection {connection_id} established for simulation {simulation_id}")
            return connection_id

    async def disconnect(self, connection_id: str) -> None:
        """
        Remove a WebSocket connection.

        Args:
            connection_id: Connection ID to remove
        """
        async with self._lock:
            # Search in scene connections
            for scene_id in list(self._scene_connections.keys()):
                if connection_id in self._scene_connections[scene_id]:
                    del self._scene_connections[scene_id][connection_id]
                    if not self._scene_connections[scene_id]:
                        del self._scene_connections[scene_id]
                    logger.info(f"Scene connection {connection_id} disconnected")
                    return

            # Search in simulation connections
            for simulation_id in list(self._simulation_connections.keys()):
                if connection_id in self._simulation_connections[simulation_id]:
                    del self._simulation_connections[simulation_id][connection_id]
                    if not self._simulation_connections[simulation_id]:
                        del self._simulation_connections[simulation_id]
                    logger.info(f"Simulation connection {connection_id} disconnected")
                    return

    def subscribe_equipment(
        self,
        connection_id: str,
        scene_id: str,
        equipment_ids: list[str],
    ) -> None:
        """
        Subscribe connection to equipment updates.

        Args:
            connection_id: Connection ID
            scene_id: Scene ID
            equipment_ids: Equipment IDs to subscribe to
        """
        if connection_id in self._scene_connections.get(scene_id, {}):
            conn = self._scene_connections[scene_id][connection_id]
            conn.subscribed_equipment.update(equipment_ids)
            logger.debug(f"Connection {connection_id} subscribed to {len(equipment_ids)} equipment")

    def unsubscribe_equipment(
        self,
        connection_id: str,
        scene_id: str,
        equipment_ids: list[str] | None = None,
    ) -> None:
        """
        Unsubscribe connection from equipment updates.

        Args:
            connection_id: Connection ID
            scene_id: Scene ID
            equipment_ids: Equipment IDs to unsubscribe (None = all)
        """
        if connection_id in self._scene_connections.get(scene_id, {}):
            conn = self._scene_connections[scene_id][connection_id]
            if equipment_ids is None:
                conn.subscribed_equipment.clear()
            else:
                conn.subscribed_equipment.difference_update(equipment_ids)

    async def send_to_connection(
        self,
        connection_id: str,
        message: dict[str, Any],
    ) -> bool:
        """
        Send message to a specific connection.

        Args:
            connection_id: Target connection ID
            message: Message to send

        Returns:
            True if sent successfully
        """
        # Find connection
        conn: ConnectionInfo | None = None

        for connections in self._scene_connections.values():
            if connection_id in connections:
                conn = connections[connection_id]
                break

        if conn is None:
            for connections in self._simulation_connections.values():
                if connection_id in connections:
                    conn = connections[connection_id]
                    break

        if conn is None:
            return False

        try:
            await conn.websocket.send_json(message)
            conn.message_count += 1
            return True
        except Exception as e:
            logger.warning(f"Failed to send to connection {connection_id}: {e}")
            return False

    async def broadcast_to_scene(
        self,
        scene_id: str,
        message: dict[str, Any],
        equipment_id: str | None = None,
    ) -> int:
        """
        Broadcast message to all connections for a scene.

        Args:
            scene_id: Target scene ID
            message: Message to broadcast
            equipment_id: If specified, only send to subscribers

        Returns:
            Number of connections message was sent to
        """
        if scene_id not in self._scene_connections:
            return 0

        sent_count = 0
        failed_connections = []

        for connection_id, conn in self._scene_connections[scene_id].items():
            # Filter by equipment subscription if specified
            if equipment_id is not None:
                if equipment_id not in conn.subscribed_equipment:
                    continue

            try:
                await conn.websocket.send_json(message)
                conn.message_count += 1
                sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to broadcast to {connection_id}: {e}")
                failed_connections.append(connection_id)

        # Clean up failed connections
        for connection_id in failed_connections:
            await self.disconnect(connection_id)

        return sent_count

    async def broadcast_to_simulation(
        self,
        simulation_id: str,
        message: dict[str, Any],
    ) -> int:
        """
        Broadcast message to all connections for a simulation.

        Args:
            simulation_id: Target simulation ID
            message: Message to broadcast

        Returns:
            Number of connections message was sent to
        """
        if simulation_id not in self._simulation_connections:
            return 0

        sent_count = 0
        failed_connections = []

        for connection_id, conn in self._simulation_connections[simulation_id].items():
            try:
                await conn.websocket.send_json(message)
                conn.message_count += 1
                sent_count += 1
            except Exception as e:
                logger.warning(f"Failed to broadcast to {connection_id}: {e}")
                failed_connections.append(connection_id)

        # Clean up failed connections
        for connection_id in failed_connections:
            await self.disconnect(connection_id)

        return sent_count

    def get_scene_connection_count(self, scene_id: str) -> int:
        """Get number of connections for a scene."""
        return len(self._scene_connections.get(scene_id, {}))

    def get_simulation_connection_count(self, simulation_id: str) -> int:
        """Get number of connections for a simulation."""
        return len(self._simulation_connections.get(simulation_id, {}))

    def get_total_connections(self) -> int:
        """Get total number of active connections."""
        scene_count = sum(len(c) for c in self._scene_connections.values())
        sim_count = sum(len(c) for c in self._simulation_connections.values())
        return scene_count + sim_count

    def get_stats(self) -> dict[str, Any]:
        """Get connection manager statistics."""
        return {
            "total_connections": self.get_total_connections(),
            "scene_connections": {
                scene_id: len(conns)
                for scene_id, conns in self._scene_connections.items()
            },
            "simulation_connections": {
                sim_id: len(conns)
                for sim_id, conns in self._simulation_connections.items()
            },
        }
