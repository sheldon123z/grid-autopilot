"""Helpers for importing the fault-assistant package with a hyphenated path."""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType


def _ensure_fault_assistant_package() -> str:
    package_name = "services.fcds.fault_assistant"
    if package_name in sys.modules:
        return package_name

    repo_root = Path(__file__).resolve().parents[2]
    package_path = repo_root / "services" / "fcds" / "fault-assistant"
    spec = importlib.util.spec_from_file_location(
        package_name,
        package_path / "__init__.py",
        submodule_search_locations=[str(package_path)],
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load fault-assistant package from {package_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[package_name] = module
    spec.loader.exec_module(module)
    return package_name


def load_fault_assistant_modules() -> dict[str, ModuleType]:
    """Load fault-assistant modules via importlib to bypass hyphenated folder names."""
    package_name = _ensure_fault_assistant_package()
    return {
        "semantic": importlib.import_module(f"{package_name}.aggregation.semantic"),
        "recommendation": importlib.import_module(f"{package_name}.recommendation.engine"),
        "service": importlib.import_module(f"{package_name}.service"),
        "models_alarm": importlib.import_module(f"{package_name}.models.alarm"),
    }
