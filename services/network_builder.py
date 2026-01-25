"""Compatibility wrapper for digital twin network builder imports."""

from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_MODULE_PATH = (
    Path(__file__).resolve().parent / "gmcp" / "digital-twin" / "services" / "network_builder.py"
)

_spec = spec_from_file_location("_network_builder", _MODULE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Unable to load network builder from {_MODULE_PATH}")

_module = module_from_spec(_spec)
sys.modules[_spec.name] = _module
_spec.loader.exec_module(_module)

NetworkBuilder = _module.NetworkBuilder
NetworkState = _module.NetworkState
BusData = _module.BusData
LineData = _module.LineData
TransformerData = _module.TransformerData
GeneratorData = _module.GeneratorData
LoadData = _module.LoadData
ExternalGridData = _module.ExternalGridData
BusType = _module.BusType

__all__ = [
    "NetworkBuilder",
    "NetworkState",
    "BusData",
    "LineData",
    "TransformerData",
    "GeneratorData",
    "LoadData",
    "ExternalGridData",
    "BusType",
]
