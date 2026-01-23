#!/usr/bin/env python3
"""
SQL Query Performance Profiler for User Management Service

This script provides comprehensive SQL query performance analysis:
- EXPLAIN ANALYZE for query execution plans
- Index usage analysis
- Query timing benchmarks
- Slow query detection
- Query optimization recommendations

Task 4.2.6: Use Profiling tools to optimize slow queries

Usage:
    # Run full profile (requires database connection)
    python profile_queries.py --db-url postgresql://user:pass@localhost/db

    # Run in demo mode (no database required)
    python profile_queries.py --demo

    # Profile specific queries
    python profile_queries.py --db-url <url> --query-type user_list

    # Generate optimization report
    python profile_queries.py --db-url <url> --report report.json

Dependencies:
    pip install sqlalchemy psycopg2-binary asyncpg
"""

import argparse
import json
import statistics
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import logging
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# Query Definitions
# ============================================================================

# Standard queries for profiling
PROFILE_QUERIES = {
    # User queries
    "user_list_basic": {
        "name": "Basic user list",
        "query": "SELECT * FROM users ORDER BY created_at DESC LIMIT 20",
        "description": "Basic paginated user list",
        "expected_time_ms": 50,
        "category": "user",
    },
    "user_list_by_org": {
        "name": "User list by organization",
        "query": "SELECT * FROM users WHERE organization_id = 1 ORDER BY created_at DESC LIMIT 20",
        "description": "Users filtered by organization (multi-tenant)",
        "expected_time_ms": 30,
        "category": "user",
        "requires_index": "idx_users_organization",
    },
    "user_list_active": {
        "name": "Active users by organization",
        "query": "SELECT * FROM users WHERE organization_id = 1 AND is_active = true ORDER BY created_at DESC LIMIT 20",
        "description": "Active users in organization",
        "expected_time_ms": 30,
        "category": "user",
        "requires_index": "idx_users_active",
    },
    "user_by_username": {
        "name": "User by username",
        "query": "SELECT * FROM users WHERE username = 'admin' LIMIT 1",
        "description": "Single user lookup by username",
        "expected_time_ms": 5,
        "category": "user",
        "requires_index": "idx_users_username",
    },
    "user_by_email": {
        "name": "User by email",
        "query": "SELECT * FROM users WHERE email = 'admin@example.com' LIMIT 1",
        "description": "Single user lookup by email",
        "expected_time_ms": 5,
        "category": "user",
        "requires_index": "idx_users_email",
    },
    "user_with_roles": {
        "name": "User with roles (JOIN)",
        "query": """
            SELECT u.*, r.name as role_name, r.slug as role_slug
            FROM users u
            LEFT JOIN user_roles ur ON u.id = ur.user_id
            LEFT JOIN roles r ON ur.role_id = r.id
            WHERE u.organization_id = 1
            ORDER BY u.created_at DESC
            LIMIT 20
        """,
        "description": "Users with their roles (multi-table JOIN)",
        "expected_time_ms": 100,
        "category": "user",
    },
    "user_search": {
        "name": "User search",
        "query": """
            SELECT * FROM users
            WHERE organization_id = 1
            AND (username ILIKE '%admin%' OR email ILIKE '%admin%' OR full_name ILIKE '%admin%')
            ORDER BY created_at DESC
            LIMIT 20
        """,
        "description": "User search across multiple fields",
        "expected_time_ms": 100,
        "category": "user",
    },

    # Role queries
    "role_list_by_org": {
        "name": "Roles by organization",
        "query": "SELECT * FROM roles WHERE organization_id = 1 ORDER BY name",
        "description": "All roles for an organization",
        "expected_time_ms": 20,
        "category": "role",
        "requires_index": "idx_roles_organization",
    },
    "role_with_permissions": {
        "name": "Role with permissions",
        "query": """
            SELECT r.*, p.resource, p.action, p.description as perm_desc
            FROM roles r
            LEFT JOIN role_permissions rp ON r.id = rp.role_id
            LEFT JOIN permissions p ON rp.permission_id = p.id
            WHERE r.organization_id = 1
        """,
        "description": "Roles with their permissions",
        "expected_time_ms": 50,
        "category": "role",
    },
    "user_permissions": {
        "name": "User permissions",
        "query": """
            SELECT DISTINCT p.resource, p.action
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            JOIN role_permissions rp ON r.id = rp.role_id
            JOIN permissions p ON rp.permission_id = p.id
            WHERE u.id = '00000000-0000-0000-0000-000000000001'
        """,
        "description": "Get all permissions for a user",
        "expected_time_ms": 50,
        "category": "role",
    },

    # Audit log queries
    "audit_recent": {
        "name": "Recent audit logs",
        "query": """
            SELECT * FROM audit_logs
            WHERE organization_id = 1
            AND created_at > NOW() - INTERVAL '7 days'
            ORDER BY created_at DESC
            LIMIT 100
        """,
        "description": "Recent audit logs (7 days)",
        "expected_time_ms": 50,
        "category": "audit",
        "requires_index": "idx_audit_logs_org",
    },
    "audit_by_user": {
        "name": "Audit logs by user",
        "query": """
            SELECT * FROM audit_logs
            WHERE organization_id = 1
            AND user_id = '00000000-0000-0000-0000-000000000001'
            ORDER BY created_at DESC
            LIMIT 50
        """,
        "description": "Audit logs for specific user",
        "expected_time_ms": 30,
        "category": "audit",
        "requires_index": "idx_audit_logs_user",
    },
    "audit_by_action": {
        "name": "Audit logs by action",
        "query": """
            SELECT * FROM audit_logs
            WHERE organization_id = 1
            AND action = 'user.login'
            ORDER BY created_at DESC
            LIMIT 100
        """,
        "description": "Audit logs filtered by action type",
        "expected_time_ms": 50,
        "category": "audit",
        "requires_index": "idx_audit_logs_action",
    },

    # Organization queries
    "org_list": {
        "name": "Organization list",
        "query": "SELECT * FROM organizations WHERE is_active = true ORDER BY name",
        "description": "List all active organizations",
        "expected_time_ms": 20,
        "category": "org",
    },
    "org_by_slug": {
        "name": "Organization by slug",
        "query": "SELECT * FROM organizations WHERE slug = 'default' LIMIT 1",
        "description": "Organization lookup by slug",
        "expected_time_ms": 5,
        "category": "org",
        "requires_index": "idx_organizations_slug",
    },

    # Complex analytical queries
    "user_count_by_org": {
        "name": "User count by organization",
        "query": """
            SELECT o.id, o.name, o.slug, COUNT(u.id) as user_count
            FROM organizations o
            LEFT JOIN users u ON o.id = u.organization_id AND u.is_active = true
            GROUP BY o.id, o.name, o.slug
            ORDER BY user_count DESC
        """,
        "description": "User statistics per organization",
        "expected_time_ms": 100,
        "category": "analytics",
    },
    "role_assignment_stats": {
        "name": "Role assignment statistics",
        "query": """
            SELECT r.name, r.slug, COUNT(ur.user_id) as assignment_count
            FROM roles r
            LEFT JOIN user_roles ur ON r.id = ur.role_id
            WHERE r.organization_id = 1
            GROUP BY r.id, r.name, r.slug
            ORDER BY assignment_count DESC
        """,
        "description": "Role usage statistics",
        "expected_time_ms": 50,
        "category": "analytics",
    },
    "login_activity": {
        "name": "Login activity summary",
        "query": """
            SELECT DATE_TRUNC('hour', created_at) as hour,
                   COUNT(*) as login_count,
                   COUNT(CASE WHEN status = 'success' THEN 1 END) as success_count,
                   COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed_count
            FROM audit_logs
            WHERE organization_id = 1
            AND action = 'user.login'
            AND created_at > NOW() - INTERVAL '24 hours'
            GROUP BY DATE_TRUNC('hour', created_at)
            ORDER BY hour DESC
        """,
        "description": "Hourly login statistics",
        "expected_time_ms": 100,
        "category": "analytics",
    },
}

