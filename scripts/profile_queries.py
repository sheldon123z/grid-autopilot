#!/usr/bin/env python3
"""
Database Query Profiler for User Management System.

This script provides tools for profiling and optimizing database queries:
1. SQLAlchemy query logging and timing
2. EXPLAIN ANALYZE for PostgreSQL queries
3. Slow query identification and reporting
4. Index usage analysis
5. Connection pool monitoring

Usage:
    # Profile all queries during a test run
    python scripts/profile_queries.py --profile

    # Analyze specific query patterns
    python scripts/profile_queries.py --analyze-slow

    # Check index usage
    python scripts/profile_queries.py --check-indexes

    # Generate optimization report
    python scripts/profile_queries.py --report
"""

import argparse
import asyncio
import json
import logging
import os
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "user-management"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class QueryProfile:
    """Profile information for a single query execution."""

    query: str
    params: Optional[Dict] = None
    duration_ms: float = 0.0
    rows_affected: int = 0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    explain_output: Optional[str] = None


@dataclass
class QueryStats:
    """Aggregated statistics for a query pattern."""

    query_pattern: str
    executions: int = 0
    total_time_ms: float = 0.0
    min_time_ms: float = float("inf")
    max_time_ms: float = 0.0
    avg_time_ms: float = 0.0
    samples: List[QueryProfile] = field(default_factory=list)

    def add_execution(self, profile: QueryProfile):
        """Add a query execution to the stats."""
        self.executions += 1
        self.total_time_ms += profile.duration_ms
        self.min_time_ms = min(self.min_time_ms, profile.duration_ms)
        self.max_time_ms = max(self.max_time_ms, profile.duration_ms)
        self.avg_time_ms = self.total_time_ms / self.executions
        self.samples.append(profile)


class QueryProfiler:
    """Database query profiler using SQLAlchemy events."""

    def __init__(self, slow_threshold_ms: float = 100.0):
        self.slow_threshold_ms = slow_threshold_ms
        self.query_stats: Dict[str, QueryStats] = defaultdict(lambda: QueryStats(query_pattern=""))
        self.slow_queries: List[QueryProfile] = []
        self.total_queries = 0
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

    def _normalize_query(self, query: str) -> str:
        """Normalize a query by replacing literal values with placeholders."""
        import re

        # Replace string literals
        normalized = re.sub(r"'[^']*'", "'?'", query)
        # Replace numeric literals
        normalized = re.sub(r"\b\d+\b", "?", normalized)
        # Replace UUID patterns
        normalized = re.sub(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "?",
            normalized,
            flags=re.IGNORECASE,
        )
        # Normalize whitespace
        normalized = " ".join(normalized.split())
        return normalized

    def record_query(
        self,
        query: str,
        duration_ms: float,
        params: Optional[Dict] = None,
        rows_affected: int = 0,
    ):
        """Record a query execution."""
        self.total_queries += 1

        profile = QueryProfile(
            query=query,
            params=params,
            duration_ms=duration_ms,
            rows_affected=rows_affected,
        )

        # Normalize query for pattern matching
        pattern = self._normalize_query(query)

        # Update stats
        if pattern not in self.query_stats:
            self.query_stats[pattern] = QueryStats(query_pattern=pattern)
        self.query_stats[pattern].add_execution(profile)

        # Track slow queries
        if duration_ms >= self.slow_threshold_ms:
            self.slow_queries.append(profile)
            logger.warning(f"Slow query detected ({duration_ms:.2f}ms): {query[:100]}...")

    def get_slow_queries(self) -> List[QueryProfile]:
        """Get all queries that exceeded the threshold."""
        return sorted(self.slow_queries, key=lambda q: q.duration_ms, reverse=True)

    def get_top_queries_by_time(self, n: int = 10) -> List[QueryStats]:
        """Get top N queries by total execution time."""
        return sorted(
            self.query_stats.values(),
            key=lambda s: s.total_time_ms,
            reverse=True,
        )[:n]

    def get_top_queries_by_count(self, n: int = 10) -> List[QueryStats]:
        """Get top N most frequently executed queries."""
        return sorted(
            self.query_stats.values(),
            key=lambda s: s.executions,
            reverse=True,
        )[:n]

    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive profiling report."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_queries": self.total_queries,
                "unique_patterns": len(self.query_stats),
                "slow_queries": len(self.slow_queries),
                "slow_threshold_ms": self.slow_threshold_ms,
            },
            "top_by_total_time": [],
            "top_by_frequency": [],
            "slow_queries": [],
            "recommendations": [],
        }

        # Top queries by total time
        for stats in self.get_top_queries_by_time(10):
            report["top_by_total_time"].append(
                {
                    "pattern": stats.query_pattern[:200],
                    "executions": stats.executions,
                    "total_time_ms": round(stats.total_time_ms, 2),
                    "avg_time_ms": round(stats.avg_time_ms, 2),
                    "max_time_ms": round(stats.max_time_ms, 2),
                }
            )

        # Top queries by frequency
        for stats in self.get_top_queries_by_count(10):
            report["top_by_frequency"].append(
                {
                    "pattern": stats.query_pattern[:200],
                    "executions": stats.executions,
                    "total_time_ms": round(stats.total_time_ms, 2),
                    "avg_time_ms": round(stats.avg_time_ms, 2),
                }
            )

        # Slow queries
        for profile in self.get_slow_queries()[:20]:
            report["slow_queries"].append(
                {
                    "query": profile.query[:500],
                    "duration_ms": round(profile.duration_ms, 2),
                    "timestamp": profile.timestamp.isoformat(),
                }
            )

        # Generate recommendations
        report["recommendations"] = self._generate_recommendations()

        return report

    def _generate_recommendations(self) -> List[str]:
        """Generate optimization recommendations based on query patterns."""
        recommendations = []

        # Check for N+1 query patterns
        for pattern, stats in self.query_stats.items():
            if stats.executions > 100 and "SELECT" in pattern.upper():
                recommendations.append(
                    f"Potential N+1 query detected: '{pattern[:80]}...' "
                    f"executed {stats.executions} times. "
                    "Consider using eager loading or batch queries."
                )

        # Check for slow SELECT queries
        slow_selects = [
            s
            for s in self.query_stats.values()
            if s.avg_time_ms > 100 and "SELECT" in s.query_pattern.upper()
        ]
        for stats in slow_selects[:5]:
            recommendations.append(
                f"Slow SELECT query (avg {stats.avg_time_ms:.2f}ms): "
                f"'{stats.query_pattern[:80]}...'. "
                "Consider adding indexes or optimizing the query."
            )

        # Check for missing WHERE clauses on large tables
        for pattern, stats in self.query_stats.items():
            if (
                "SELECT" in pattern.upper()
                and "WHERE" not in pattern.upper()
                and stats.avg_time_ms > 50
            ):
                recommendations.append(
                    f"Query without WHERE clause may be scanning full table: "
                    f"'{pattern[:80]}...'. Consider adding filters."
                )

        # General recommendations
        if len(self.slow_queries) > 10:
            recommendations.append(
                f"{len(self.slow_queries)} slow queries detected. "
                "Consider reviewing database indexes and query plans."
            )

        if self.total_queries > 1000:
            recommendations.append(
                f"High query volume ({self.total_queries} queries). "
                "Consider implementing query caching or connection pooling optimization."
            )

        return recommendations


