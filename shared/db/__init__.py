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

__all__ = [
    # Connection pool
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
]
