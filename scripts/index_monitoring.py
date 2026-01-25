#!/usr/bin/env python3
"""
Index Monitoring Script for User Management Service.

This script monitors and analyzes database index usage for the user-management service:
1. Index usage statistics (scans, tuples read/fetched)
2. Unused index detection
3. Index bloat analysis
4. Query plan analysis for key queries
5. Index recommendations

Usage:
    # Full index analysis
    python scripts/index_monitoring.py

    # Check for unused indexes
    python scripts/index_monitoring.py --check-unused

    # Analyze specific table indexes
    python scripts/index_monitoring.py --table users

    # Generate JSON report
    python scripts/index_monitoring.py --output index_report.json

    # Continuous monitoring mode
    python scripts/index_monitoring.py --monitor --interval 60

Tasks Covered:
    - 2.8.2.5 Test index performance improvement
    - 2.8.2.6 Monitor index usage statistics
"""

import argparse
import asyncio
import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@dataclass
class IndexStats:
    """Statistics for a single index."""

    schema_name: str
    table_name: str
    index_name: str
    index_scans: int
    index_tup_read: int
    index_tup_fetch: int
    index_size_bytes: int = 0
    index_size_pretty: str = ""
    is_unique: bool = False
    is_primary: bool = False
    columns: List[str] = field(default_factory=list)
    definition: str = ""


@dataclass
class TableStats:
    """Statistics for a table."""

    table_name: str
    total_size_bytes: int
    data_size_bytes: int
    index_size_bytes: int
    total_size_pretty: str = ""
    data_size_pretty: str = ""
    index_size_pretty: str = ""
    row_count: int = 0
    indexes: List[IndexStats] = field(default_factory=list)
    seq_scan_count: int = 0
    idx_scan_count: int = 0
    last_vacuum: Optional[datetime] = None
    last_analyze: Optional[datetime] = None


@dataclass
class QueryPlanAnalysis:
    """Analysis of a query execution plan."""

    query: str
    plan_type: str
    total_cost: float
    startup_cost: float
    rows_estimate: int
    actual_time_ms: Optional[float] = None
    uses_index: bool = False
    index_used: Optional[str] = None
    seq_scan: bool = False
    full_plan: str = ""
    recommendations: List[str] = field(default_factory=list)


@dataclass
class IndexMonitoringReport:
    """Complete index monitoring report."""

    timestamp: datetime
    database_url: str
    tables: List[TableStats]
    unused_indexes: List[IndexStats]
    index_recommendations: List[str]
    query_analyses: List[QueryPlanAnalysis]
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "database_url": self.database_url,
            "summary": self.summary,
            "tables": [
                {
                    "table_name": t.table_name,
                    "row_count": t.row_count,
                    "total_size": t.total_size_pretty,
                    "data_size": t.data_size_pretty,
                    "index_size": t.index_size_pretty,
                    "seq_scans": t.seq_scan_count,
                    "idx_scans": t.idx_scan_count,
                    "indexes": [
                        {
                            "name": idx.index_name,
                            "scans": idx.index_scans,
                            "tuples_read": idx.index_tup_read,
                            "tuples_fetch": idx.index_tup_fetch,
                            "size": idx.index_size_pretty,
                            "is_unique": idx.is_unique,
                            "columns": idx.columns,
                        }
                        for idx in t.indexes
                    ],
                }
                for t in self.tables
            ],
            "unused_indexes": [
                {
                    "table": idx.table_name,
                    "index": idx.index_name,
                    "size": idx.index_size_pretty,
                    "definition": idx.definition,
                }
                for idx in self.unused_indexes
            ],
            "recommendations": self.index_recommendations,
            "query_analyses": [
                {
                    "query": qa.query[:200],
                    "uses_index": qa.uses_index,
                    "index_used": qa.index_used,
                    "has_seq_scan": qa.seq_scan,
                    "total_cost": qa.total_cost,
                    "recommendations": qa.recommendations,
                }
                for qa in self.query_analyses
            ],
        }


