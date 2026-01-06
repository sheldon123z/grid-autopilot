"""Pytest configuration for chat service tests."""

import sys
from pathlib import Path

# Add chat service root to path for imports
CHAT_ROOT = Path(__file__).parent.parent.parent.parent / "services" / "isdp" / "chat"
if str(CHAT_ROOT) not in sys.path:
    sys.path.insert(0, str(CHAT_ROOT))
