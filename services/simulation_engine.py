"""Compatibility wrapper for digital twin simulation engine imports."""

from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_MODULE_PATH = (
    Path(__file__).resolve().parent / "gmcp" / "digital-twin" / "services" / "simulation_engine.py"
)

_spec = spec_from_file_location("_simulation_engine", _MODULE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Unable to load simulation engine from {_MODULE_PATH}")

_module = module_from_spec(_spec)
sys.modules[_spec.name] = _module
_spec.loader.exec_module(_module)

SimulationEngine = _module.SimulationEngine
SimulationEvent = _module.SimulationEvent
SimulationFrame = _module.SimulationFrame
SimulationConfig = _module.SimulationConfig
SimulationStatus = _module.SimulationStatus
EventQueue = _module.EventQueue

__all__ = [
    "SimulationEngine",
    "SimulationEvent",
    "SimulationFrame",
    "SimulationConfig",
    "SimulationStatus",
    "EventQueue",
]
