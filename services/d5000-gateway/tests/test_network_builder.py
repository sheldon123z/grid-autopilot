import pytest
from mock.network_builder import (NetworkMeta, build_network,
                                  extract_topology_snapshot)


def test_build_case118_succeeds():
    net = build_network("case118")
    assert len(net.bus) == 118
    assert len(net.line) >= 170  # pandapower 3.4.0 has 173 lines


def test_build_case14_succeeds():
    net = build_network("case14")
    assert len(net.bus) == 14


def test_network_meta_extraction():
    net = build_network("case14")
    meta = NetworkMeta.from_pandapower(net, "case14")
    assert meta.bus_count == 14
    assert meta.line_count > 0
    assert meta.network_name == "case14"


def test_topology_snapshot_generation():
    net = build_network("case14")
    snapshot = extract_topology_snapshot(net, source_mode="mock")
    assert len(snapshot.substations) > 0
    assert snapshot.source_mode == "mock"
    for line in snapshot.lines:
        assert line.from_substation_id != ""
        assert line.to_substation_id != ""
