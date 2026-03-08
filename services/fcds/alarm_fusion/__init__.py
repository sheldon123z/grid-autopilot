"""
FCDS Alarm Fusion Service.

This service provides alarm aggregation, correlation, and complex event processing
for the Fault Collaborative Decision System (FCDS).

Key capabilities:
- Alarm deduplication and enrichment
- Temporal and spatial correlation
- Alarm storm detection and aggregation
- Complex Event Processing (CEP) for pattern detection
- Real-time alarm streaming via WebSocket
"""

# NOTE: sys.path modification removed - PYTHONPATH is now set via environment
# variable in Docker/production. For local development, run from project root
# with PYTHONPATH=shared:services/fcds/alarm_fusion python main.py

__version__ = "1.0.0"


# Lazy imports to avoid import errors when PYTHONPATH is not set
def get_settings():
    """Get service settings (lazy import)."""
    from config import get_settings as _get_settings

    return _get_settings()


__all__ = [
    "get_settings",
    "__version__",
]
