import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mock.load_variation import LoadVariationModel


def test_load_factor_in_valid_range():
    model = LoadVariationModel()
    for _ in range(20):
        factor = model.get_current_load_factor()
        assert 0.3 <= factor <= 1.5, f"Load factor {factor} out of range"


def test_load_factor_has_noise():
    model = LoadVariationModel()
    factors = [model.get_current_load_factor() for _ in range(10)]
    assert len(set(round(f, 5) for f in factors)) > 1


def test_apply_to_network():
    from mock.network_builder import build_network

    net = build_network("case14")
    model = LoadVariationModel()
    original_total = net.load["p_mw"].sum()
    model.apply_to_network(net)
    new_total = net.load["p_mw"].sum()
    assert new_total > 0
    assert abs(new_total - original_total) / (original_total + 1e-10) < 0.5