# Index definitions for verification
EXPECTED_INDEXES = {
    "users": [
        {"name": "idx_users_username", "columns": ["username"]},
        {"name": "idx_users_email", "columns": ["email"]},
        {"name": "idx_users_organization", "columns": ["organization_id"]},
        {"name": "idx_users_active", "columns": ["organization_id", "is_active"]},
    ],
    "roles": [
        {"name": "idx_roles_organization", "columns": ["organization_id"]},
        {"name": "idx_roles_slug", "columns": ["slug"]},
    ],
    "audit_logs": [
        {"name": "idx_audit_logs_user", "columns": ["user_id"]},
        {"name": "idx_audit_logs_org", "columns": ["organization_id"]},
        {"name": "idx_audit_logs_action", "columns": ["action"]},
        {"name": "idx_audit_logs_created", "columns": ["created_at"]},
        {"name": "idx_audit_logs_resource", "columns": ["resource_type", "resource_id"]},
    ],
    "organizations": [
        {"name": "idx_organizations_slug", "columns": ["slug"]},
    ],
    "user_roles": [
        {"name": "idx_user_roles_user", "columns": ["user_id"]},
        {"name": "idx_user_roles_org", "columns": ["organization_id"]},
    ],
}


# ============================================================================
# Profile Results
# ============================================================================

