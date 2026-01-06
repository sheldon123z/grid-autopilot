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

from .config import AlarmConfig, CEPConfig, ServiceSettings, get_settings

__version__ = "1.0.0"
__all__ = [
    "AlarmConfig",
    "CEPConfig",
    "ServiceSettings",
    "get_settings",
]
