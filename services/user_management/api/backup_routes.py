"""
Database backup management API routes.

Provides endpoints to trigger pg_dump backups, check backup status,
and list existing backups. Intended for admin use.

Permission requirement: admin:backup (not enforced yet)
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Ensure shared modules are importable
_project_root = Path(__file__).resolve().parents[3]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from shared.db.admin.backup_manager import (get_backup, get_backup_dir,
                                            list_backups, trigger_backup)

router = APIRouter(prefix="/api/v1/admin/backup", tags=["Database Backup"])


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------


class TriggerBackupRequest(BaseModel):
    format: str = Field("custom", description="Backup format: custom | plain | directory")


class BackupStatusResponse(BaseModel):
    backup_id: str
    database: str
    filename: str
    status: str
    started_at: str | None = None
    completed_at: str | None = None
    size_bytes: int | None = None
    error: str | None = None
    format: str = "custom"


class BackupListResponse(BaseModel):
    backup_dir: str
    count: int
    backups: list[BackupStatusResponse]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/trigger", response_model=BackupStatusResponse, status_code=202)
async def api_trigger_backup(body: TriggerBackupRequest = TriggerBackupRequest()):
    """
    Trigger an asynchronous database backup using pg_dump.

    The backup runs in the background. Use GET /status/{backup_id} to track progress.
    """
    from config import settings

    # Parse database connection info from DATABASE_URL
    db_url = settings.DATABASE_URL
    host, port, user, password, database = _parse_db_url(db_url)

    record = await trigger_backup(
        host=host,
        port=port,
        user=user,
        database=database,
        password=password,
        fmt=body.format,
    )
    return BackupStatusResponse(
        backup_id=record.backup_id,
        database=record.database,
        filename=record.filename,
        status=record.status,
        started_at=record.started_at,
        format=record.format,
    )


@router.get("/status/{backup_id}", response_model=BackupStatusResponse)
async def api_backup_status(backup_id: str):
    """Get the status of a specific backup operation."""
    record = get_backup(backup_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Backup '{backup_id}' not found")
    return BackupStatusResponse(
        backup_id=record.backup_id,
        database=record.database,
        filename=record.filename,
        status=record.status,
        started_at=record.started_at,
        completed_at=record.completed_at,
        size_bytes=record.size_bytes,
        error=record.error,
        format=record.format,
    )


@router.get("/list", response_model=BackupListResponse)
async def api_list_backups():
    """List all tracked backup operations."""
    records = list_backups()
    return BackupListResponse(
        backup_dir=str(get_backup_dir()),
        count=len(records),
        backups=[
            BackupStatusResponse(
                backup_id=r.backup_id,
                database=r.database,
                filename=r.filename,
                status=r.status,
                started_at=r.started_at,
                completed_at=r.completed_at,
                size_bytes=r.size_bytes,
                error=r.error,
                format=r.format,
            )
            for r in records
        ],
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse_db_url(url: str) -> tuple[str, int, str, str | None, str]:
    """Parse host, port, user, password, database from a SQLAlchemy URL."""
    from urllib.parse import urlparse

    # Strip the +asyncpg driver suffix for parsing
    clean = url.replace("postgresql+asyncpg://", "postgresql://")
    parsed = urlparse(clean)
    return (
        parsed.hostname or "localhost",
        parsed.port or 5432,
        parsed.username or "grid_user",
        parsed.password,
        (parsed.path or "/grid_autopilot").lstrip("/"),
    )
