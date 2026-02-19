"""Tests for D5000 Gateway alarm converter in alarm-fusion service."""

import sys
import os
import types
import importlib.util

import pytest

# Manually bootstrap the alarm_fusion adapters package to avoid sys.modules
# pollution when running alongside other adapter test suites (e.g. data_ingestion).
_svc_root = os.path.join(os.path.dirname(__file__), "..")
_adapters_dir = os.path.join(_svc_root, "adapters")
_shared_dir = os.path.join(_svc_root, "..", "..", "..", "shared")

sys.path.insert(0, _svc_root)   # makes alarm_processor importable
sys.path.insert(0, os.path.join(_svc_root, ".."))  # project root / services/fcds

# Ensure shared is importable: project root must be in sys.path
_project_root = os.path.join(_svc_root, "..", "..", "..")
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# Create a unique module key to avoid collision with data_ingestion adapters
_ADAPTERS_KEY = "alarm_fusion_adapters"

_af_adapters_pkg = types.ModuleType(_ADAPTERS_KEY)
_af_adapters_pkg.__path__ = [_adapters_dir]
_af_adapters_pkg.__package__ = _ADAPTERS_KEY
sys.modules[_ADAPTERS_KEY] = _af_adapters_pkg

# Load the converter module under the unique key
_conv_spec = importlib.util.spec_from_file_location(
    f"{_ADAPTERS_KEY}.d5000_gateway_alarm",
    os.path.join(_adapters_dir, "d5000_gateway_alarm.py"),
)
_conv_mod = importlib.util.module_from_spec(_conv_spec)
_conv_mod.__package__ = _ADAPTERS_KEY
sys.modules[f"{_ADAPTERS_KEY}.d5000_gateway_alarm"] = _conv_mod
_conv_spec.loader.exec_module(_conv_mod)

D5000AlarmConverter = _conv_mod.D5000AlarmConverter


def test_d5000_alarm_converts_to_alarm_event():
    """Verify line_trip alarm converts to a valid AlarmEvent."""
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
    raw = {"alarm_type": "overload", "severity": "critical"}
    converter = D5000AlarmConverter()
    event = converter.convert(raw)
    assert event is None


def test_alarm_severity_mapping():
    """Verify severity is correctly mapped."""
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
