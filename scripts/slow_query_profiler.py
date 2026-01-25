#!/usr/bin/env python3
"""
Slow Query Profiler for User Management Service.

This script identifies and analyzes slow queries using PostgreSQL's
pg_stat_statements extension or query logging:

1. Identify slow queries by duration
2. Analyze query execution plans
3. Generate optimization recommendations
4. Track query performance over time

Usage:
    # Analyze slow queries from pg_stat_statements
    python scripts/slow_query_profiler.py

    # Set custom slow query threshold (default: 100ms)
    python scripts/slow_query_profiler.py --threshold 50

    # Analyze specific query
    python scripts/slow_query_profiler.py --analyze "SELECT * FROM users WHERE ..."

    # Generate JSON report
    python scripts/slow_query_profiler.py --output slow_queries.json

    # Enable continuous profiling
    python scripts/slow_query_profiler.py --continuous --interval 60

Tasks Covered:
    - 2.8.7.7 Use profiling tools to identify slow queries
"""

import argparse
import asyncio
import json
import logging
import re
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
class SlowQuery:
    """Represents a slow query with its statistics."""

    query: str
    query_id: Optional[str] = None
    calls: int = 0
    total_time_ms: float = 0.0
    mean_time_ms: float = 0.0
    min_time_ms: float = 0.0
    max_time_ms: float = 0.0
    std_dev_ms: float = 0.0
    rows_affected: int = 0
    shared_blks_hit: int = 0
    shared_blks_read: int = 0
    local_blks_hit: int = 0
    local_blks_read: int = 0

    @property
    def cache_hit_ratio(self) -> float:
        """Calculate buffer cache hit ratio."""
        total_blks = self.shared_blks_hit + self.shared_blks_read
        if total_blks == 0:
            return 100.0
        return (self.shared_blks_hit / total_blks) * 100


@dataclass
class QueryPlan:
    """Execution plan for a query."""

    query: str
    plan_text: str
    total_cost: float = 0.0
    startup_cost: float = 0.0
    rows: int = 0
    width: int = 0
    actual_time_ms: Optional[float] = None
    planning_time_ms: Optional[float] = None
    execution_time_ms: Optional[float] = None
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ProfilingReport:
    """Complete slow query profiling report."""

    timestamp: datetime
    database_url: str
    threshold_ms: float
    slow_queries: List[SlowQuery]
    query_plans: List[QueryPlan]
    statistics: Dict[str, Any]
    recommendations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "database_url": self.database_url,
            "threshold_ms": self.threshold_ms,
            "statistics": self.statistics,
            "slow_queries": [
                {
                    "query": q.query[:500],
                    "calls": q.calls,
                    "total_time_ms": round(q.total_time_ms, 2),
                    "mean_time_ms": round(q.mean_time_ms, 2),
                    "max_time_ms": round(q.max_time_ms, 2),
                    "rows_affected": q.rows_affected,
                    "cache_hit_ratio": round(q.cache_hit_ratio, 2),
                }
                for q in self.slow_queries[:50]  # Top 50 queries
            ],
            "query_plans": [
                {
                    "query": p.query[:200],
                    "total_cost": p.total_cost,
                    "actual_time_ms": p.actual_time_ms,
                    "warnings": p.warnings,
                    "recommendations": p.recommendations,
                }
                for p in self.query_plans
            ],
            "recommendations": self.recommendations,
        }


