"""
D5000 Gateway alarm converter.

Converts raw alarm dicts from d5000-gateway API into AlarmEvent objects
compatible with the alarm-fusion processing pipeline.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "..", "..", "shared"))

from shared.models import AlarmSeverity, AlarmType
from alarm_processor import AlarmEvent

logger = logging.getLogger(__name__)

# Mapping from d5000-gateway alarm_type strings to shared AlarmType enum
_ALARM_TYPE_MAP = {
    "overload": AlarmType.OVERLOAD,
    "overvoltage": AlarmType.OVERVOLTAGE,
    "undervoltage": AlarmType.UNDERVOLTAGE,
    "line_trip": AlarmType.PROTECTION_TRIP,
    "transformer_trip": AlarmType.EQUIPMENT_FAULT,
    "bus_voltage_loss": AlarmType.UNDERVOLTAGE,
    "protection_action": AlarmType.PROTECTION_TRIP,
    "renewable_output_drop": AlarmType.OTHER,
    "communication_loss": AlarmType.COMMUNICATION_FAILURE,
    "overcurrent": AlarmType.OVERCURRENT,
    "temperature_high": AlarmType.TEMPERATURE_HIGH,
    "ground_fault": AlarmType.GROUND_FAULT,
    "switch_failure": AlarmType.SWITCH_FAILURE,
}

# Mapping from d5000-gateway severity strings to shared AlarmSeverity enum
_SEVERITY_MAP = {
    "critical": AlarmSeverity.CRITICAL,
    "major": AlarmSeverity.MAJOR,
    "warning": AlarmSeverity.WARNING,
    "minor": AlarmSeverity.MINOR,
    "info": AlarmSeverity.INFO,
}


class D5000AlarmConverter:
    """Converts raw d5000-gateway alarm dicts into AlarmEvent objects."""

    def convert(self, raw: dict) -> Optional[AlarmEvent]:
        """Convert a raw alarm dict to an AlarmEvent.

        Returns None only if the raw dict is missing required fields (device_id).
        Unknown alarm types map to AlarmType.OTHER.
        """
        try:
            device_id = raw.get("device_id")
            if not device_id:
                logger.warning("Alarm missing device_id, skipping: %s", raw)
                return None

            raw_type = raw.get("alarm_type", "other")
            alarm_type = _ALARM_TYPE_MAP.get(raw_type, AlarmType.OTHER)

            raw_severity = raw.get("severity", "info")
            severity = _SEVERITY_MAP.get(raw_severity, AlarmSeverity.INFO)

            ts_str = raw.get("timestamp", "")
            if ts_str:
                timestamp = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            else:
                timestamp = datetime.now(timezone.utc)

            return AlarmEvent(
                device_id=device_id,
                alarm_type=alarm_type,
                severity=severity,
                timestamp=timestamp,
                description=raw.get("message", ""),
                source="d5000_gateway",
                device_name=raw.get("device_name"),
            )
        except Exception as e:
            logger.warning("Failed to convert d5000-gateway alarm: %s", e)
            return None
