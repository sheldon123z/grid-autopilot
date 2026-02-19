"""Tests for D5000 Gateway adapter in data-ingestion service."""

import sys
import os
import types
import importlib.util

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

# Manually bootstrap the adapters package without triggering __init__.py's
# broad imports (cdc, mqtt, etc. may not exist in this worktree).
_svc_root = os.path.join(os.path.dirname(__file__), "..")
_adapters_dir = os.path.join(_svc_root, "adapters")
_shared_dir = os.path.join(_svc_root, "..", "..", "..", "shared")

sys.path.insert(0, _svc_root)
sys.path.insert(0, _shared_dir)

# Create a minimal adapters package in sys.modules
_adapters_pkg = types.ModuleType("adapters")
_adapters_pkg.__path__ = [_adapters_dir]
_adapters_pkg.__package__ = "adapters"
sys.modules.setdefault("adapters", _adapters_pkg)

# Load adapters.base
_base_spec = importlib.util.spec_from_file_location(
    "adapters.base", os.path.join(_adapters_dir, "base.py")
)
_base_mod = importlib.util.module_from_spec(_base_spec)
_base_mod.__package__ = "adapters"
sys.modules["adapters.base"] = _base_mod
_base_spec.loader.exec_module(_base_mod)

# Load adapters.d5000_gateway
_gw_spec = importlib.util.spec_from_file_location(
    "adapters.d5000_gateway", os.path.join(_adapters_dir, "d5000_gateway.py")
)
_gw_mod = importlib.util.module_from_spec(_gw_spec)
_gw_mod.__package__ = "adapters"
sys.modules["adapters.d5000_gateway"] = _gw_mod
_gw_spec.loader.exec_module(_gw_mod)

D5000GatewayAdapter = _gw_mod.D5000GatewayAdapter
D5000GatewayConfig = _gw_mod.D5000GatewayConfig


@pytest.mark.asyncio
async def test_gateway_adapter_fetches_measurements():
    """Verify adapter correctly converts gateway response to RawDataPoint list."""
    mock_response_data = {
        "data": [
            {
                "device_id": "SUB001_VOLTAGE",
                "device_name": "500kV I bus voltage",
                "measurement_type": "voltage",
                "value": 513.2,
                "unit": "kV",
                "quality": "good",
                "timestamp": "2026-02-19T10:30:00Z",
            }
        ],
        "meta": {"total": 1, "source_mode": "mock", "snapshot_age_ms": 850},
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = mock_response_data

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_resp):
        adapter = D5000GatewayAdapter(
            D5000GatewayConfig(
                source_id="d5000_mock",
                name="D5000 Mock Gateway",
                gateway_base_url="http://d5000-gateway:8300",
            )
        )
        points = await adapter.fetch_measurements()
        assert len(points) == 1
        assert points[0].point_id == "SUB001_VOLTAGE"
        assert abs(points[0].value - 513.2) < 0.01
        assert points[0].quality_flags == 0


@pytest.mark.asyncio
async def test_gateway_adapter_handles_connection_error():
    """Verify adapter returns empty list on connection failure."""
    with patch(
        "httpx.AsyncClient.get", side_effect=Exception("connection refused")
    ):
        adapter = D5000GatewayAdapter(
            D5000GatewayConfig(
                source_id="d5000_mock",
                name="D5000 Mock Gateway",
                gateway_base_url="http://d5000-gateway:8300",
            )
        )
        points = await adapter.fetch_measurements()
        assert points == []


@pytest.mark.asyncio
async def test_gateway_adapter_bad_quality_flag():
    """Verify adapter maps non-good quality to flags != 0."""
    mock_response_data = {
        "data": [
            {
                "device_id": "DEV_001",
                "value": 100.0,
                "quality": "questionable",
                "timestamp": "2026-02-19T10:30:00Z",
            }
        ],
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = mock_response_data

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=mock_resp):
        adapter = D5000GatewayAdapter(
            D5000GatewayConfig(
                source_id="d5000_mock",
                name="D5000 Mock Gateway",
                gateway_base_url="http://d5000-gateway:8300",
            )
        )
        points = await adapter.fetch_measurements()
        assert len(points) == 1
        assert points[0].quality_flags != 0
