"""
Spatial/electrical correlation analyzer.

Correlates alarms based on electrical topology and physical proximity.
"""

import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..models.alarm import RawAlarm, AlarmCorrelation

logger = logging.getLogger(__name__)


class SpatialConfig(BaseModel):
    """Configuration for spatial correlation."""

    use_topology: bool = Field(True, description="Use electrical topology for correlation")
    max_electrical_distance: int = Field(3, description="Maximum electrical distance for correlation")
    same_substation_bonus: float = Field(0.2, description="Confidence bonus for same substation")


class SpatialCorrelator:
    """Correlates alarms based on spatial/electrical relationships."""

    def __init__(
        self,
        config: Optional[SpatialConfig] = None,
        topology_service: Optional[Any] = None,
    ):
        """Initialize spatial correlator.

        Args:
            config: Correlation configuration
            topology_service: Service for topology queries
        """
        self.config = config or SpatialConfig()
        self._topology_service = topology_service

    async def correlate(
        self,
        alarms: list[RawAlarm],
        topology_context: Optional[dict[str, Any]] = None,
    ) -> list[AlarmCorrelation]:
        """Correlate alarms based on spatial/electrical relationships.

        Args:
            alarms: List of alarms to correlate
            topology_context: Optional pre-loaded topology data

        Returns:
            List of spatial correlations
        """
        correlations = []

        for i, alarm1 in enumerate(alarms):
            for alarm2 in alarms[i + 1:]:
                correlation = await self._check_correlation(
                    alarm1, alarm2, topology_context
                )
                if correlation:
                    correlations.append(correlation)

        return correlations

    async def _check_correlation(
        self,
        alarm1: RawAlarm,
        alarm2: RawAlarm,
        topology_context: Optional[dict[str, Any]],
    ) -> Optional[AlarmCorrelation]:
        """Check if two alarms are spatially correlated."""
        confidence = 0.0
        explanation_parts = []

        # Same substation check
        if alarm1.substation and alarm1.substation == alarm2.substation:
            confidence += self.config.same_substation_bonus
            explanation_parts.append(f"Same substation ({alarm1.substation})")

        # Same device type indicates related equipment
        if alarm1.device_type and alarm1.device_type == alarm2.device_type:
            confidence += 0.1
            explanation_parts.append(f"Same device type ({alarm1.device_type})")

        # Check electrical distance if topology is available
        if self.config.use_topology:
            distance = await self._get_electrical_distance(
                alarm1.device_id, alarm2.device_id, topology_context
            )
            if distance is not None:
                if distance <= self.config.max_electrical_distance:
                    distance_conf = 1.0 - (distance / (self.config.max_electrical_distance + 1))
                    confidence += distance_conf * 0.5
                    explanation_parts.append(f"Electrical distance: {distance}")

        # Check for common bus/line
        common_element = self._find_common_element(
            alarm1.device_id, alarm2.device_id
        )
        if common_element:
            confidence += 0.3
            explanation_parts.append(f"Connected via {common_element}")

        # Only return if there's meaningful correlation
        if confidence >= 0.3:
            return AlarmCorrelation(
                alarm_id_1=alarm1.id,
                alarm_id_2=alarm2.id,
                correlation_type="spatial",
                confidence=min(confidence, 1.0),
                explanation="; ".join(explanation_parts),
            )

        return None

    async def _get_electrical_distance(
        self,
        device1: str,
        device2: str,
        topology_context: Optional[dict[str, Any]],
    ) -> Optional[int]:
        """Get electrical distance between two devices.

        Returns number of switching elements between devices, or None if unknown.
        """
        # Try topology service first
        if self._topology_service:
            try:
                return await self._topology_service.get_distance(device1, device2)
            except Exception as e:
                logger.debug(f"Topology service error: {e}")

        # Try context-provided topology
        if topology_context:
            distances = topology_context.get("distances", {})
            key = f"{device1}-{device2}"
            alt_key = f"{device2}-{device1}"
            if key in distances:
                return distances[key]
            if alt_key in distances:
                return distances[alt_key]

        # Simple heuristic based on device naming
        return self._estimate_distance_from_names(device1, device2)

    def _estimate_distance_from_names(
        self,
        device1: str,
        device2: str,
    ) -> Optional[int]:
        """Estimate electrical distance from device names."""
        # Common naming conventions:
        # CB-101, CB-102 on same bus might be distance 2
        # L1-CB1, L1-CB2 on same line are distance 1

        # Extract common prefix
        prefix1 = device1.split("-")[0] if "-" in device1 else device1[:2]
        prefix2 = device2.split("-")[0] if "-" in device2 else device2[:2]

        if prefix1 == prefix2:
            return 1  # Same line or equipment

        # Check for known patterns
        if any(p in device1 and p in device2 for p in ["BUS", "bus"]):
            return 2  # Both on same bus type

        return None

    def _find_common_element(
        self,
        device1: str,
        device2: str,
    ) -> Optional[str]:
        """Find common connecting element between devices."""
        # Extract potential common elements from device names
        parts1 = set(device1.replace("-", "_").split("_"))
        parts2 = set(device2.replace("-", "_").split("_"))

        common = parts1.intersection(parts2)

        # Filter out generic parts
        generic = {"CB", "SW", "DS", "ES", "1", "2", "A", "B"}
        meaningful = common - generic

        if meaningful:
            return ", ".join(meaningful)

        return None

    async def get_affected_zone(
        self,
        alarm: RawAlarm,
        topology_context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Get the affected zone for a given alarm.

        Returns information about the electrical zone affected by the alarm.
        """
        zone = {
            "primary_device": alarm.device_id,
            "substation": alarm.substation,
            "device_type": alarm.device_type,
            "connected_devices": [],
            "voltage_level": None,
        }

        # Extract voltage level from device name or context
        if "kV" in alarm.device_id or "kv" in alarm.device_id.lower():
            import re
            match = re.search(r"(\d+)\s*kV", alarm.device_id, re.IGNORECASE)
            if match:
                zone["voltage_level"] = f"{match.group(1)}kV"

        # Query topology for connected devices
        if self._topology_service:
            try:
                connected = await self._topology_service.get_connected_devices(
                    alarm.device_id
                )
                zone["connected_devices"] = connected
            except Exception as e:
                logger.debug(f"Could not get connected devices: {e}")

        return zone