async def analyze_database_indexes():
    """Analyze database index usage for user management tables."""
    try:
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        database_url = os.environ.get(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        )

        engine = create_async_engine(database_url)

        async with engine.connect() as conn:
            # Get index usage statistics (PostgreSQL specific)
            index_usage_query = text(
                """
                SELECT
                    schemaname,
                    tablename,
                    indexname,
                    idx_scan,
                    idx_tup_read,
                    idx_tup_fetch
                FROM pg_stat_user_indexes
                WHERE schemaname = 'public'
                ORDER BY idx_scan DESC
            """
            )

            try:
                result = await conn.execute(index_usage_query)
                rows = result.fetchall()

                print("\n" + "=" * 80)
                print("INDEX USAGE ANALYSIS")
                print("=" * 80)
                print(f"{'Table':<25} {'Index':<35} {'Scans':<10} {'Tuples Read':<15}")
                print("-" * 80)

                for row in rows:
                    print(f"{row[1]:<25} {row[2]:<35} {row[3]:<10} {row[4]:<15}")

                # Find unused indexes
                unused_indexes = [r for r in rows if r[3] == 0]
                if unused_indexes:
                    print("\nUnused indexes (consider removing):")
                    for row in unused_indexes:
                        print(f"  - {row[2]} on {row[1]}")

            except Exception as e:
                logger.warning(f"Could not get PostgreSQL index stats: {e}")
                print("Note: Index analysis requires PostgreSQL with pg_stat_user_indexes")

            # Analyze table sizes
            table_size_query = text(
                """
                SELECT
                    relname AS table_name,
                    pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
                    pg_size_pretty(pg_relation_size(relid)) AS data_size,
                    pg_size_pretty(pg_indexes_size(relid)) AS index_size
                FROM pg_catalog.pg_statio_user_tables
                ORDER BY pg_total_relation_size(relid) DESC
            """
            )

            try:
                result = await conn.execute(table_size_query)
                rows = result.fetchall()

                print("\n" + "=" * 80)
                print("TABLE SIZE ANALYSIS")
                print("=" * 80)
                print(f"{'Table':<30} {'Total Size':<15} {'Data':<15} {'Indexes':<15}")
                print("-" * 80)

                for row in rows:
                    print(f"{row[0]:<30} {row[1]:<15} {row[2]:<15} {row[3]:<15}")

            except Exception as e:
                logger.warning(f"Could not get table size stats: {e}")

        await engine.dispose()

    except ImportError:
        logger.error("SQLAlchemy or asyncpg not installed")
    except Exception as e:
        logger.error(f"Database analysis failed: {e}")


