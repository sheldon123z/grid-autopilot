"""
Data catalog module — introspect PostgreSQL schema via information_schema and pg_stat.

All functions accept a raw asyncpg connection and return plain dicts/lists
so callers (routes, CLI tools) are free to serialise however they like.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)


async def list_tables(
    conn,
    schema: str = "public",
) -> list[dict[str, Any]]:
    """
    List all user tables in the given schema.

    Returns list of dicts with keys:
        table_name, table_type, estimated_row_count
    """
    sql = """
        SELECT
            t.table_name,
            t.table_type,
            COALESCE(s.n_live_tup, 0) AS estimated_row_count
        FROM information_schema.tables t
        LEFT JOIN pg_stat_user_tables s
            ON s.schemaname = t.table_schema AND s.relname = t.table_name
        WHERE t.table_schema = $1
          AND t.table_type IN ('BASE TABLE', 'VIEW')
        ORDER BY t.table_name
    """
    rows = await conn.fetch(sql, schema)
    return [dict(r) for r in rows]


async def get_table_columns(
    conn,
    table_name: str,
    schema: str = "public",
) -> list[dict[str, Any]]:
    """
    Return column details for a specific table.

    Returns list of dicts with keys:
        column_name, data_type, is_nullable, column_default,
        character_maximum_length, ordinal_position
    """
    sql = """
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default,
            character_maximum_length,
            ordinal_position
        FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position
    """
    rows = await conn.fetch(sql, schema, table_name)
    return [dict(r) for r in rows]


async def get_table_indexes(
    conn,
    table_name: str,
    schema: str = "public",
) -> list[dict[str, Any]]:
    """
    Return indexes on a table.

    Returns list of dicts with keys:
        index_name, is_unique, is_primary, index_definition
    """
    sql = """
        SELECT
            i.relname AS index_name,
            ix.indisunique AS is_unique,
            ix.indisprimary AS is_primary,
            pg_get_indexdef(ix.indexrelid) AS index_definition
        FROM pg_index ix
        JOIN pg_class t ON t.oid = ix.indrelid
        JOIN pg_class i ON i.oid = ix.indexrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE n.nspname = $1 AND t.relname = $2
        ORDER BY i.relname
    """
    rows = await conn.fetch(sql, schema, table_name)
    return [dict(r) for r in rows]


async def get_table_statistics(
    conn,
    table_name: str,
    schema: str = "public",
) -> dict[str, Any]:
    """
    Return pg_stat_user_tables statistics for a table.

    Returns dict with keys:
        seq_scan, seq_tup_read, idx_scan, idx_tup_fetch,
        n_tup_ins, n_tup_upd, n_tup_del, n_live_tup, n_dead_tup,
        last_vacuum, last_autovacuum, last_analyze, last_autoanalyze,
        table_size_bytes, index_size_bytes, total_size_bytes
    """
    sql = """
        SELECT
            seq_scan,
            seq_tup_read,
            idx_scan,
            idx_tup_fetch,
            n_tup_ins,
            n_tup_upd,
            n_tup_del,
            n_live_tup,
            n_dead_tup,
            last_vacuum,
            last_autovacuum,
            last_analyze,
            last_autoanalyze
        FROM pg_stat_user_tables
        WHERE schemaname = $1 AND relname = $2
    """
    row = await conn.fetchrow(sql, schema, table_name)
    if not row:
        return {}

    result = dict(row)

    # Add size information
    size_sql = """
        SELECT
            pg_table_size($1::regclass) AS table_size_bytes,
            pg_indexes_size($1::regclass) AS index_size_bytes,
            pg_total_relation_size($1::regclass) AS total_size_bytes
    """
    qualified = f"{schema}.{table_name}"
    try:
        size_row = await conn.fetchrow(size_sql, qualified)
        if size_row:
            result.update(dict(size_row))
    except Exception:
        # Table might not exist or permission issue
        pass

    return result