class IndexMonitor:
    """Database index monitoring and analysis."""

    # Key queries to analyze for user management service
    KEY_QUERIES = [
        # Login query
        (
            "Login by username",
            """
            SELECT id, username, email, password_hash, is_active, organization_id
            FROM users
            WHERE username = 'admin' AND organization_id = 1
        """,
        ),
        # User list query
        (
            "User list with pagination",
            """
            SELECT id, username, email, full_name, is_active, created_at
            FROM users
            WHERE organization_id = 1 AND is_active = true
            ORDER BY created_at DESC
            LIMIT 20 OFFSET 0
        """,
        ),
        # Role lookup
        (
            "Role by slug",
            """
            SELECT id, name, slug, description
            FROM roles
            WHERE organization_id = 1 AND slug = 'admin'
        """,
        ),
        # Permission check
        (
            "User permissions",
            """
            SELECT DISTINCT p.id, p.name, p.action, p.resource
            FROM permissions p
            JOIN role_permissions rp ON p.id = rp.permission_id
            JOIN user_roles ur ON rp.role_id = ur.role_id
            WHERE ur.user_id = 1
        """,
        ),
        # Audit log query
        (
            "Audit logs",
            """
            SELECT id, action, resource, resource_id, user_id, created_at
            FROM audit_logs
            WHERE organization_id = 1
            ORDER BY created_at DESC
            LIMIT 50
        """,
        ),
    ]

    # User management tables to monitor
    USER_MANAGEMENT_TABLES = [
        "users",
        "roles",
        "permissions",
        "user_roles",
        "role_permissions",
        "organizations",
        "audit_logs",
    ]

    def __init__(
        self,
        database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
    ):
        self.database_url = database_url

    async def get_index_stats(self, table_filter: Optional[str] = None) -> List[IndexStats]:
        """Get index usage statistics from PostgreSQL."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        indexes: List[IndexStats] = []

        try:
            async with engine.connect() as conn:
                # Get index usage statistics
                query = text(
                    """
                    SELECT
                        s.schemaname,
                        s.relname AS table_name,
                        s.indexrelname AS index_name,
                        s.idx_scan,
                        s.idx_tup_read,
                        s.idx_tup_fetch,
                        pg_relation_size(s.indexrelid) AS index_size_bytes,
                        pg_size_pretty(pg_relation_size(s.indexrelid)) AS index_size_pretty,
                        i.indisunique,
                        i.indisprimary,
                        pg_get_indexdef(s.indexrelid) AS index_def
                    FROM pg_stat_user_indexes s
                    JOIN pg_index i ON s.indexrelid = i.indexrelid
                    WHERE s.schemaname = 'public'
                    ORDER BY s.relname, s.indexrelname
                """
                )

                result = await conn.execute(query)
                rows = result.fetchall()

                for row in rows:
                    table_name = row[1]

                    # Apply table filter if specified
                    if table_filter and table_filter.lower() not in table_name.lower():
                        continue

                    # Filter to user management tables
                    if table_name not in self.USER_MANAGEMENT_TABLES:
                        continue

                    # Extract column names from index definition
                    index_def = row[10] or ""
                    columns = self._extract_columns_from_def(index_def)

                    indexes.append(
                        IndexStats(
                            schema_name=row[0],
                            table_name=table_name,
                            index_name=row[2],
                            index_scans=row[3] or 0,
                            index_tup_read=row[4] or 0,
                            index_tup_fetch=row[5] or 0,
                            index_size_bytes=row[6] or 0,
                            index_size_pretty=row[7] or "0 bytes",
                            is_unique=row[8] or False,
                            is_primary=row[9] or False,
                            columns=columns,
                            definition=index_def,
                        )
                    )

        except Exception as e:
            logger.error(f"Failed to get index stats: {e}")
        finally:
            await engine.dispose()

        return indexes

    async def get_table_stats(self, table_filter: Optional[str] = None) -> List[TableStats]:
        """Get table statistics including sizes and scan counts."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        tables: List[TableStats] = []

        try:
            async with engine.connect() as conn:
                # Get table statistics
                query = text(
                    """
                    SELECT
                        t.relname AS table_name,
                        pg_total_relation_size(t.relid) AS total_size,
                        pg_relation_size(t.relid) AS data_size,
                        pg_indexes_size(t.relid) AS index_size,
                        pg_size_pretty(pg_total_relation_size(t.relid)) AS total_size_pretty,
                        pg_size_pretty(pg_relation_size(t.relid)) AS data_size_pretty,
                        pg_size_pretty(pg_indexes_size(t.relid)) AS index_size_pretty,
                        c.reltuples::bigint AS row_count,
                        s.seq_scan,
                        s.idx_scan,
                        s.last_vacuum,
                        s.last_analyze
                    FROM pg_catalog.pg_statio_user_tables t
                    JOIN pg_class c ON t.relname = c.relname
                    JOIN pg_stat_user_tables s ON t.relname = s.relname
                    WHERE t.schemaname = 'public'
                    ORDER BY pg_total_relation_size(t.relid) DESC
                """
                )

                result = await conn.execute(query)
                rows = result.fetchall()

                # Get all indexes
                all_indexes = await self.get_index_stats(table_filter)
                index_by_table: Dict[str, List[IndexStats]] = {}
                for idx in all_indexes:
                    if idx.table_name not in index_by_table:
                        index_by_table[idx.table_name] = []
                    index_by_table[idx.table_name].append(idx)

                for row in rows:
                    table_name = row[0]

                    if table_filter and table_filter.lower() not in table_name.lower():
                        continue

                    if table_name not in self.USER_MANAGEMENT_TABLES:
                        continue

                    tables.append(
                        TableStats(
                            table_name=table_name,
                            total_size_bytes=row[1] or 0,
                            data_size_bytes=row[2] or 0,
                            index_size_bytes=row[3] or 0,
                            total_size_pretty=row[4] or "0 bytes",
                            data_size_pretty=row[5] or "0 bytes",
                            index_size_pretty=row[6] or "0 bytes",
                            row_count=row[7] or 0,
                            seq_scan_count=row[8] or 0,
                            idx_scan_count=row[9] or 0,
                            last_vacuum=row[10],
                            last_analyze=row[11],
                            indexes=index_by_table.get(table_name, []),
                        )
                    )

        except Exception as e:
            logger.error(f"Failed to get table stats: {e}")
        finally:
            await engine.dispose()

        return tables

    async def analyze_query_plan(self, query: str, query_name: str) -> QueryPlanAnalysis:
        """Analyze the execution plan for a query."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        analysis = QueryPlanAnalysis(
            query=query_name,
            plan_type="unknown",
            total_cost=0.0,
            startup_cost=0.0,
            rows_estimate=0,
        )

        try:
            async with engine.connect() as conn:
                # Get query plan (EXPLAIN only, not ANALYZE to avoid modifying data)
                explain_query = text(f"EXPLAIN (FORMAT JSON) {query}")
                result = await conn.execute(explain_query)
                row = result.fetchone()

                if row:
                    plan_json = row[0]
                    if isinstance(plan_json, list) and len(plan_json) > 0:
                        plan = plan_json[0].get("Plan", {})

                        analysis.plan_type = plan.get("Node Type", "unknown")
                        analysis.total_cost = plan.get("Total Cost", 0.0)
                        analysis.startup_cost = plan.get("Startup Cost", 0.0)
                        analysis.rows_estimate = int(plan.get("Plan Rows", 0))

                        # Check for index usage
                        full_plan = json.dumps(plan_json, indent=2)
                        analysis.full_plan = full_plan

                        if "Index" in full_plan:
                            analysis.uses_index = True
                            # Extract index name
                            if "Index Name" in full_plan:
                                import re

                                match = re.search(r'"Index Name":\s*"([^"]+)"', full_plan)
                                if match:
                                    analysis.index_used = match.group(1)

                        if "Seq Scan" in full_plan:
                            analysis.seq_scan = True
                            if analysis.rows_estimate > 100:
                                analysis.recommendations.append(
                                    f"Sequential scan detected on large result set ({analysis.rows_estimate} rows). "
                                    "Consider adding an index."
                                )

        except Exception as e:
            logger.debug(f"Query plan analysis failed for {query_name}: {e}")
            analysis.recommendations.append(f"Could not analyze: {str(e)[:100]}")
        finally:
            await engine.dispose()

        return analysis

    def _extract_columns_from_def(self, index_def: str) -> List[str]:
        """Extract column names from index definition."""
        import re

        # Match columns inside parentheses, e.g., CREATE INDEX ... ON table (col1, col2)
        match = re.search(r"\(([^)]+)\)", index_def)
        if match:
            cols_str = match.group(1)
            # Clean up column names
            columns = [col.strip().split()[0] for col in cols_str.split(",")]
            return columns
        return []

    def find_unused_indexes(self, indexes: List[IndexStats]) -> List[IndexStats]:
        """Find indexes that have never been used."""
        unused = []
        for idx in indexes:
            # Skip primary keys and unique constraints (usually needed for integrity)
            if idx.is_primary:
                continue

            # An index with 0 scans since last stats reset is potentially unused
            if idx.index_scans == 0:
                unused.append(idx)

        return unused

    def generate_recommendations(
        self,
        tables: List[TableStats],
        unused_indexes: List[IndexStats],
        query_analyses: List[QueryPlanAnalysis],
    ) -> List[str]:
        """Generate index optimization recommendations."""
        recommendations = []

        # Check for tables with high sequential scan ratio
        for table in tables:
            total_scans = table.seq_scan_count + table.idx_scan_count
            if total_scans > 100:
                seq_ratio = table.seq_scan_count / total_scans
                if seq_ratio > 0.5 and table.row_count > 1000:
                    recommendations.append(
                        f"Table '{table.table_name}' has {seq_ratio:.1%} sequential scans. "
                        f"Consider adding indexes for frequently queried columns."
                    )

        # Warn about unused indexes
        if unused_indexes:
            total_size = sum(idx.index_size_bytes for idx in unused_indexes)
            recommendations.append(
                f"Found {len(unused_indexes)} unused indexes consuming "
                f"{total_size / 1024 / 1024:.2f} MB. Consider removing if not needed."
            )

        # Check index-to-data ratio
        for table in tables:
            if table.data_size_bytes > 0:
                ratio = table.index_size_bytes / table.data_size_bytes
                if ratio > 2.0:
                    recommendations.append(
                        f"Table '{table.table_name}' has high index/data ratio ({ratio:.1f}x). "
                        "Review if all indexes are necessary."
                    )

        # Check for missing ANALYZE
        for table in tables:
            if table.last_analyze is None:
                recommendations.append(
                    f"Table '{table.table_name}' has never been analyzed. "
                    "Run ANALYZE to update statistics."
                )

        # Recommendations from query analysis
        for qa in query_analyses:
            recommendations.extend(qa.recommendations)

        return recommendations

    async def generate_report(
        self,
        table_filter: Optional[str] = None,
        analyze_queries: bool = True,
    ) -> IndexMonitoringReport:
        """Generate a complete index monitoring report."""
        logger.info("Collecting table statistics...")
        tables = await self.get_table_stats(table_filter)

        logger.info("Collecting index statistics...")
        all_indexes = await self.get_index_stats(table_filter)

        logger.info("Finding unused indexes...")
        unused_indexes = self.find_unused_indexes(all_indexes)

        # Analyze key queries
        query_analyses: List[QueryPlanAnalysis] = []
        if analyze_queries:
            logger.info("Analyzing query plans...")
            for name, query in self.KEY_QUERIES:
                analysis = await self.analyze_query_plan(query, name)
                query_analyses.append(analysis)

        # Generate recommendations
        recommendations = self.generate_recommendations(tables, unused_indexes, query_analyses)

        # Build summary
        total_index_size = sum(t.index_size_bytes for t in tables)
        total_data_size = sum(t.data_size_bytes for t in tables)
        total_rows = sum(t.row_count for t in tables)

        summary = {
            "total_tables": len(tables),
            "total_indexes": len(all_indexes),
            "unused_indexes": len(unused_indexes),
            "total_rows": total_rows,
            "total_data_size_mb": round(total_data_size / 1024 / 1024, 2),
            "total_index_size_mb": round(total_index_size / 1024 / 1024, 2),
            "queries_analyzed": len(query_analyses),
            "queries_using_indexes": sum(1 for qa in query_analyses if qa.uses_index),
            "recommendations_count": len(recommendations),
        }

        return IndexMonitoringReport(
            timestamp=datetime.now(),
            database_url=self.database_url.split("@")[-1],  # Hide credentials
            tables=tables,
            unused_indexes=unused_indexes,
            index_recommendations=recommendations,
            query_analyses=query_analyses,
            summary=summary,
        )

    def print_report(self, report: IndexMonitoringReport):
        """Print formatted report to console."""
        print("\n" + "=" * 80)
        print("INDEX MONITORING REPORT - User Management Service")
        print("=" * 80)
        print(f"Timestamp: {report.timestamp.isoformat()}")
        print(f"Database: {report.database_url}")
        print()

        # Summary
        print("SUMMARY")
        print("-" * 40)
        s = report.summary
        print(f"  Tables monitored: {s.get('total_tables', 0)}")
        print(f"  Total indexes: {s.get('total_indexes', 0)}")
        print(f"  Unused indexes: {s.get('unused_indexes', 0)}")
        print(f"  Total rows: {s.get('total_rows', 0):,}")
        print(f"  Data size: {s.get('total_data_size_mb', 0):.2f} MB")
        print(f"  Index size: {s.get('total_index_size_mb', 0):.2f} MB")
        print()

        # Table statistics
        print("TABLE STATISTICS")
        print("-" * 80)
        print(
            f"{'Table':<20} {'Rows':<12} {'Data':<12} {'Indexes':<12} {'Seq Scans':<12} {'Idx Scans':<12}"
        )
        print("-" * 80)

        for table in sorted(report.tables, key=lambda t: t.row_count, reverse=True):
            print(
                f"{table.table_name:<20} "
                f"{table.row_count:<12,} "
                f"{table.data_size_pretty:<12} "
                f"{table.index_size_pretty:<12} "
                f"{table.seq_scan_count:<12,} "
                f"{table.idx_scan_count:<12,}"
            )
        print()

        # Index usage
        print("INDEX USAGE STATISTICS")
        print("-" * 80)
        print(f"{'Table':<20} {'Index':<35} {'Scans':<12} {'Size':<12}")
        print("-" * 80)

        for table in report.tables:
            for idx in sorted(table.indexes, key=lambda i: i.index_scans, reverse=True):
                marker = "*" if idx.index_scans == 0 and not idx.is_primary else " "
                print(
                    f"{marker}{table.table_name:<19} "
                    f"{idx.index_name:<35} "
                    f"{idx.index_scans:<12,} "
                    f"{idx.index_size_pretty:<12}"
                )
        print("* = unused index (0 scans)")
        print()

        # Unused indexes
        if report.unused_indexes:
            print("UNUSED INDEXES")
            print("-" * 40)
            for idx in report.unused_indexes:
                print(f"  {idx.table_name}.{idx.index_name} ({idx.index_size_pretty})")
            print()

        # Query analysis
        if report.query_analyses:
            print("QUERY PLAN ANALYSIS")
            print("-" * 80)
            for qa in report.query_analyses:
                status = "[IDX]" if qa.uses_index else "[SEQ]"
                print(f"{status} {qa.query}")
                if qa.index_used:
                    print(f"      Index used: {qa.index_used}")
                if qa.seq_scan:
                    print("      WARNING: Sequential scan detected")
                print(f"      Cost: {qa.total_cost:.2f}, Est. rows: {qa.rows_estimate}")
            print()

        # Recommendations
        if report.index_recommendations:
            print("RECOMMENDATIONS")
            print("-" * 40)
            for i, rec in enumerate(report.index_recommendations, 1):
                print(f"  {i}. {rec}")
        else:
            print("RECOMMENDATIONS")
            print("-" * 40)
            print("  No recommendations - indexes are well optimized.")
        print()

        print("=" * 80)

    async def monitor_continuous(self, interval_seconds: int = 60):
        """Run continuous monitoring."""
        logger.info(f"Starting continuous monitoring (interval: {interval_seconds}s)")
        logger.info("Press Ctrl+C to stop")

        iteration = 0
        try:
            while True:
                iteration += 1
                logger.info(f"\n--- Monitoring iteration {iteration} ---")

                report = await self.generate_report(analyze_queries=False)

                # Print compact summary
                s = report.summary
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] "
                    f"Tables: {s.get('total_tables', 0)}, "
                    f"Indexes: {s.get('total_indexes', 0)}, "
                    f"Unused: {s.get('unused_indexes', 0)}, "
                    f"Data: {s.get('total_data_size_mb', 0):.1f}MB, "
                    f"Index: {s.get('total_index_size_mb', 0):.1f}MB"
                )

                # Show any critical issues
                if report.unused_indexes:
                    print(f"  WARNING: {len(report.unused_indexes)} unused indexes detected")

                await asyncio.sleep(interval_seconds)

        except KeyboardInterrupt:
            logger.info("\nMonitoring stopped.")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Monitor database indexes for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                           # Full analysis
  %(prog)s --table users             # Analyze users table only
  %(prog)s --check-unused            # List unused indexes
  %(prog)s --output report.json      # Save JSON report
  %(prog)s --monitor --interval 30   # Continuous monitoring
        """,
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        help="Database connection URL",
    )
    parser.add_argument(
        "--table",
        type=str,
        help="Filter to specific table",
    )
    parser.add_argument(
        "--check-unused",
        action="store_true",
        help="Only show unused indexes",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file for JSON report",
    )
    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Enable continuous monitoring mode",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Monitoring interval in seconds (default: 60)",
    )
    parser.add_argument(
        "--no-query-analysis",
        action="store_true",
        help="Skip query plan analysis",
    )

    args = parser.parse_args()

    # Check for required packages
    try:
        from sqlalchemy.ext.asyncio import create_async_engine  # noqa: F401
    except ImportError:
        logger.error(
            "SQLAlchemy async is required. Install with: pip install sqlalchemy[asyncio] asyncpg"
        )
        return 1

    monitor = IndexMonitor(database_url=args.database_url)

    if args.monitor:
        await monitor.monitor_continuous(args.interval)
        return 0

    # Generate report
    logger.info("Generating index monitoring report...")
    report = await monitor.generate_report(
        table_filter=args.table,
        analyze_queries=not args.no_query_analysis,
    )

    if args.check_unused:
        # Only show unused indexes
        print("\n" + "=" * 60)
        print("UNUSED INDEXES")
        print("=" * 60)
        if report.unused_indexes:
            print(f"{'Table':<20} {'Index':<35} {'Size':<12}")
            print("-" * 60)
            for idx in report.unused_indexes:
                print(f"{idx.table_name:<20} {idx.index_name:<35} {idx.index_size_pretty:<12}")
            print()
            print(f"Total: {len(report.unused_indexes)} unused indexes")
        else:
            print("No unused indexes found.")
        print("=" * 60)
    else:
        # Print full report
        monitor.print_report(report)

    # Save JSON report if requested
    if args.output:
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump(report.to_dict(), f, indent=2)
        logger.info(f"Report saved to: {output_path}")

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
