import asyncio
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mock.network_builder import build_network
from mock.scenario_injector import FaultType, ScenarioConfig, ScenarioInjector


@pytest.mark.asyncio
async def test_line_trip_disables_line():
    net = build_network("case14")
    alarms = []

    async def capture_alarm(a):
        alarms.append(a)

    injector = ScenarioInjector(net, alarm_callback=capture_alarm)
    initial_in_service = net.line.in_service.sum()
    result = await injector.inject(
        ScenarioConfig(
            fault_type=FaultType.LINE_TRIP,
            target_element="line:0",
        )
    )
    assert result["injected"] == FaultType.LINE_TRIP.value
    assert not net.line.at[0, "in_service"]
    assert net.line.in_service.sum() == initial_in_service - 1
    assert len(alarms) == 1
    assert alarms[0].alarm_type.value == "line_trip"


@pytest.mark.asyncio
async def test_transformer_fault():
    net = build_network("case14")
    alarms = []

    async def capture(a):
        alarms.append(a)

    injector = ScenarioInjector(net, alarm_callback=capture)
    if len(net.trafo) == 0:
        pytest.skip("case14 has no transformers")
    await injector.inject(
        ScenarioConfig(
            fault_type=FaultType.TRANSFORMER_FAULT,
            target_element="trafo:0",
        )
    )
    assert not net.trafo.at[0, "in_service"]
    assert len(alarms) == 1


@pytest.mark.asyncio
async def test_restore_normal():
    net = build_network("case14")
    injector = ScenarioInjector(net)
    await injector.inject(ScenarioConfig(FaultType.LINE_TRIP, "line:0"))
    assert not net.line.at[0, "in_service"]
    await injector.restore_normal()
    assert net.line.in_service.all()


@pytest.mark.asyncio
async def test_renewable_fluctuation():
    net = build_network("case14")
    injector = ScenarioInjector(net)
    if len(net.sgen) == 0:
        pytest.skip("case14 has no static generators")
    original_p = net.sgen["p_mw"].sum()
    await injector.inject(
        ScenarioConfig(
            fault_type=FaultType.RENEWABLE_FLUCTUATION,
            target_element="sgen:all",
            magnitude=0.7,
        )
    )
    assert net.sgen["p_mw"].sum() < original_p
