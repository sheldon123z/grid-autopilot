"""Conftest for contract tests — provides user-management schema access."""

import importlib.util
import sys
from pathlib import Path

import pytest

# user-management directory uses a hyphen, so it can't be imported as a
# normal Python package.  We load schemas.py directly via importlib.
_SCHEMAS_PATH = (
    Path(__file__).resolve().parents[2]
    / "services"
    / "user-management"
    / "models"
    / "schemas.py"
)


@pytest.fixture(scope="session")
def user_schemas():
    """Import user-management/models/schemas.py without triggering database init."""
    mod_name = "user_mgmt_schemas"
    if mod_name in sys.modules:
        return sys.modules[mod_name]

    spec = importlib.util.spec_from_file_location(mod_name, str(_SCHEMAS_PATH))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod
