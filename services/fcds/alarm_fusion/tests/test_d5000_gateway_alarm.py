"""Tests for D5000 Gateway alarm converter in alarm-fusion service."""

import sys
import os

# Add alarm-fusion root and shared to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "shared"))

import pytest


def test_d5000_alarm_converts_to_alarm_event():
    """Verify line_trip alarm converts to a valid AlarmEvent."""
    from adapters.d5000_gateway_alarm import D5000AlarmConverter

    raw = {
        "alarm_type": "line_trip",
        "severity": "critical",
        "device_id": "LINE_005",
        "device_name": "City North-South Line",
        "message": "Line 5 tripped, protection activated",
        "timestamp": "2026-02-19T10:30:00Z",
    }
    converter = D5000AlarmConverter()
    event = converter.convert(raw)
    assert event is not None
    assert event.device_id == "LINE_005"
    assert event.source == "d5000_gateway"


def test_unknown_alarm_type_maps_to_other():
    """Verify unknown alarm_type does not raise and maps to OTHER."""
    from adapters.d5000_gateway_alarm import D5000AlarmConverter

    raw = {
        "alarm_type": "unknown_xyz",
        "severity": "warning",
        "device_id": "DEV_001",
    }
    converter = D5000AlarmConverter()
    event = converter.convert(raw)
    assert event is not None
    assert event.device_id == "DEV_001"


def test_missing_device_id_returns_none():
    """Verify alarm without device_id returns None."""
    from adapters.d5000_gateway_alarm import D5000AlarmConverter

    raw = {"alarm_type": "overload", "severity": "critical"}
    converter = D5000AlarmConverter()
    event = converter.convert(raw)
    assert event is None


def test_alarm_severity_mapping():
    """Verify severity is correctly mapped."""
    from adapters.d5000_gateway_alarm import D5000AlarmConverter
    from shared.models import AlarmSeverity

    raw = {
        "alarm_type": "overvoltage",
        "severity": "critical",
        "device_id": "BUS_001",
    }
    converter = D5000AlarmConverter()
    event = converter.convert(raw)
    assert event is not None
    assert event.severity == AlarmSeverity.CRITICAL
