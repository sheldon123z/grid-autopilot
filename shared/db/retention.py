"""
Data retention policy automation.

Provides configurable retention policies that automatically purge or
archive old rows from PostgreSQL tables.  Designed for async usage
with asyncpg pools.
"""

import logging
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Optional

import asyncpg

from .async_pool import get_async_pool

logger = logging.getLogger(__name__)


@dataclass
class RetentionPolicy:
    """Describes how long data should be kept in a specific table.

    Args:
        table: Fully-qualified table name (e.g. ``"public.audit_logs"``).
        timestamp_column: Column that holds the row creation timestamp.
        retention_period: Maximum age of rows to keep.
        batch_size: Number of rows to delete per batch to avoid long locks.
        archive_table: If set, rows are copied here before deletion.
    """

    table: str
    timestamp_column: str = "created_at"
    retention_period: timedelta = field(default_factory=lambda: timedelta(days=90))
    batch_size: int = 1000
    archive_table: Optional[str] = None


# ---------------------------------------------------------------------------
# Policy registry
# ---------------------------------------------------------------------------

_policies: dict[str, RetentionPolicy] = {}


def register_policy(policy: RetentionPolicy) -> None:
    """Register a retention policy (keyed by table name)."""
    _policies[policy.table] = policy
    logger.info(
        "Registered retention policy: %s (keep %s, batch=%d)",
        policy.table,
        policy.retention_period,
        policy.batch_size,
    )


def get_policy(table: str) -> Optional[RetentionPolicy]:
    """Return the policy for *table* or ``None``."""
    return _policies.get(table)


def list_policies() -> list[RetentionPolicy]:
    """Return all registered policies."""
    return list(_policies.values())


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------


async def apply_policy(
    policy: RetentionPolicy,
    pool: Optional[asyncpg.Pool] = None,
    dry_run: bool = False,
) -> int:
    """Apply a single retention policy, deleting (or archiving) expired rows.

    Deletes in batches of ``policy.batch_size`` to avoid holding long locks.

    Args:
        policy: The retention policy to apply.
        pool: asyncpg pool. Uses the global pool if ``None``.
        dry_run: If ``True``, only count rows that would be deleted.

    Returns:
        Total number of rows deleted (or that *would* be deleted in dry-run).
    """
    if pool is None:
        pool = get_async_pool()

    cutoff_interval = f"{int(policy.retention_period.total_seconds())} seconds"
    total_deleted = 0

    if dry_run:
        count_query = (
            f"SELECT COUNT(*) FROM {policy.table} "
            f"WHERE {policy.timestamp_column} < NOW() - INTERVAL '{cutoff_interval}'"
        )
        async with pool.acquire() as conn:
            count = await conn.fetchval(count_query)
        logger.info("[dry-run] %s: %d rows would be purged", policy.table, count)
        return count

    while True:
        async with pool.acquire() as conn:
            # Optional: archive before delete
            if policy.archive_table:
                archive_query = (
                    f"INSERT INTO {policy.archive_table} "
                    f"SELECT * FROM {policy.table} "
                    f"WHERE {policy.timestamp_column} < NOW() - INTERVAL '{cutoff_interval}' "
                    f"LIMIT {policy.batch_size} "
                    f"ON CONFLICT DO NOTHING"
                )
                await conn.execute(archive_query)

            delete_query = (
                f"DELETE FROM {policy.table} "
                f"WHERE ctid IN ("
                f"  SELECT ctid FROM {policy.table} "
                f"  WHERE {policy.timestamp_column} < NOW() - INTERVAL '{cutoff_interval}' "
                f"  LIMIT {policy.batch_size}"
                f")"
            )
            result = await conn.execute(delete_query)

        # asyncpg returns e.g. "DELETE 500"
        deleted = int(result.split()[-1]) if result else 0
        total_deleted += deleted

        if deleted < policy.batch_size:
            break

    if total_deleted > 0:
        logger.info(
            "Retention applied: %s — %d rows purged (cutoff=%s)",
            policy.table,
            total_deleted,
            cutoff_interval,
        )

    return total_deleted


async def apply_all_policies(
    pool: Optional[asyncpg.Pool] = None,
    dry_run: bool = False,
) -> dict[str, int]:
    """Apply every registered retention policy.

    Returns:
        Mapping of ``table_name -> rows_deleted``.
    """
    results: dict[str, int] = {}
    for policy in _policies.values():
        try:
            results[policy.table] = await apply_policy(policy, pool=pool, dry_run=dry_run)
        except Exception as exc:
            logger.error("Retention failed for %s: %s", policy.table, exc)
            results[policy.table] = -1
    return results


# ---------------------------------------------------------------------------
# Default policies (common tables)
# ---------------------------------------------------------------------------


def register_default_policies() -> None:
    """Register sensible default policies for common Grid AutoPilot tables.

    Services can call this at startup and then override individual policies
    as needed via ``register_policy()``.
    """
    defaults = [
        RetentionPolicy(
            table="audit_logs",
            retention_period=timedelta(days=180),
        ),
        RetentionPolicy(
            table="chat_messages",
            retention_period=timedelta(days=365),
        ),
        RetentionPolicy(
            table="task_executions",
            retention_period=timedelta(days=90),
        ),
        RetentionPolicy(
            table="execution_events",
            retention_period=timedelta(days=90),
        ),
    ]
    for p in defaults:
        register_policy(p)