@dataclass
class QueryProfile:
    """Profile results for a single query."""

    name: str
    query: str
    description: str
    category: str
    expected_time_ms: float = 0.0
    actual_times_ms: List[float] = field(default_factory=list)
    execution_plan: str = ""
    uses_index: bool = False
    index_names: List[str] = field(default_factory=list)
    scan_type: str = ""  # "Index Scan", "Seq Scan", "Bitmap Index Scan", etc.
    estimated_rows: int = 0
    actual_rows: int = 0
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    @property
    def avg_time_ms(self) -> float:
        return statistics.mean(self.actual_times_ms) if self.actual_times_ms else 0.0

    @property
    def min_time_ms(self) -> float:
        return min(self.actual_times_ms) if self.actual_times_ms else 0.0

    @property
    def max_time_ms(self) -> float:
        return max(self.actual_times_ms) if self.actual_times_ms else 0.0

    @property
    def p95_time_ms(self) -> float:
        if not self.actual_times_ms:
            return 0.0
        sorted_times = sorted(self.actual_times_ms)
        idx = int(len(sorted_times) * 0.95)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def is_slow(self) -> bool:
        return self.avg_time_ms > self.expected_time_ms

    @property
    def slowness_factor(self) -> float:
        """How many times slower than expected."""
        return self.avg_time_ms / self.expected_time_ms if self.expected_time_ms > 0 else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "query": self.query.strip(),
            "expected_time_ms": self.expected_time_ms,
            "avg_time_ms": round(self.avg_time_ms, 2),
            "min_time_ms": round(self.min_time_ms, 2),
            "max_time_ms": round(self.max_time_ms, 2),
            "p95_time_ms": round(self.p95_time_ms, 2),
            "uses_index": self.uses_index,
            "index_names": self.index_names,
            "scan_type": self.scan_type,
            "estimated_rows": self.estimated_rows,
            "actual_rows": self.actual_rows,
            "is_slow": self.is_slow,
            "slowness_factor": round(self.slowness_factor, 2),
            "warnings": self.warnings,
            "recommendations": self.recommendations,
            "execution_plan": self.execution_plan,
        }


@dataclass
class IndexProfile:
    """Profile for database index."""

    name: str
    table: str
    columns: List[str]
    exists: bool = False
    size_bytes: int = 0
    usage_count: int = 0
    is_unique: bool = False
    is_primary: bool = False


# ============================================================================
# Query Profiler
# ============================================================================

