"""
Pytest configuration for chat service tests.

This file ensures correct Python path setup for imports and re-exports
shared fixtures from the project-level conftest.
"""

import sys
from pathlib import Path

# Add the parent directory (services/isdp) to Python path
# so that 'chat' package can be imported properly
isdp_dir = Path(__file__).parent.parent.parent
if str(isdp_dir) not in sys.path:
    sys.path.insert(0, str(isdp_dir))

# Add project root for shared modules and test factories
project_root = Path(__file__).parent.parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

shared_dir = project_root / "shared"
if str(shared_dir) not in sys.path:
    sys.path.insert(0, str(shared_dir))
