import os

import pytest
from config import D5000Mode, Settings


def test_default_mode_is_mock():
    settings = Settings()
    assert settings.D5000_MODE == D5000Mode.MOCK


def test_real_mode_from_env(monkeypatch):
    monkeypatch.setenv("D5000_MODE", "real")
    settings = Settings()
    assert settings.D5000_MODE == D5000Mode.REAL


def test_default_port():
    settings = Settings()
    assert settings.PORT == 8300


def test_network_size_default():
    settings = Settings()
    assert settings.PANDAPOWER_NETWORK_SIZE == "case118"
