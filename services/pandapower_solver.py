"""Compatibility wrapper for PandaPower solver imports."""

from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_MODULE_PATH = (
    Path(__file__).resolve().parent / "gmcp" / "digital-twin" / "services" / "pandapower_solver.py"
)

_spec = spec_from_file_location("_pandapower_solver", _MODULE_PATH)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Unable to load PandaPower solver from {_MODULE_PATH}")

_module = module_from_spec(_spec)
sys.modules[_spec.name] = _module
_spec.loader.exec_module(_module)

PandaPowerSolver = _module.PandaPowerSolver
PowerFlowConfig = _module.PowerFlowConfig
PowerFlowResult = _module.PowerFlowResult
SolverType = _module.SolverType
ConvergenceStatus = _module.ConvergenceStatus
BusResult = _module.BusResult
LineResult = _module.LineResult
TransformerResult = _module.TransformerResult
GeneratorResult = _module.GeneratorResult

__all__ = [
    "PandaPowerSolver",
    "PowerFlowConfig",
    "PowerFlowResult",
    "SolverType",
    "ConvergenceStatus",
    "BusResult",
    "LineResult",
    "TransformerResult",
    "GeneratorResult",
]
