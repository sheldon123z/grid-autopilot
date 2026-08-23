import asyncio
import contextlib

import pytest
from mock.power_flow_engine import PowerFlowEngine, PowerFlowResult


def test_engine_init():
    engine = PowerFlowEngine(network_size="case14")
    assert engine.net is not None
    assert len(engine.net.bus) == 14


def test_single_power_flow():
    engine = PowerFlowEngine(network_size="case14")
    result = engine.run_once()
    assert isinstance(result, PowerFlowResult)
    assert result.converged is True
    assert result.elapsed_ms < 1000
    assert len(result.bus_voltages) == 14


def test_bus_voltages_in_range():
    engine = PowerFlowEngine(network_size="case14")
    result = engine.run_once()
    for bus_idx, vm_pu in result.bus_voltages.items():
        assert 0.5 < vm_pu < 1.5, f"bus {bus_idx} voltage {vm_pu} out of range"


def test_measurements_extraction():
    engine = PowerFlowEngine(network_size="case14")
    result = engine.run_once()
    measurements = engine.extract_measurements(result)
    assert len(measurements) > 0
    types = {m.measurement_type.value for m in measurements}
    assert "voltage" in types


@pytest.mark.asyncio
async def test_continuous_run_produces_results():
    engine = PowerFlowEngine(network_size="case14")
    results = []

    async def collect(r):
        results.append(r)

    engine.on_result = collect
    task = asyncio.create_task(engine.run_continuous(interval_s=0.1))
    await asyncio.sleep(0.35)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert len(results) >= 2
