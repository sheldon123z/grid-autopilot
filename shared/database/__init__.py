"""
Shared database configuration module.

Provides unified database configuration for all Grid AutoPilot services.
"""

from .config import DatabaseSettings, get_database_url

__all__ = ["DatabaseSettings", "get_database_url"]
