"""
Data quality monitoring API routes.

Provides endpoints for null-rate analysis, duplicate detection,
and foreign key integrity checks. Intended for admin dashboards.

Permission requirement: admin:data_quality (not enforced yet)
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/data-quality", tags=["Data Quality"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class ColumnNullRate(BaseModel):
    column_name: str
    total_rows: int
    null_count: int
    null_rate: float = Field(description="Percentage 0-100")


class NullRateResponse(BaseModel):
    table_name: str
    columns: list[ColumnNullRate]


class DuplicateInfo(BaseModel):
    column_name: str
    total_rows: int
    distinct_count: int
    duplicate_count: int
    duplicate_rate: float = Field(description="Percentage 0-100")


class DuplicateResponse(BaseModel):
    table_name: str
    columns: list[DuplicateInfo]


class ForeignKeyCheck(BaseModel):
    constraint_name: str
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    orphan_count: int
    status: str = Field(description="ok | violation")


class ForeignKeyResponse(BaseModel):
    schema_name: str
    count: int
    violations: int
    checks: list[ForeignKeyCheck]


class OverallQuality(BaseModel):
    table_name: str
    total_rows: int
    columns_with_nulls: int
    total_columns: int
    avg_null_rate: float
    quality_score: float = Field(description="0-100, higher is better")


class QualityOverviewResponse(BaseModel):
    tables: list[OverallQuality]


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


async def _get_raw():
    from database.connection import engine

    return await engine.raw_connection()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/null-rates/{table_name}", response_model=NullRateResponse)
async def get_null_rates(table_name: str):
    """
    Compute null rate for each column in a table.
    """
    sa_conn = await _get_raw()
    try:
        raw = sa_conn.connection

        # Get column names
        cols = await raw.fetch(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = $1 ORDER BY ordinal_position",
            table_name,
        )
        if not cols:
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")

        # Get total row count
        total = await raw.fetchval(f'SELECT count(*) FROM "{table_name}"')

        results = []
        for col_row in cols:
            col = col_row["column_name"]
            null_count = await raw.fetchval(
                f'SELECT count(*) FROM "{table_name}" WHERE "{col}" IS NULL'
            )
            rate = round(null_count / max(total, 1) * 100, 2)
            results.append(
                ColumnNullRate(
                    column_name=col,
                    total_rows=total,
                    null_count=null_count,
                    null_rate=rate,
                )
            )

        return NullRateResponse(table_name=table_name, columns=results)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Null rate check failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        await sa_conn.close()


@router.get("/duplicates/{table_name}", response_model=DuplicateResponse)
async def get_duplicates(
    table_name: str,
    columns: str | None = Query(None, description="Comma-separated column names to check"),
):
    """
    Compute duplicate rate for specified columns (or all columns) in a table.
    """
    sa_conn = await _get_raw()
    try:
        raw = sa_conn.connection

        if columns:
            col_names = [c.strip() for c in columns.split(",")]
        else:
            rows = await raw.fetch(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = $1 ORDER BY ordinal_position",
                table_name,
            )
            if not rows:
                raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")
            col_names = [r["column_name"] for r in rows]

        total = await raw.fetchval(f'SELECT count(*) FROM "{table_name}"')

        results = []
        for col in col_names:
            distinct = await raw.fetchval(f'SELECT count(DISTINCT "{col}") FROM "{table_name}"')
            dup_count = total - distinct
            dup_rate = round(dup_count / max(total, 1) * 100, 2)
            results.append(
                DuplicateInfo(
                    column_name=col,
                    total_rows=total,
                    distinct_count=distinct,
                    duplicate_count=dup_count,
                    duplicate_rate=dup_rate,
                )
            )

        return DuplicateResponse(table_name=table_name, columns=results)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Duplicate check failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        await sa_conn.close()


@router.get("/foreign-keys", response_model=ForeignKeyResponse)
async def check_foreign_key_integrity(
    schema: str = Query("public", description="Database schema"),
):
    """
    Check all foreign key constraints for orphan records.

    For each FK, counts rows in the source table that reference
    non-existent rows in the target table.
    """
    sa_conn = await _get_raw()
    try:
        raw = sa_conn.connection

        # Get all foreign key constraints
        fk_sql = """
            SELECT
                tc.constraint_name,
                tc.table_name AS source_table,
                kcu.column_name AS source_column,
                ccu.table_name AS target_table,
                ccu.column_name AS target_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
                AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
                ON ccu.constraint_name = tc.constraint_name
                AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_schema = $1
            ORDER BY tc.table_name, tc.constraint_name
        """
        fk_rows = await raw.fetch(fk_sql, schema)

        checks = []
        violation_count = 0

        for fk in fk_rows:
            src_table = fk["source_table"]
            src_col = fk["source_column"]
            tgt_table = fk["target_table"]
            tgt_col = fk["target_column"]

            orphan_sql = (
                f'SELECT count(*) FROM "{src_table}" s '
                f'LEFT JOIN "{tgt_table}" t ON s."{src_col}" = t."{tgt_col}" '
                f'WHERE s."{src_col}" IS NOT NULL AND t."{tgt_col}" IS NULL'
            )
            try:
                orphan_count = await raw.fetchval(orphan_sql)
            except Exception:
                orphan_count = -1  # indicate error

            status = "ok" if orphan_count == 0 else "violation"
            if orphan_count > 0:
                violation_count += 1

            checks.append(
                ForeignKeyCheck(
                    constraint_name=fk["constraint_name"],
                    source_table=src_table,
                    source_column=src_col,
                    target_table=tgt_table,
                    target_column=tgt_col,
                    orphan_count=max(orphan_count, 0),
                    status=status,
                )
            )

        return ForeignKeyResponse(
            schema_name=schema,
            count=len(checks),
            violations=violation_count,
            checks=checks,
        )
    except Exception as exc:
        logger.error("FK integrity check failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        await sa_conn.close()


@router.get("/overview", response_model=QualityOverviewResponse)
async def get_quality_overview():
    """
    Quick quality overview for all tables: row counts, null rates, quality score.
    """
    sa_conn = await _get_raw()
    try:
        raw = sa_conn.connection

        tables = await raw.fetch(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY table_name"
        )

        results = []
        for t in tables:
            tname = t["table_name"]
            try:
                total = await raw.fetchval(f'SELECT count(*) FROM "{tname}"')
                if total == 0:
                    results.append(
                        OverallQuality(
                            table_name=tname,
                            total_rows=0,
                            columns_with_nulls=0,
                            total_columns=0,
                            avg_null_rate=0.0,
                            quality_score=100.0,
                        )
                    )
                    continue

                cols = await raw.fetch(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = 'public' AND table_name = $1",
                    tname,
                )
                total_cols = len(cols)
                cols_with_nulls = 0
                null_rates = []

                for c in cols:
                    cn = c["column_name"]
                    nc = await raw.fetchval(f'SELECT count(*) FROM "{tname}" WHERE "{cn}" IS NULL')
                    rate = nc / total * 100
                    null_rates.append(rate)
                    if nc > 0:
                        cols_with_nulls += 1

                avg_null = sum(null_rates) / len(null_rates) if null_rates else 0
                quality = max(0, 100 - avg_null)

                results.append(
                    OverallQuality(
                        table_name=tname,
                        total_rows=total,
                        columns_with_nulls=cols_with_nulls,
                        total_columns=total_cols,
                        avg_null_rate=round(avg_null, 2),
                        quality_score=round(quality, 2),
                    )
                )
            except Exception as exc:
                logger.warning("Quality check skipped for %s: %s", tname, exc)

        return QualityOverviewResponse(tables=results)
    except Exception as exc:
        logger.error("Quality overview failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        await sa_conn.close()
