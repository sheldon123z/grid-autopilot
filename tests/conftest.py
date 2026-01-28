# -*- coding: utf-8 -*-
"""
Pytest configuration for Grid AutoPilot tests.

Sets up Python path for shared modules and common fixtures.
"""

import sys
from pathlib import Path

# Add shared module path to sys.path
_project_root = Path(__file__).parents[1]
_shared_path = _project_root / "shared"
if str(_shared_path) not in sys.path:
    sys.path.insert(0, str(_shared_path))

# Also add project root for importing services
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))