class SlowQueryProfiler:
    """Profile and analyze slow database queries."""

    # Query patterns specific to user management
    USER_MANAGEMENT_PATTERNS = [
        r"users",
        r"roles",
        r"permissions",
        r"organizations",
        r"audit_logs",
        r"user_roles",
        r"role_permissions",
    ]

    def __init__(
        self,
        database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        threshold_ms: float = 100.0,
    ):
        self.database_url = database_url
        self.threshold_ms = threshold_ms

    async def get_slow_queries_from_pg_stat(self) -> List[SlowQuery]:
        """Get slow queries from pg_stat_statements extension."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        queries: List[SlowQuery] = []

        try:
            async with engine.connect() as conn:
                # Check if pg_stat_statements is available
                check_query = text(
                    """
                    SELECT EXISTS (
                        SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
                    )
                """
                )
                result = await conn.execute(check_query)
                has_extension = result.scalar()

                if not has_extension:
                    logger.warning(
                        "pg_stat_statements extension not installed. "
                        "Install with: CREATE EXTENSION pg_stat_statements;"
                    )
                    return queries

                # Get slow queries
                query = text(
                    """
                    SELECT
                        query,
                        queryid::text,
                        calls,
                        total_exec_time as total_time,
                        mean_exec_time as mean_time,
                        min_exec_time as min_time,
                        max_exec_time as max_time,
                        stddev_exec_time as stddev_time,
                        rows,
                        shared_blks_hit,
                        shared_blks_read,
                        local_blks_hit,
                        local_blks_read
                    FROM pg_stat_statements
                    WHERE mean_exec_time >= :threshold
                    AND dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
                    ORDER BY total_exec_time DESC
                    LIMIT 100
                """
                )

                result = await conn.execute(query, {"threshold": self.threshold_ms})
                rows = result.fetchall()

                for row in rows:
                    query_text = row[0]

                    # Filter to user management related queries
                    if not self._is_user_management_query(query_text):
                        continue

                    queries.append(
                        SlowQuery(
                            query=query_text,
                            query_id=row[1],
                            calls=row[2] or 0,
                            total_time_ms=row[3] or 0.0,
                            mean_time_ms=row[4] or 0.0,
                            min_time_ms=row[5] or 0.0,
                            max_time_ms=row[6] or 0.0,
                            std_dev_ms=row[7] or 0.0,
                            rows_affected=row[8] or 0,
                            shared_blks_hit=row[9] or 0,
                            shared_blks_read=row[10] or 0,
                            local_blks_hit=row[11] or 0,
                            local_blks_read=row[12] or 0,
                        )
                    )

        except Exception as e:
            logger.error(f"Failed to get slow queries: {e}")
        finally:
            await engine.dispose()

        return queries

    async def analyze_query(self, query: str) -> QueryPlan:
        """Analyze a specific query's execution plan."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        plan = QueryPlan(query=query, plan_text="")

        try:
            async with engine.connect() as conn:
                # Get execution plan with analyze (be careful with write queries)
                is_read_only = self._is_read_only_query(query)

                if is_read_only:
                    explain_query = text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}")
                else:
                    # For write queries, only get the plan without executing
                    explain_query = text(f"EXPLAIN (BUFFERS, FORMAT JSON) {query}")

                try:
                    result = await conn.execute(explain_query)
                    row = result.fetchone()

                    if row:
                        plan_json = row[0]
                        if isinstance(plan_json, list) and len(plan_json) > 0:
                            plan_data = plan_json[0]
                            plan_node = plan_data.get("Plan", {})

                            plan.plan_text = json.dumps(plan_json, indent=2)
                            plan.total_cost = plan_node.get("Total Cost", 0.0)
                            plan.startup_cost = plan_node.get("Startup Cost", 0.0)
                            plan.rows = int(plan_node.get("Plan Rows", 0))
                            plan.width = int(plan_node.get("Plan Width", 0))

                            # Get actual timing if available
                            if "Actual Total Time" in plan_node:
                                plan.actual_time_ms = plan_node.get("Actual Total Time")

                            if "Planning Time" in plan_data:
                                plan.planning_time_ms = plan_data.get("Planning Time")

                            if "Execution Time" in plan_data:
                                plan.execution_time_ms = plan_data.get("Execution Time")

                            # Analyze plan nodes
                            plan.nodes = self._extract_plan_nodes(plan_node)
                            plan.warnings = self._identify_warnings(plan_node, plan.plan_text)
                            plan.recommendations = self._generate_recommendations(
                                plan_node, plan.plan_text
                            )

                except Exception as e:
                    logger.debug(f"Query analysis failed: {e}")
                    plan.warnings.append(f"Could not analyze: {str(e)[:100]}")

                # Rollback to avoid any side effects
                await conn.rollback()

        finally:
            await engine.dispose()

        return plan

    def _is_user_management_query(self, query: str) -> bool:
        """Check if query is related to user management tables."""
        query_lower = query.lower()
        return any(re.search(pattern, query_lower) for pattern in self.USER_MANAGEMENT_PATTERNS)

    def _is_read_only_query(self, query: str) -> bool:
        """Check if query is read-only."""
        query_upper = query.strip().upper()
        return query_upper.startswith("SELECT") or query_upper.startswith("WITH")

    def _extract_plan_nodes(self, plan_node: Dict, depth: int = 0) -> List[Dict]:
        """Recursively extract plan nodes."""
        nodes = [
            {
                "type": plan_node.get("Node Type", "Unknown"),
                "cost": plan_node.get("Total Cost", 0),
                "rows": plan_node.get("Plan Rows", 0),
                "depth": depth,
            }
        ]

        for child in plan_node.get("Plans", []):
            nodes.extend(self._extract_plan_nodes(child, depth + 1))

        return nodes

    def _identify_warnings(self, plan_node: Dict, plan_text: str) -> List[str]:
        """Identify potential issues in the execution plan."""
        warnings = []

        # Check for sequential scans on large tables
        if "Seq Scan" in plan_text:
            rows = plan_node.get("Plan Rows", 0)
            if rows > 1000:
                warnings.append(
                    f"Sequential scan detected on {rows} rows. " "Consider adding an index."
                )

        # Check for hash joins on large datasets
        if "Hash Join" in plan_text:
            if plan_node.get("Plan Rows", 0) > 10000:
                warnings.append("Large hash join detected. " "Ensure adequate work_mem setting.")

        # Check for nested loops
        if "Nested Loop" in plan_text:
            if plan_node.get("Plan Rows", 0) > 1000:
                warnings.append("Nested loop on large result set. " "Consider query optimization.")

        # Check for sort operations
        if "Sort" in plan_text:
            if "External" in plan_text:
                warnings.append(
                    "External sort detected (disk-based). " "Consider increasing work_mem."
                )

        # Check for high cost
        if plan_node.get("Total Cost", 0) > 10000:
            warnings.append(
                f"High query cost ({plan_node.get('Total Cost', 0):.0f}). "
                "Review query and indexes."
            )

        return warnings

    def _generate_recommendations(self, plan_node: Dict, plan_text: str) -> List[str]:
        """Generate optimization recommendations."""
        recommendations = []

        # Recommend indexes for sequential scans
        if "Seq Scan" in plan_text:
            # Try to extract table name and filter conditions
            match = re.search(r"Seq Scan on (\w+)", plan_text)
            if match:
                table_name = match.group(1)
                recommendations.append(
                    f"Consider adding an index on '{table_name}' for filtered columns."
                )

        # Recommend covering indexes for frequent lookups
        if "Index Scan" in plan_text or "Index Only Scan" in plan_text:
            if "Heap Fetches" in plan_text:
                recommendations.append("Consider a covering index (INCLUDE) to avoid heap fetches.")

        # Recommend query rewrite for complex subqueries
        if plan_text.count("SubPlan") > 2:
            recommendations.append(
                "Query has multiple subplans. Consider rewriting with JOINs or CTEs."
            )

        # Check for filter selectivity
        if "Rows Removed by Filter" in plan_text:
            match = re.search(r"Rows Removed by Filter:\s*(\d+)", plan_text)
            if match and int(match.group(1)) > 1000:
                recommendations.append("High filter overhead. Add an index on filter columns.")

        return recommendations

    async def get_table_statistics(self) -> Dict[str, Any]:
        """Get table statistics relevant to query optimization."""
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(self.database_url)
        stats = {}

        try:
            async with engine.connect() as conn:
                # Get table statistics
                query = text(
                    """
                    SELECT
                        relname AS table_name,
                        n_live_tup AS row_count,
                        n_dead_tup AS dead_tuples,
                        last_vacuum,
                        last_autovacuum,
                        last_analyze,
                        last_autoanalyze
                    FROM pg_stat_user_tables
                    WHERE schemaname = 'public'
                    ORDER BY n_live_tup DESC
                """
                )

                result = await conn.execute(query)
                rows = result.fetchall()

                for row in rows:
                    table_name = row[0]
                    if table_name in [
                        "users",
                        "roles",
                        "permissions",
                        "organizations",
                        "audit_logs",
                        "user_roles",
                        "role_permissions",
                    ]:
                        stats[table_name] = {
                            "row_count": row[1] or 0,
                            "dead_tuples": row[2] or 0,
                            "last_vacuum": row[3].isoformat() if row[3] else None,
                            "last_analyze": row[5].isoformat() if row[5] else None,
                            "needs_vacuum": (row[2] or 0) > (row[1] or 1) * 0.1,
                            "needs_analyze": row[5] is None,
                        }

        except Exception as e:
            logger.error(f"Failed to get table statistics: {e}")
        finally:
            await engine.dispose()

        return stats

    async def generate_report(
        self,
        analyze_top_queries: int = 10,
    ) -> ProfilingReport:
        """Generate comprehensive profiling report."""
        logger.info("Collecting slow queries...")
        slow_queries = await self.get_slow_queries_from_pg_stat()

        logger.info("Collecting table statistics...")
        table_stats = await self.get_table_statistics()

        # Analyze top slow queries
        query_plans: List[QueryPlan] = []
        if slow_queries:
            logger.info(f"Analyzing top {analyze_top_queries} queries...")
            for sq in slow_queries[:analyze_top_queries]:
                try:
                    plan = await self.analyze_query(sq.query)
                    query_plans.append(plan)
                except Exception as e:
                    logger.debug(f"Could not analyze query: {e}")

        # Calculate statistics
        statistics = {
            "total_slow_queries": len(slow_queries),
            "total_calls": sum(q.calls for q in slow_queries),
            "total_time_ms": sum(q.total_time_ms for q in slow_queries),
            "avg_cache_hit_ratio": (
                sum(q.cache_hit_ratio for q in slow_queries) / len(slow_queries)
                if slow_queries
                else 100.0
            ),
            "table_statistics": table_stats,
        }

        # Generate overall recommendations
        recommendations = self._generate_overall_recommendations(
            slow_queries, query_plans, table_stats
        )

        return ProfilingReport(
            timestamp=datetime.now(),
            database_url=self.database_url.split("@")[-1],
            threshold_ms=self.threshold_ms,
            slow_queries=slow_queries,
            query_plans=query_plans,
            statistics=statistics,
            recommendations=recommendations,
        )

    def _generate_overall_recommendations(
        self,
        slow_queries: List[SlowQuery],
        query_plans: List[QueryPlan],
        table_stats: Dict[str, Any],
    ) -> List[str]:
        """Generate overall optimization recommendations."""
        recommendations = []

        # Check total slow query time
        total_time = sum(q.total_time_ms for q in slow_queries)
        if total_time > 60000:  # More than 1 minute total
            recommendations.append(
                f"Total slow query time is {total_time / 1000:.1f} seconds. "
                "Prioritize optimization of top queries."
            )

        # Check cache hit ratio
        low_cache_queries = [q for q in slow_queries if q.cache_hit_ratio < 90]
        if low_cache_queries:
            recommendations.append(
                f"{len(low_cache_queries)} queries have cache hit ratio < 90%. "
                "Consider increasing shared_buffers."
            )

        # Check for tables needing vacuum
        needs_vacuum = [
            name for name, stats in table_stats.items() if stats.get("needs_vacuum", False)
        ]
        if needs_vacuum:
            recommendations.append(
                f"Tables needing VACUUM: {', '.join(needs_vacuum)}. "
                "Run VACUUM ANALYZE to improve performance."
            )

        # Check for tables needing analyze
        needs_analyze = [
            name for name, stats in table_stats.items() if stats.get("needs_analyze", False)
        ]
        if needs_analyze:
            recommendations.append(
                f"Tables needing ANALYZE: {', '.join(needs_analyze)}. "
                "Run ANALYZE to update statistics."
            )

        # Aggregate recommendations from query plans
        all_plan_recs = []
        for plan in query_plans:
            all_plan_recs.extend(plan.recommendations)

        # Count common recommendations
        rec_counts: Dict[str, int] = {}
        for rec in all_plan_recs:
            key = rec[:50]  # Group similar recommendations
            rec_counts[key] = rec_counts.get(key, 0) + 1

        for key, count in sorted(rec_counts.items(), key=lambda x: -x[1])[:5]:
            if count > 1:
                recommendations.append(f"[{count}x] {key}...")

        return recommendations

    def print_report(self, report: ProfilingReport):
        """Print formatted report."""
        print("\n" + "=" * 80)
        print("SLOW QUERY PROFILING REPORT")
        print("=" * 80)
        print(f"Timestamp: {report.timestamp.isoformat()}")
        print(f"Database: {report.database_url}")
        print(f"Slow Query Threshold: {report.threshold_ms}ms")
        print()

        # Statistics
        s = report.statistics
        print("STATISTICS")
        print("-" * 40)
        print(f"  Slow queries found: {s.get('total_slow_queries', 0)}")
        print(f"  Total calls: {s.get('total_calls', 0):,}")
        print(f"  Total time: {s.get('total_time_ms', 0) / 1000:.2f} seconds")
        print(f"  Avg cache hit ratio: {s.get('avg_cache_hit_ratio', 0):.1f}%")
        print()

        # Top slow queries
        if report.slow_queries:
            print("TOP SLOW QUERIES")
            print("-" * 80)
            print(
                f"{'#':<4} {'Calls':<10} {'Total(ms)':<12} {'Avg(ms)':<12} {'Cache%':<10} {'Query':<30}"
            )
            print("-" * 80)

            for i, q in enumerate(report.slow_queries[:20], 1):
                query_preview = q.query[:28].replace("\n", " ")
                print(
                    f"{i:<4} "
                    f"{q.calls:<10,} "
                    f"{q.total_time_ms:<12,.0f} "
                    f"{q.mean_time_ms:<12,.2f} "
                    f"{q.cache_hit_ratio:<10,.1f} "
                    f"{query_preview}..."
                )
            print()

        # Query plan analysis
        if report.query_plans:
            print("QUERY PLAN ANALYSIS")
            print("-" * 80)

            for i, plan in enumerate(report.query_plans, 1):
                query_preview = plan.query[:60].replace("\n", " ")
                print(f"\n{i}. {query_preview}...")
                print(f"   Cost: {plan.total_cost:.0f}, Rows: {plan.rows}")

                if plan.actual_time_ms:
                    print(f"   Actual time: {plan.actual_time_ms:.2f}ms")

                if plan.warnings:
                    print("   Warnings:")
                    for w in plan.warnings:
                        print(f"     - {w}")

                if plan.recommendations:
                    print("   Recommendations:")
                    for r in plan.recommendations:
                        print(f"     - {r}")
            print()

        # Table statistics
        if "table_statistics" in report.statistics:
            print("TABLE STATISTICS")
            print("-" * 60)
            print(f"{'Table':<20} {'Rows':<12} {'Dead Tuples':<15} {'Status':<15}")
            print("-" * 60)

            for name, stats in report.statistics["table_statistics"].items():
                status = []
                if stats.get("needs_vacuum"):
                    status.append("VACUUM")
                if stats.get("needs_analyze"):
                    status.append("ANALYZE")
                status_str = ", ".join(status) if status else "OK"

                print(
                    f"{name:<20} "
                    f"{stats.get('row_count', 0):<12,} "
                    f"{stats.get('dead_tuples', 0):<15,} "
                    f"{status_str:<15}"
                )
            print()

        # Recommendations
        if report.recommendations:
            print("RECOMMENDATIONS")
            print("-" * 40)
            for i, rec in enumerate(report.recommendations, 1):
                print(f"  {i}. {rec}")
        else:
            print("RECOMMENDATIONS")
            print("-" * 40)
            print("  No issues found - queries are well optimized.")
        print()
        print("=" * 80)

    async def continuous_profiling(self, interval_seconds: int = 60):
        """Run continuous profiling."""
        logger.info(f"Starting continuous profiling (interval: {interval_seconds}s)")
        logger.info("Press Ctrl+C to stop")

        try:
            while True:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Profiling...")
                slow_queries = await self.get_slow_queries_from_pg_stat()

                if slow_queries:
                    print(f"  Found {len(slow_queries)} slow queries")
                    print(f"  Top query: {slow_queries[0].mean_time_ms:.2f}ms avg")
                else:
                    print("  No slow queries found")

                await asyncio.sleep(interval_seconds)

        except KeyboardInterrupt:
            logger.info("\nProfiling stopped")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Profile slow queries for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                           # Full profiling report
  %(prog)s --threshold 50            # Custom threshold (50ms)
  %(prog)s --analyze "SELECT ..."    # Analyze specific query
  %(prog)s --output report.json      # Save JSON report
  %(prog)s --continuous              # Continuous monitoring
        """,
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        help="Database connection URL",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=100.0,
        help="Slow query threshold in milliseconds (default: 100)",
    )
    parser.add_argument(
        "--analyze",
        type=str,
        help="Analyze a specific query",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file for JSON report",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Enable continuous profiling",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Profiling interval in seconds (default: 60)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top queries to analyze (default: 10)",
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

    profiler = SlowQueryProfiler(
        database_url=args.database_url,
        threshold_ms=args.threshold,
    )

    if args.analyze:
        # Analyze specific query
        print(f"\nAnalyzing query: {args.analyze[:60]}...")
        plan = await profiler.analyze_query(args.analyze)

        print("\n" + "=" * 60)
        print("QUERY ANALYSIS")
        print("=" * 60)
        print(f"Cost: {plan.total_cost}")
        print(f"Estimated rows: {plan.rows}")

        if plan.actual_time_ms:
            print(f"Actual time: {plan.actual_time_ms:.2f}ms")

        if plan.warnings:
            print("\nWarnings:")
            for w in plan.warnings:
                print(f"  - {w}")

        if plan.recommendations:
            print("\nRecommendations:")
            for r in plan.recommendations:
                print(f"  - {r}")

        print("\nFull Plan:")
        print(plan.plan_text[:2000])
        print("=" * 60)
        return 0

    if args.continuous:
        await profiler.continuous_profiling(args.interval)
        return 0

    # Generate full report
    report = await profiler.generate_report(analyze_top_queries=args.top)

    # Print report
    profiler.print_report(report)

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
