"""
Pytest configuration for chat service tests.

This file ensures correct Python path setup for imports.
"""

import sys
from pathlib import Path

# Add the parent directory (services/isdp) to Python path
# so that 'chat' package can be imported properly
isdp_dir = Path(__file__).parent.parent.parent
if str(isdp_dir) not in sys.path:
    sys.path.insert(0, str(isdp_dir))
