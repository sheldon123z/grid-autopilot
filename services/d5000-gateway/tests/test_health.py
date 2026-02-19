import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import config as _cfg

_cfg._settings = None

import pytest
from httpx import AsyncClient, ASGITransport


@pytest.fixture(autouse=True)
def _init_services():
    """Manually initialize global services for testing without lifespan."""
    import main
    from domain.measurement_service import MeasurementService
    from domain.topology_service import TopologyService
    from mock.power_flow_engine import PowerFlowEngine
    from mock.network_builder import extract_topology_snapshot

    main.measurement_service = MeasurementService()
    main.topology_service = TopologyService()

    engine = PowerFlowEngine(network_size="case14")
    snapshot = extract_topology_snapshot(engine.net, source_mode="mock")
    main.topology_service.update(snapshot)

    result = engine.run_once()
    measurements = engine.extract_measurements(result)
    main.measurement_service.update(measurements)

    yield

    main.measurement_service = None
    main.topology_service = None


@pytest.mark.asyncio
async def test_health_endpoint():
    from main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "d5000_mode" in data


@pytest.mark.asyncio
async def test_measurements_endpoint_returns_data():
    from main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/v1/measurements")
    assert resp.status_code == 200
    data = resp.json()
    assert "data" in data
    assert isinstance(data["data"], list)
    assert len(data["data"]) > 0


@pytest.mark.asyncio
async def test_topology_snapshot_endpoint():
    from main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/v1/topology/snapshot")
    assert resp.status_code == 200
    data = resp.json()
    assert "substations" in data
    assert "lines" in data
    assert len(data["substations"]) > 0
