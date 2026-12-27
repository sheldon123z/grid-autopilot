"""
D5000 Gateway HTTP adapter.

Fetches measurements from d5000-gateway service and converts them to RawDataPoint format
for the data-ingestion pipeline.
"""

import logging
from datetime import UTC, datetime, timezone
from typing import List

import httpx
from pydantic import Field

from .base import AdapterConfig, PointType, RawDataPoint

logger = logging.getLogger(__name__)


class D5000GatewayConfig(AdapterConfig):
    """Configuration for D5000 Gateway adapter."""

    gateway_base_url: str = Field(
        default="http://d5000-gateway:8300",
        description="D5000 Gateway service base URL",
    )
    poll_interval_s: float = Field(default=2.0, description="Polling interval in seconds")
    timeout_s: float = Field(default=5.0, description="HTTP request timeout in seconds")


class D5000GatewayAdapter:
    """Pulls measurements from d5000-gateway and converts to RawDataPoint."""

    def __init__(self, config: D5000GatewayConfig):
        self.config = config
        self._client = httpx.AsyncClient(
            base_url=config.gateway_base_url,
            timeout=config.timeout_s,
        )

    async def fetch_measurements(self) -> list[RawDataPoint]:
        """Fetch latest measurements from d5000-gateway."""
        try:
            resp = await self._client.get("/api/v1/measurements")
            resp.raise_for_status()
            data = resp.json()
            points: list[RawDataPoint] = []
            for m in data.get("data", []):
                try:
                    ts_str = m.get("timestamp", "")
                    if ts_str:
                        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    else:
                        ts = datetime.now(UTC)

                    quality_str = m.get("quality", "good")
                    quality_flags = 0 if quality_str == "good" else 1

                    points.append(
                        RawDataPoint(
                            source_id=self.config.source_id,
                            point_id=m["device_id"],
                            value=float(m["value"]),
                            timestamp=ts,
                            point_type=PointType.SHORT_FLOAT,
                            quality_flags=quality_flags,
                        )
                    )
                except (KeyError, ValueError) as e:
                    logger.debug("Skipping malformed measurement: %s", e)
            return points
        except Exception as e:
            logger.warning("Failed to fetch from d5000-gateway: %s", e)
            return []

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