class QueryProfiler:
    """SQL query performance profiler."""

    def __init__(self, db_url: str = None, demo_mode: bool = False):
        self.db_url = db_url
        self.demo_mode = demo_mode
        self.engine = None
        self.profiles: Dict[str, QueryProfile] = {}
        self.index_profiles: Dict[str, IndexProfile] = {}

        if db_url and not demo_mode:
            try:
                from sqlalchemy import create_engine
                self.engine = create_engine(db_url)
            except Exception as e:
                logger.warning(f"Could not connect to database: {e}")
                self.demo_mode = True

    def profile_query(
        self,
        query_key: str,
        iterations: int = 10,
    ) -> QueryProfile:
        """Profile a single query."""
        query_def = PROFILE_QUERIES.get(query_key)
        if not query_def:
            raise ValueError(f"Unknown query: {query_key}")

        profile = QueryProfile(
            name=query_def["name"],
            query=query_def["query"],
            description=query_def["description"],
            category=query_def["category"],
            expected_time_ms=query_def["expected_time_ms"],
        )

        logger.info(f"Profiling: {profile.name}")

        if self.demo_mode:
            # Generate mock data
            import random
            base_time = query_def["expected_time_ms"]
            profile.actual_times_ms = [
                base_time * (0.8 + random.random() * 0.4)
                for _ in range(iterations)
            ]
            profile.uses_index = random.random() > 0.2
            profile.scan_type = "Index Scan" if profile.uses_index else "Seq Scan"
            profile.estimated_rows = random.randint(10, 100)
            profile.actual_rows = profile.estimated_rows + random.randint(-5, 5)
            profile.execution_plan = f"[Demo Mode] Simulated {profile.scan_type}"
        else:
            # Run actual profiling
            self._run_query_profile(profile, iterations)

        # Analyze and generate recommendations
        self._analyze_profile(profile, query_def)

        self.profiles[query_key] = profile
        return profile

    def _run_query_profile(self, profile: QueryProfile, iterations: int):
        """Run actual query profiling against database."""
        from sqlalchemy import text
        from sqlalchemy.orm import Session

        session = Session(self.engine)
        try:
            # Get execution plan
            explain_query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {profile.query}"
            result = session.execute(text(explain_query))
            plan_lines = [row[0] for row in result]
            profile.execution_plan = "\n".join(plan_lines)

            # Parse execution plan
            self._parse_execution_plan(profile, plan_lines)

            # Run timing iterations
            for _ in range(iterations):
                start = time.perf_counter()
                session.execute(text(profile.query))
                duration = (time.perf_counter() - start) * 1000
                profile.actual_times_ms.append(duration)

        finally:
            session.close()

    def _parse_execution_plan(self, profile: QueryProfile, plan_lines: List[str]):
        """Parse PostgreSQL EXPLAIN output."""
        plan_text = "\n".join(plan_lines)

        # Check for index usage
        if "Index Scan" in plan_text or "Index Only Scan" in plan_text:
            profile.uses_index = True
            profile.scan_type = "Index Scan"
        elif "Bitmap Index Scan" in plan_text:
            profile.uses_index = True
            profile.scan_type = "Bitmap Index Scan"
        elif "Seq Scan" in plan_text:
            profile.uses_index = False
            profile.scan_type = "Seq Scan"

        # Extract index names
        index_pattern = r'Index.*using\s+(\w+)'
        matches = re.findall(index_pattern, plan_text, re.IGNORECASE)
        profile.index_names = list(set(matches))

        # Extract row estimates
        rows_pattern = r'rows=(\d+)'
        rows_matches = re.findall(rows_pattern, plan_text)
        if rows_matches:
            profile.estimated_rows = int(rows_matches[0])

        # Extract actual rows
        actual_pattern = r'actual.*rows=(\d+)'
        actual_matches = re.findall(actual_pattern, plan_text, re.IGNORECASE)
        if actual_matches:
            profile.actual_rows = int(actual_matches[0])

    def _analyze_profile(self, profile: QueryProfile, query_def: Dict):
        """Analyze profile and generate recommendations."""
        # Check if query is slow
        if profile.is_slow:
            profile.warnings.append(
                f"Query is {profile.slowness_factor:.1f}x slower than expected "
                f"({profile.avg_time_ms:.2f}ms vs {profile.expected_time_ms}ms)"
            )

        # Check index usage
        required_index = query_def.get("requires_index")
        if required_index and not profile.uses_index:
            profile.warnings.append(
                f"Expected index '{required_index}' is not being used"
            )
            profile.recommendations.append(
                f"Create or optimize index: {required_index}"
            )

        # Sequential scan warning for large tables
        if profile.scan_type == "Seq Scan" and profile.estimated_rows > 1000:
            profile.warnings.append(
                f"Sequential scan on potentially large result ({profile.estimated_rows} rows)"
            )
            profile.recommendations.append(
                "Consider adding an index to avoid sequential scan"
            )

        # Row estimate mismatch
        if profile.estimated_rows > 0 and profile.actual_rows > 0:
            ratio = profile.actual_rows / profile.estimated_rows
            if ratio > 2 or ratio < 0.5:
                profile.warnings.append(
                    f"Row estimate mismatch: estimated {profile.estimated_rows}, "
                    f"actual {profile.actual_rows}"
                )
                profile.recommendations.append(
                    "Run ANALYZE on table to update statistics"
                )

        # Generate general recommendations
        if profile.is_slow and not profile.recommendations:
            if "LIKE" in profile.query or "ILIKE" in profile.query:
                profile.recommendations.append(
                    "Consider using full-text search (tsvector) for text search queries"
                )
            if "JOIN" in profile.query.upper():
                profile.recommendations.append(
                    "Review JOIN order and ensure foreign keys have indexes"
                )
            if "ORDER BY" in profile.query.upper():
                profile.recommendations.append(
                    "Consider adding index that includes ORDER BY columns"
                )

    def verify_indexes(self) -> Dict[str, List[IndexProfile]]:
        """Verify expected indexes exist."""
        results = {}

        if self.demo_mode:
            # Generate mock index data
            for table, indexes in EXPECTED_INDEXES.items():
                results[table] = []
                for idx_def in indexes:
                    import random
                    profile = IndexProfile(
                        name=idx_def["name"],
                        table=table,
                        columns=idx_def["columns"],
                        exists=random.random() > 0.1,
                        size_bytes=random.randint(10000, 1000000),
                        usage_count=random.randint(0, 1000),
                    )
                    results[table].append(profile)
                    self.index_profiles[idx_def["name"]] = profile
            return results

        # Query actual indexes
        from sqlalchemy import text
        from sqlalchemy.orm import Session

        session = Session(self.engine)
        try:
            for table, expected_indexes in EXPECTED_INDEXES.items():
                results[table] = []

                # Get actual indexes
                idx_query = text("""
                    SELECT
                        i.relname as index_name,
                        a.attname as column_name,
                        ix.indisunique,
                        ix.indisprimary,
                        pg_relation_size(i.oid) as index_size
                    FROM pg_class t
                    JOIN pg_index ix ON t.oid = ix.indrelid
                    JOIN pg_class i ON i.oid = ix.indexrelid
                    JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
                    WHERE t.relname = :table_name
                    ORDER BY i.relname, a.attnum
                """)

                result = session.execute(idx_query, {"table_name": table})
                actual_indexes = {}
                for row in result:
                    idx_name = row[0]
                    if idx_name not in actual_indexes:
                        actual_indexes[idx_name] = {
                            "columns": [],
                            "is_unique": row[2],
                            "is_primary": row[3],
                            "size_bytes": row[4],
                        }
                    actual_indexes[idx_name]["columns"].append(row[1])

                # Check expected indexes
                for idx_def in expected_indexes:
                    profile = IndexProfile(
                        name=idx_def["name"],
                        table=table,
                        columns=idx_def["columns"],
                    )

                    if idx_def["name"] in actual_indexes:
                        actual = actual_indexes[idx_def["name"]]
                        profile.exists = True
                        profile.is_unique = actual["is_unique"]
                        profile.is_primary = actual["is_primary"]
                        profile.size_bytes = actual["size_bytes"]
                    else:
                        profile.exists = False

                    results[table].append(profile)
                    self.index_profiles[idx_def["name"]] = profile

        finally:
            session.close()

        return results

    def profile_all(self, categories: List[str] = None, iterations: int = 10) -> Dict[str, QueryProfile]:
        """Profile all queries or those in specified categories."""
        for query_key, query_def in PROFILE_QUERIES.items():
            if categories and query_def["category"] not in categories:
                continue

            try:
                self.profile_query(query_key, iterations)
            except Exception as e:
                logger.error(f"Error profiling {query_key}: {e}")

        return self.profiles

    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive profiling report."""
        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "database_url": self.db_url if not self.demo_mode else "demo_mode",
                "demo_mode": self.demo_mode,
            },
            "summary": {
                "total_queries": len(self.profiles),
                "slow_queries": 0,
                "queries_using_index": 0,
                "queries_seq_scan": 0,
                "total_warnings": 0,
            },
            "categories": {},
            "queries": {},
            "indexes": {},
            "slow_query_report": [],
            "optimization_recommendations": [],
        }

        # Process query profiles
        for key, profile in self.profiles.items():
            report["queries"][key] = profile.to_dict()

            # Update summary
            if profile.is_slow:
                report["summary"]["slow_queries"] += 1
            if profile.uses_index:
                report["summary"]["queries_using_index"] += 1
            if profile.scan_type == "Seq Scan":
                report["summary"]["queries_seq_scan"] += 1
            report["summary"]["total_warnings"] += len(profile.warnings)

            # Group by category
            if profile.category not in report["categories"]:
                report["categories"][profile.category] = {
                    "queries": [],
                    "avg_time_ms": 0.0,
                    "slow_count": 0,
                }
            report["categories"][profile.category]["queries"].append(key)
            if profile.is_slow:
                report["categories"][profile.category]["slow_count"] += 1

        # Calculate category averages
        for cat, data in report["categories"].items():
            times = [
                self.profiles[q].avg_time_ms
                for q in data["queries"]
                if q in self.profiles
            ]
            data["avg_time_ms"] = round(statistics.mean(times), 2) if times else 0

        # Slow query report
        slow_queries = sorted(
            [p for p in self.profiles.values() if p.is_slow],
            key=lambda x: x.slowness_factor,
            reverse=True
        )
        for profile in slow_queries[:10]:
            report["slow_query_report"].append({
                "name": profile.name,
                "category": profile.category,
                "expected_ms": profile.expected_time_ms,
                "actual_ms": round(profile.avg_time_ms, 2),
                "slowness_factor": round(profile.slowness_factor, 2),
                "scan_type": profile.scan_type,
                "recommendations": profile.recommendations,
            })

        # Index report - handle both grouped and flat index profiles
        for idx_name, idx_profile in self.index_profiles.items():
            if idx_profile.table not in report["indexes"]:
                report["indexes"][idx_profile.table] = []
            report["indexes"][idx_profile.table].append({
                "name": idx_profile.name,
                "columns": idx_profile.columns,
                "exists": idx_profile.exists,
                "size_bytes": idx_profile.size_bytes,
            })

        # Generate optimization recommendations
        recommendations = set()
        for profile in self.profiles.values():
            for rec in profile.recommendations:
                recommendations.add(rec)

        # Add index recommendations
        for idx_name, idx_profile in self.index_profiles.items():
            if not idx_profile.exists:
                recommendations.add(
                    f"Create missing index: {idx_name} on {idx_profile.table}({', '.join(idx_profile.columns)})"
                )

        report["optimization_recommendations"] = list(recommendations)

        return report

    def print_report(self, report: Dict[str, Any]):
        """Print report to console."""
        print("\n" + "=" * 80)
        print("SQL QUERY PERFORMANCE PROFILE REPORT")
        print("=" * 80)
        print(f"Generated: {report['metadata']['generated_at']}")
        print(f"Mode: {'Demo' if report['metadata']['demo_mode'] else 'Live'}")
        print()

        print("SUMMARY")
        print("-" * 40)
        summary = report["summary"]
        print(f"Total queries profiled: {summary['total_queries']}")
        print(f"Slow queries: {summary['slow_queries']}")
        print(f"Queries using index: {summary['queries_using_index']}")
        print(f"Sequential scans: {summary['queries_seq_scan']}")
        print(f"Total warnings: {summary['total_warnings']}")
        print()

        print("CATEGORY SUMMARY")
        print("-" * 40)
        for cat, data in report["categories"].items():
            print(f"  {cat}: {len(data['queries'])} queries, "
                  f"avg {data['avg_time_ms']:.2f}ms, "
                  f"{data['slow_count']} slow")
        print()

        print("QUERY PROFILES")
        print("-" * 40)
        for key, profile in report["queries"].items():
            status = "[SLOW]" if profile["is_slow"] else "[OK]"
            index_status = "[IDX]" if profile["uses_index"] else "[SEQ]"
            print(f"\n{status} {index_status} {profile['name']}")
            print(f"  Category: {profile['category']}")
            print(f"  Expected: {profile['expected_time_ms']:.2f}ms")
            print(f"  Actual: avg={profile['avg_time_ms']:.2f}ms, "
                  f"p95={profile['p95_time_ms']:.2f}ms")
            print(f"  Scan type: {profile['scan_type']}")
            if profile["warnings"]:
                print("  Warnings:")
                for w in profile["warnings"]:
                    print(f"    - {w}")

        if report["slow_query_report"]:
            print("\nSLOW QUERY REPORT (Top 10)")
            print("-" * 40)
            for i, sq in enumerate(report["slow_query_report"], 1):
                print(f"\n{i}. {sq['name']}")
                print(f"   {sq['slowness_factor']:.1f}x slower than expected")
                print(f"   {sq['actual_ms']:.2f}ms vs {sq['expected_ms']:.2f}ms")
                if sq["recommendations"]:
                    print("   Recommendations:")
                    for rec in sq["recommendations"]:
                        print(f"     - {rec}")

        if report["optimization_recommendations"]:
            print("\nOPTIMIZATION RECOMMENDATIONS")
            print("-" * 40)
            for i, rec in enumerate(report["optimization_recommendations"], 1):
                print(f"  {i}. {rec}")

        print("\n" + "=" * 80)


# ============================================================================
# Demo Mode Profiler
# ============================================================================

def run_demo_profile():
    """Run demonstration profile without database."""
    logger.info("Running in DEMO mode - simulating query profiles")

    profiler = QueryProfiler(demo_mode=True)

    # Profile all queries
    profiler.profile_all(iterations=20)

    # Verify indexes
    profiler.verify_indexes()

    # Generate and print report
    report = profiler.generate_report()
    profiler.print_report(report)

    return report


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="SQL Query Performance Profiler for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--db-url",
        type=str,
        help="Database connection URL (e.g., postgresql://user:pass@localhost/db)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run in demo mode (no database required)"
    )
    parser.add_argument(
        "--query-type",
        type=str,
        choices=["user", "role", "audit", "org", "analytics", "all"],
        default="all",
        help="Query category to profile (default: all)"
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=10,
        help="Number of iterations per query (default: 10)"
    )
    parser.add_argument(
        "--report",
        type=str,
        help="Output file for JSON report"
    )
    parser.add_argument(
        "--verify-indexes",
        action="store_true",
        help="Verify expected indexes exist"
    )
    parser.add_argument(
        "--list-queries",
        action="store_true",
        help="List available queries and exit"
    )

    args = parser.parse_args()

    # List queries mode
    if args.list_queries:
        print("\nAvailable queries:")
        print("-" * 60)
        for key, query_def in PROFILE_QUERIES.items():
            print(f"\n{key}")
            print(f"  Name: {query_def['name']}")
            print(f"  Category: {query_def['category']}")
            print(f"  Expected: {query_def['expected_time_ms']}ms")
            print(f"  Description: {query_def['description']}")
        return

    # Determine mode
    if args.demo:
        report = run_demo_profile()
    elif args.db_url:
        profiler = QueryProfiler(db_url=args.db_url)

        categories = None if args.query_type == "all" else [args.query_type]

        profiler.profile_all(categories=categories, iterations=args.iterations)

        if args.verify_indexes:
            profiler.verify_indexes()

        report = profiler.generate_report()
        profiler.print_report(report)
    else:
        parser.print_help()
        print("\nRun with --demo for demonstration mode or --db-url for live profiling")
        return

    # Save report if requested
    if args.report:
        with open(args.report, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f"\nReport saved to: {args.report}")


if __name__ == "__main__":
    main()
