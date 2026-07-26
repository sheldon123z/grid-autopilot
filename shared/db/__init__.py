"""
Shared database utilities.

This is the canonical database module for Grid AutoPilot.
It includes connection pooling, read-write split, async pool,
and unified database configuration.
"""

from .async_pool import (AsyncPoolConfig, apply_sql_schema, close_async_pool,
                         get_async_pool, get_pool_stats, init_async_pool)
from .config import DatabaseSettings, convert_database_url, get_database_url
from .connection_pool import (ConnectionPool, DatabasePoolConfig,
                              get_db_session, get_global_pool,
                              initialize_global_pool)
from .health import detect_slow_queries, get_db_health_report, warmup_pool
from .read_write_split import (DatabaseEndpoint, ReadWriteSplitConfig,
                               ReadWriteSplitPool, get_read_db, get_rw_pool,
                               get_write_db, initialize_rw_pool)
from .service_config import ServiceDatabaseConfig, create_db_lifespan

__all__ = [
    # Connection pool (SQLAlchemy sync)
    "ConnectionPool",
    "DatabasePoolConfig",
    "initialize_global_pool",
    "get_global_pool",
    "get_db_session",
    # Read-write split
    "ReadWriteSplitConfig",
    "ReadWriteSplitPool",
    "DatabaseEndpoint",
    "initialize_rw_pool",
    "get_rw_pool",
    "get_read_db",
    "get_write_db",
    # Async pool (asyncpg - preferred for async services)
    "AsyncPoolConfig",
    "get_async_pool",
    "get_pool_stats",
    "init_async_pool",
    "close_async_pool",
    "apply_sql_schema",
    # Database configuration
    "DatabaseSettings",
    "convert_database_url",
    "get_database_url",
    # Health checks
    "get_db_health_report",
    "detect_slow_queries",
    "warmup_pool",
    # Service-level config
    "ServiceDatabaseConfig",
    "create_db_lifespan",
]
