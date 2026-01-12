"""Pytest configuration for ISDP autopilot unit tests."""

import sys
from pathlib import Path

AUTOPILOT_ROOT = Path(__file__).resolve().parents[4] / "services" / "isdp" / "autopilot"

if str(AUTOPILOT_ROOT) not in sys.path:
    sys.path.insert(0, str(AUTOPILOT_ROOT))
