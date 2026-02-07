"""
Shared database utilities.
"""

from .connection_pool import (
    ConnectionPool,
    DatabasePoolConfig,
    initialize_global_pool,
    get_global_pool,
    get_db_session,
)
from .read_write_split import (
    ReadWriteSplitConfig,
    ReadWriteSplitPool,
    DatabaseEndpoint,
    initialize_rw_pool,
    get_rw_pool,
    get_read_db,
    get_write_db,
)
from .async_pool import (
    AsyncPoolConfig,
    get_async_pool,
    get_pool_stats,
    init_async_pool,
    close_async_pool,
    apply_sql_schema,
)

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
]
