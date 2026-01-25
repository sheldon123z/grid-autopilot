"""Pytest configuration for FCDS service tests."""

import sys
from pathlib import Path
import importlib.util

# Add FCDS services to path for imports
FCDS_ROOT = Path(__file__).parent.parent.parent.parent / "services" / "fcds"

# Add diagnosis service - need to add parent and create package structure
DIAGNOSIS_ROOT = FCDS_ROOT / "diagnosis"
if str(DIAGNOSIS_ROOT) not in sys.path:
    sys.path.insert(0, str(DIAGNOSIS_ROOT))


# Since diagnosis_engine uses relative imports, we need a different approach
# Import the modules as standalone modules from their directories
def load_module_from_path(module_name: str, file_path: Path):
    """Load a Python module from a file path."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec and spec.loader:
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    return None


# Pre-load the diagnosis modules in correct order to avoid relative import issues
try:
    # Load fault_classifier first (no relative imports)
    load_module_from_path("fault_classifier", DIAGNOSIS_ROOT / "fault_classifier.py")

    # Load fault_locator (no relative imports)
    load_module_from_path("fault_locator", DIAGNOSIS_ROOT / "fault_locator.py")

    # Load neural_symbolic
    load_module_from_path("neural_symbolic", DIAGNOSIS_ROOT / "neural_symbolic.py")

    # Now we can modify diagnosis_engine to use absolute imports
except Exception as e:
    print(f"Warning: Could not pre-load diagnosis modules: {e}")
