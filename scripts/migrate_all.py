"""
Unified migration management tool for all Grid AutoPilot services.

Discovers and executes database migrations across all microservices,
supporting both Alembic-based (user_management, digital_twin) and
raw SQL migrations (chat service).

Usage:
    python scripts/migrate_all.py status          # Show migration status
    python scripts/migrate_all.py run             # Run all pending migrations
    python scripts/migrate_all.py run --service chat  # Run for a specific service
    python scripts/migrate_all.py list            # List discovered migration sources
"""

import argparse
import asyncio
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class MigrationSource:
    """Describes a single migration source within the project."""

    service_name: str
    kind: str  # "alembic" or "sql"
    path: Path
    alembic_ini: Optional[Path] = None
    sql_files: list[Path] = field(default_factory=list)


def discover_sources() -> list[MigrationSource]:
    """Walk the project tree and discover all migration sources."""
    sources: list[MigrationSource] = []

    # Alembic-based services
    for ini_path in sorted(PROJECT_ROOT.rglob("alembic.ini")):
        service_dir = ini_path.parent
        service_name = _service_name_from_path(service_dir)
        sources.append(
            MigrationSource(
                service_name=service_name,
                kind="alembic",
                path=service_dir,
                alembic_ini=ini_path,
            )
        )

    # SQL-based migration directories
    for migrations_dir in sorted(PROJECT_ROOT.rglob("migrations")):
        if not migrations_dir.is_dir():
            continue
        sql_files = sorted(migrations_dir.glob("*.sql"))
        if not sql_files:
            continue
        # Skip if already covered by alembic (alembic/versions/)
        if "alembic" in str(migrations_dir):
            continue
        service_name = _service_name_from_path(migrations_dir.parent)
        sources.append(
            MigrationSource(
                service_name=service_name,
                kind="sql",
                path=migrations_dir,
                sql_files=sql_files,
            )
        )

    return sources


def _service_name_from_path(path: Path) -> str:
    """Derive a human-readable service name from a filesystem path."""
    try:
        rel = path.relative_to(PROJECT_ROOT / "services")
        parts = rel.parts
        # e.g. ("isdp", "chat", "database") -> "isdp/chat"
        return "/".join(parts[:2]) if len(parts) >= 2 else str(rel)
    except ValueError:
        return str(path.relative_to(PROJECT_ROOT))


# ---------------------------------------------------------------------------
# Alembic helpers
# ---------------------------------------------------------------------------


def alembic_status(source: MigrationSource) -> str:
    """Return ``alembic current`` output for a service."""
    result = subprocess.run(
        ["alembic", "current"],
        cwd=str(source.path),
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or result.stderr.strip()


def alembic_upgrade(source: MigrationSource, revision: str = "head") -> bool:
    """Run ``alembic upgrade`` and return success."""
    logger.info("[%s] Running alembic upgrade %s", source.service_name, revision)
    result = subprocess.run(
        ["alembic", "upgrade", revision],
        cwd=str(source.path),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        logger.error("[%s] alembic upgrade failed:\n%s", source.service_name, result.stderr)
        return False
    logger.info("[%s] alembic upgrade OK", source.service_name)
    return True


# ---------------------------------------------------------------------------
# SQL migration helpers
# ---------------------------------------------------------------------------


async def sql_migrate(source: MigrationSource, dsn: str) -> bool:
    """Apply raw SQL migration files sequentially against *dsn*.

    A simple ``_migrations_applied`` tracking table is used to avoid
    re-applying files.
    """
    try:
        import asyncpg
    except ImportError:
        logger.error("asyncpg is required for SQL migrations. pip install asyncpg")
        return False

    conn = await asyncpg.connect(dsn)
    try:
        # Ensure tracking table exists
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS _migrations_applied (
                filename TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        applied = {
            row["filename"]
            for row in await conn.fetch("SELECT filename FROM _migrations_applied")
        }

        pending = [f for f in source.sql_files if f.name not in applied]
        if not pending:
            logger.info("[%s] No pending SQL migrations", source.service_name)
            return True

        for sql_file in pending:
            logger.info("[%s] Applying %s", source.service_name, sql_file.name)
            sql = sql_file.read_text()
            await conn.execute(sql)
            await conn.execute(
                "INSERT INTO _migrations_applied (filename) VALUES ($1)",
                sql_file.name,
            )
            logger.info("[%s] Applied %s", source.service_name, sql_file.name)

        return True
    except Exception as exc:
        logger.error("[%s] SQL migration failed: %s", source.service_name, exc)
        return False
    finally:
        await conn.close()


def sql_status(source: MigrationSource) -> str:
    """Return a summary of SQL migration files."""
    return f"{len(source.sql_files)} SQL files in {source.path}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def cmd_list(args, sources: list[MigrationSource]):
    """List discovered migration sources."""
    for src in sources:
        print(f"  [{src.kind:7s}] {src.service_name:30s} {src.path}")


def cmd_status(args, sources: list[MigrationSource]):
    """Show migration status for each source."""
    filtered = _filter_sources(sources, args.service)
    for src in filtered:
        print(f"\n=== {src.service_name} ({src.kind}) ===")
        if src.kind == "alembic":
            print(alembic_status(src))
        else:
            print(sql_status(src))


def cmd_run(args, sources: list[MigrationSource]):
    """Run pending migrations."""
    filtered = _filter_sources(sources, args.service)
    dsn = args.dsn or os.environ.get(
        "DATABASE_URL",
        "postgresql://grid_user:grid_password_change_me@localhost:5432/grid_autopilot",
    )
    ok = True
    for src in filtered:
        if src.kind == "alembic":
            if not alembic_upgrade(src):
                ok = False
        else:
            if not asyncio.run(sql_migrate(src, dsn)):
                ok = False
    if not ok:
        logger.error("Some migrations failed")
        sys.exit(1)
    logger.info("All migrations completed successfully")


def _filter_sources(
    sources: list[MigrationSource], service: Optional[str]
) -> list[MigrationSource]:
    if service is None:
        return sources
    return [s for s in sources if service in s.service_name]


def main():
    parser = argparse.ArgumentParser(
        description="Unified migration management for Grid AutoPilot services",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List discovered migration sources")

    sp_status = sub.add_parser("status", help="Show migration status")
    sp_status.add_argument("--service", help="Filter by service name substring")

    sp_run = sub.add_parser("run", help="Run pending migrations")
    sp_run.add_argument("--service", help="Filter by service name substring")
    sp_run.add_argument("--dsn", help="Override PostgreSQL DSN for SQL migrations")

    args = parser.parse_args()
    sources = discover_sources()

    handlers = {
        "list": cmd_list,
        "status": cmd_status,
        "run": cmd_run,
    }
    handlers[args.command](args, sources)


if __name__ == "__main__":
    main()