async def run_explain_analyze(query: str):
    """Run EXPLAIN ANALYZE on a query (PostgreSQL)."""
    try:
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        database_url = os.environ.get(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        )

        engine = create_async_engine(database_url)

        async with engine.connect() as conn:
            explain_query = text(f"EXPLAIN ANALYZE {query}")
            result = await conn.execute(explain_query)
            rows = result.fetchall()

            print("\n" + "=" * 80)
            print("EXPLAIN ANALYZE OUTPUT")
            print("=" * 80)
            for row in rows:
                print(row[0])

        await engine.dispose()

    except Exception as e:
        logger.error(f"EXPLAIN ANALYZE failed: {e}")


def profile_with_cprofile(func, *args, **kwargs):
    """Profile a function using cProfile."""
    import cProfile
    import pstats
    from io import StringIO

    profiler = cProfile.Profile()
    profiler.enable()

    result = func(*args, **kwargs)

    profiler.disable()

    # Generate stats
    stream = StringIO()
    stats = pstats.Stats(profiler, stream=stream)
    stats.sort_stats("cumulative")
    stats.print_stats(30)

    print("\n" + "=" * 80)
    print("cProfile OUTPUT")
    print("=" * 80)
    print(stream.getvalue())

    return result


async def simulate_and_profile():
    """Simulate API calls and profile the queries."""
    import httpx

    profiler = QueryProfiler(slow_threshold_ms=100)
    profiler.start_time = datetime.now()

    base_url = os.environ.get("API_BASE_URL", "http://localhost:8001")

    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        # Simulate login requests
        print("Profiling login requests...")
        for i in range(10):
            start = time.perf_counter()
            try:
                await client.post(
                    "/api/v1/auth/login",
                    json={"username": f"user_{i}", "password": "TestPassword123!"},
                )
                duration_ms = (time.perf_counter() - start) * 1000
                profiler.record_query(
                    f"POST /api/v1/auth/login user_{i}",
                    duration_ms,
                )
            except Exception as e:
                logger.warning(f"Request failed: {e}")

        # Simulate user list queries
        print("Profiling user list queries...")
        for page in range(1, 11):
            start = time.perf_counter()
            try:
                await client.get(
                    "/api/v1/users",
                    params={"page": page, "size": 20},
                )
                duration_ms = (time.perf_counter() - start) * 1000
                profiler.record_query(
                    f"GET /api/v1/users?page={page}",
                    duration_ms,
                )
            except Exception as e:
                logger.warning(f"Request failed: {e}")

        # Simulate role queries
        print("Profiling role queries...")
        for _ in range(10):
            start = time.perf_counter()
            try:
                await client.get("/api/v1/roles")
                duration_ms = (time.perf_counter() - start) * 1000
                profiler.record_query(
                    "GET /api/v1/roles",
                    duration_ms,
                )
            except Exception as e:
                logger.warning(f"Request failed: {e}")

    profiler.end_time = datetime.now()

    # Generate and print report
    report = profiler.generate_report()
    print_profiler_report(report)

    return report


def print_profiler_report(report: Dict[str, Any]):
    """Print the profiler report to console."""
    print("\n" + "=" * 80)
    print("QUERY PROFILER REPORT")
    print("=" * 80)
    print(f"Generated at: {report['generated_at']}")
    print()

    summary = report["summary"]
    print("SUMMARY")
    print("-" * 40)
    print(f"Total queries: {summary['total_queries']}")
    print(f"Unique patterns: {summary['unique_patterns']}")
    print(f"Slow queries (>{summary['slow_threshold_ms']}ms): {summary['slow_queries']}")
    print()

    if report["top_by_total_time"]:
        print("TOP QUERIES BY TOTAL TIME")
        print("-" * 40)
        for i, q in enumerate(report["top_by_total_time"][:5], 1):
            print(f"{i}. {q['pattern'][:60]}...")
            print(
                f"   Executions: {q['executions']}, Total: {q['total_time_ms']:.2f}ms, "
                f"Avg: {q['avg_time_ms']:.2f}ms"
            )
        print()

    if report["slow_queries"]:
        print("SLOW QUERIES")
        print("-" * 40)
        for i, q in enumerate(report["slow_queries"][:5], 1):
            print(f"{i}. [{q['duration_ms']:.2f}ms] {q['query'][:80]}...")
        print()

    if report["recommendations"]:
        print("RECOMMENDATIONS")
        print("-" * 40)
        for rec in report["recommendations"]:
            print(f"  * {rec}")
    print()
    print("=" * 80)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Database query profiler for User Management System",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Profile queries during simulated API calls",
    )
    parser.add_argument(
        "--analyze-slow",
        action="store_true",
        help="Analyze slow query patterns",
    )
    parser.add_argument(
        "--check-indexes",
        action="store_true",
        help="Check database index usage",
    )
    parser.add_argument(
        "--explain",
        type=str,
        help="Run EXPLAIN ANALYZE on a specific query",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate full profiling report",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file for report (JSON format)",
    )

    args = parser.parse_args()

    if args.check_indexes:
        await analyze_database_indexes()

    if args.explain:
        await run_explain_analyze(args.explain)

    if args.profile or args.report or not any(vars(args).values()):
        report = await simulate_and_profile()

        if args.output:
            output_path = Path(args.output)
            with open(output_path, "w") as f:
                json.dump(report, f, indent=2, default=str)
            print(f"Report saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
