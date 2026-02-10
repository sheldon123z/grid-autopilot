"""
Database backup management module.

Provides utilities to trigger pg_dump backups, track backup status,
and list existing backup files. Backups are stored in a configurable
directory (default: /tmp/grid-autopilot-backups/).

This module is intentionally conservative:
- No automatic deletion of old backups (let ops decide)
- Subprocess calls use explicit argument lists (no shell=True)
- Backup filenames include timestamps to prevent overwrites
"""

import asyncio
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_BACKUP_DIR = "/tmp/grid-autopilot-backups"


@dataclass
class BackupRecord:
    """Tracks a single backup operation."""

    backup_id: str
    database: str
    filename: str
    status: str  # pending | running | completed | failed
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    size_bytes: Optional[int] = None
    error: Optional[str] = None
    format: str = "custom"  # custom | plain | directory


# In-memory registry of backup operations
_backup_registry: dict[str, BackupRecord] = {}


def get_backup_dir() -> Path:
    """Return the backup directory, creating it if needed."""
    backup_dir = Path(os.environ.get("BACKUP_DIR", DEFAULT_BACKUP_DIR))
    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def list_backups() -> list[BackupRecord]:
    """Return all tracked backup records, most recent first."""
    return sorted(
        _backup_registry.values(),
        key=lambda r: r.started_at or "",
        reverse=True,
    )


def get_backup(backup_id: str) -> Optional[BackupRecord]:
    """Return a specific backup record by ID."""
    return _backup_registry.get(backup_id)


async def trigger_backup(
    host: str = "localhost",
    port: int = 5432,
    user: str = "grid_user",
    database: str = "grid_autopilot",
    password: Optional[str] = None,
    fmt: str = "custom",
) -> BackupRecord:
    """
    Trigger an asynchronous pg_dump backup.

    Args:
        host: Database host
        port: Database port
        user: Database user
        database: Database name
        password: Database password (passed via PGPASSWORD env var)
        fmt: Backup format — custom (default), plain, or directory

    Returns:
        BackupRecord with initial status.
    """
    import uuid

    backup_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%d_%H%M%S")

    ext_map = {"custom": "dump", "plain": "sql", "directory": "dir"}
    ext = ext_map.get(fmt, "dump")
    filename = f"backup_{database}_{timestamp}_{backup_id}.{ext}"
    filepath = get_backup_dir() / filename

    record = BackupRecord(
        backup_id=backup_id,
        database=database,
        filename=filename,
        status="pending",
        started_at=now.isoformat(),
        format=fmt,
    )
    _backup_registry[backup_id] = record

    # Run pg_dump in background
    asyncio.create_task(_run_pg_dump(record, filepath, host, port, user, database, password, fmt))

    return record


async def _run_pg_dump(
    record: BackupRecord,
    filepath: Path,
    host: str,
    port: int,
    user: str,
    database: str,
    password: Optional[str],
    fmt: str,
) -> None:
    """Execute pg_dump as a subprocess and update the record."""
    record.status = "running"

    fmt_flag_map = {"custom": "-Fc", "plain": "-Fp", "directory": "-Fd"}
    fmt_flag = fmt_flag_map.get(fmt, "-Fc")

    cmd = [
        "pg_dump",
        "-h", host,
        "-p", str(port),
        "-U", user,
        fmt_flag,
        "-f", str(filepath),
        database,
    ]

    env = os.environ.copy()
    if password:
        env["PGPASSWORD"] = password

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()

        if proc.returncode == 0:
            record.status = "completed"
            record.completed_at = datetime.now(timezone.utc).isoformat()
            if filepath.exists():
                record.size_bytes = filepath.stat().st_size
            logger.info("Backup completed: %s (%s bytes)", record.filename, record.size_bytes)
        else:
            record.status = "failed"
            record.error = stderr.decode()[:500]
            record.completed_at = datetime.now(timezone.utc).isoformat()
            logger.error("Backup failed: %s — %s", record.filename, record.error)
    except FileNotFoundError:
        record.status = "failed"
        record.error = "pg_dump not found. Ensure PostgreSQL client tools are installed."
        record.completed_at = datetime.now(timezone.utc).isoformat()
        logger.error("pg_dump not found")
    except Exception as exc:
        record.status = "failed"
        record.error = str(exc)[:500]
        record.completed_at = datetime.now(timezone.utc).isoformat()
        logger.error("Backup error: %s", exc)
