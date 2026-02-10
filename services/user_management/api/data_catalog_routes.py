"""
Data catalog API routes.

Exposes PostgreSQL schema introspection: tables, columns, indexes,
and table-level statistics from pg_stat_user_tables.

Permission requirement: admin:data_catalog (not enforced yet)
"""

import logging
import sys
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Ensure shared modules are importable
_project_root = Path(__file__).resolve().parents[3]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from shared.db.admin.catalog import (
    list_tables,
    get_table_columns,
    get_table_indexes,
    get_table_statistics,
)

router = APIRouter(prefix="/api/v1/admin/data-catalog", tags=["Data Catalog"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class TableInfo(BaseModel):
    table_name: str
    table_type: str
    estimated_row_count: int = 0


class TablesResponse(BaseModel):
    schema_name: str
    count: int
    tables: list[TableInfo]


class ColumnInfo(BaseModel):
    column_name: str
    data_type: str
    is_nullable: str
    column_default: Optional[str] = None
    character_maximum_length: Optional[int] = None
    ordinal_position: int


class ColumnsResponse(BaseModel):
    table_name: str
    count: int
    columns: list[ColumnInfo]


class IndexInfo(BaseModel):
    index_name: str
    is_unique: bool
    is_primary: bool
    index_definition: str


class IndexesResponse(BaseModel):
    table_name: str
    count: int
    indexes: list[IndexInfo]


class TableStatistics(BaseModel):
    seq_scan: Optional[int] = None
    seq_tup_read: Optional[int] = None
    idx_scan: Optional[int] = None
    idx_tup_fetch: Optional[int] = None
    n_tup_ins: Optional[int] = None
    n_tup_upd: Optional[int] = None
    n_tup_del: Optional[int] = None
    n_live_tup: Optional[int] = None
    n_dead_tup: Optional[int] = None
    last_vacuum: Optional[str] = None
    last_autovacuum: Optional[str] = None
    last_analyze: Optional[str] = None
    last_autoanalyze: Optional[str] = None
    table_size_bytes: Optional[int] = None
    index_size_bytes: Optional[int] = None
    total_size_bytes: Optional[int] = None


class TableStatisticsResponse(BaseModel):
    table_name: str
    statistics: TableStatistics


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

async def _get_raw_asyncpg():
    """Get a raw asyncpg connection via SQLAlchemy engine."""
    from database.connection import engine
    sa_conn = await engine.raw_connection()
    return sa_conn


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/tables", response_model=TablesResponse)
async def api_list_tables(
    schema: str = Query("public", description="Database schema name"),
):
    """List all tables in the specified schema with estimated row counts."""
    sa_conn = await _get_raw_asyncpg()
    try:
        raw = sa_conn.connection
        tables = await list_tables(raw, schema=schema)
        return TablesResponse(
            schema_name=schema,
            count=len(tables),
            tables=[TableInfo(**t) for t in tables],
        )
    finally:
        await sa_conn.close()


@router.get("/tables/{table_name}/columns", response_model=ColumnsResponse)
async def api_get_columns(
    table_name: str,
    schema: str = Query("public", description="Database schema name"),
):
    """Get column details for a specific table."""
    sa_conn = await _get_raw_asyncpg()
    try:
        raw = sa_conn.connection
        columns = await get_table_columns(raw, table_name, schema=schema)
        if not columns:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found in schema '{schema}'")
        return ColumnsResponse(
            table_name=table_name,
            count=len(columns),
            columns=[ColumnInfo(**c) for c in columns],
        )
    finally:
        await sa_conn.close()


@router.get("/tables/{table_name}/indexes", response_model=IndexesResponse)
async def api_get_indexes(
    table_name: str,
    schema: str = Query("public", description="Database schema name"),
):
    """Get index information for a specific table."""
    sa_conn = await _get_raw_asyncpg()
    try:
        raw = sa_conn.connection
        indexes = await get_table_indexes(raw, table_name, schema=schema)
        return IndexesResponse(
            table_name=table_name,
            count=len(indexes),
            indexes=[IndexInfo(**i) for i in indexes],
        )
    finally:
        await sa_conn.close()


@router.get("/tables/{table_name}/statistics", response_model=TableStatisticsResponse)
async def api_get_statistics(
    table_name: str,
    schema: str = Query("public", description="Database schema name"),
):
    """Get pg_stat_user_tables statistics and size info for a table."""
    sa_conn = await _get_raw_asyncpg()
    try:
        raw = sa_conn.connection
        stats = await get_table_statistics(raw, table_name, schema=schema)
        if not stats:
            raise HTTPException(status_code=404, detail=f"No statistics found for table '{table_name}'")

        # Convert datetime objects to strings for serialization
        for key in ("last_vacuum", "last_autovacuum", "last_analyze", "last_autoanalyze"):
            if stats.get(key) is not None:
                stats[key] = str(stats[key])

        return TableStatisticsResponse(
            table_name=table_name,
            statistics=TableStatistics(**stats),
        )
    finally:
        await sa_conn.close()
