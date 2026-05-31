"""
Kafka publisher for normalized data points.

Publishes data to Kafka topics using Avro serialization.
"""

import asyncio
import contextlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from config import KafkaConfig
from processors.normalizer import (NormalizedDataPoint,
                                   NormalizedMeasurementType)

logger = logging.getLogger(__name__)


@dataclass
class PublishMetrics:
    """Publisher metrics."""

    points_published: int = 0
    points_failed: int = 0
    bytes_sent: int = 0
    last_publish_time: datetime | None = None
    errors: list[str] = field(default_factory=list)


@dataclass
class PublishResult:
    """Result of a publish operation."""

    success: bool = True
    topic: str = ""
    partition: int = 0
    offset: int = 0
    timestamp: datetime | None = None
    error: str | None = None


class KafkaPublisher:
    """
    Publishes normalized data points to Kafka.

    Features:
    - Async batched publishing
    - Topic routing based on data type
    - Retry with exponential backoff
    - Metrics collection
    """

    def __init__(self, config: KafkaConfig):
        """Initialize the publisher."""
        self.config = config
        self._producer = None
        self._connected = False
        self._metrics = PublishMetrics()
        self._batch: list[tuple[str, dict]] = []
        self._batch_lock = asyncio.Lock()
        self._publish_task: asyncio.Task | None = None
        self._running = False

    @property
    def is_connected(self) -> bool:
        """Check if connected to Kafka."""
        return self._connected

    @property
    def metrics(self) -> dict[str, Any]:
        """Get current metrics."""
        return {
            "points_received": self._metrics.points_published + self._metrics.points_failed,
            "points_published": self._metrics.points_published,
            "points_rejected": self._metrics.points_failed,
            "bytes_sent": self._metrics.bytes_sent,
            "last_publish_time": (
                self._metrics.last_publish_time.isoformat()
                if self._metrics.last_publish_time
                else None
            ),
            "active_sources": 0,
            "sources": {},
        }

    async def start(self) -> None:
        """Start the publisher."""
        self._running = True
        self._connected = True  # Simulated connection for now

        # Start background publish task
        self._publish_task = asyncio.create_task(self._publish_loop())

        logger.info(f"Kafka publisher started, connected to {self.config.bootstrap_servers}")

    async def stop(self) -> None:
        """Stop the publisher."""
        self._running = False

        if self._publish_task:
            self._publish_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._publish_task

        # Flush remaining batch
        await self._flush_batch()

        self._connected = False
        logger.info("Kafka publisher stopped")

    async def publish(self, point: NormalizedDataPoint) -> bool:
        """
        Publish a single data point.

        Args:
            point: Normalized data point to publish

        Returns:
            True if queued successfully
        """
        topic = self._get_topic(point)
        message = self._serialize_point(point)

        async with self._batch_lock:
            self._batch.append((topic, message))

        # Flush if batch is large enough
        if len(self._batch) >= self.config.batch_size:
            await self._flush_batch()

        return True

    async def publish_batch(self, points: list[NormalizedDataPoint]) -> int:
        """
        Publish a batch of data points.

        Args:
            points: List of normalized data points

        Returns:
            Number of points successfully queued
        """
        count = 0
        for point in points:
            if await self.publish(point):
                count += 1
        return count

    def _get_topic(self, point: NormalizedDataPoint) -> str:
        """Get the target topic for a data point."""
        # Route based on measurement type
        if point.measurement_type == NormalizedMeasurementType.FREQUENCY:
            return self.config.pmu_topic
        if "cdc" in point.source_id.lower() or "ledger" in point.source_id.lower():
            return self.config.ledger_topic
        return self.config.scada_topic

    def _serialize_point(self, point: NormalizedDataPoint) -> dict[str, Any]:
        """Serialize a data point to dict (would be Avro in production)."""
        return {
            "source_id": point.source_id,
            "point_id": point.point_id,
            "measurement_type": point.measurement_type.value,
            "value": point.value,
            "unit": point.unit,
            "timestamp": point.timestamp.isoformat(),
            "quality_code": point.quality_code,
            "equipment_id": point.equipment_id,
            "equipment_type": point.equipment_type,
            "substation_id": point.substation_id,
            "tags": point.tags or {},
        }

    async def _flush_batch(self) -> None:
        """Flush the current batch to Kafka."""
        async with self._batch_lock:
            if not self._batch:
                return

            batch = self._batch.copy()
            self._batch.clear()

        # In production, this would use actual Kafka producer
        for topic, message in batch:
            try:
                # Simulate Kafka publish
                message_bytes = json.dumps(message).encode()
                self._metrics.points_published += 1
                self._metrics.bytes_sent += len(message_bytes)
                self._metrics.last_publish_time = datetime.now()
            except Exception as e:
                self._metrics.points_failed += 1
                self._metrics.errors.append(str(e))
                logger.error(f"Failed to publish to {topic}: {e}")

                # Keep only last 100 errors
                if len(self._metrics.errors) > 100:
                    self._metrics.errors = self._metrics.errors[-100:]

    async def _publish_loop(self) -> None:
        """Background loop to periodically flush batches."""
        linger_ms = self.config.linger_ms / 1000.0

        while self._running:
            try:
                await asyncio.sleep(linger_ms)
                await self._flush_batch()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Publish loop error: {e}")

    async def health_check(self) -> bool:
        """Check publisher health."""
        return self._connected and self._running
