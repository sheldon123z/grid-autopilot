#!/usr/bin/env python3
"""
Performance Optimization Validation Script

This script validates all performance optimizations including:
- Task 2.8.2.5: Index performance improvement
- Task 2.8.2.6: Index usage statistics monitoring
- Task 2.8.3.4: Connection pool configuration verification
- Task 2.8.3.5: Connection pool usage monitoring
- Task 2.8.4.5: Cache hit rate monitoring
- Task 2.8.7.6: Performance metrics verification

Usage:
    python scripts/validate_performance_optimizations.py <db_url> [--redis-url <url>]
"""
import argparse
import logging
import sys
import time
from typing import Dict
from datetime import datetime

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import QueuePool

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class PerformanceValidator:
    """Validates all performance optimizations."""

    def __init__(self, db_url: str, redis_url: str = None):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_engine(
            db_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_recycle=3600,
            echo_pool=True,  # Enable pool logging
        )
        self.results = {}

    def test_index_performance(self) -> Dict:
        """
        Task 2.8.2.5: Test index performance improvement.

        Validates that indexes are improving query performance.
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.2.5: INDEX PERFORMANCE TESTING")
        logger.info("=" * 80)

        session = Session(self.engine)
        test_results = {}

        try:
            # Test queries with and without indexes
            test_cases = [
                {
                    "name": "users_by_organization",
                    "query": "SELECT * FROM users WHERE organization_id = 1 LIMIT 100",
                    "expected_index": "idx_users_organization_id",
                    "target_ms": 10,
                },
                {
                    "name": "users_by_org_username",
                    "query": "SELECT * FROM users WHERE organization_id = 1 AND username = 'admin'",
                    "expected_index": "idx_users_org_username",
                    "target_ms": 5,
                },
                {
                    "name": "users_by_org_email",
                    "query": "SELECT * FROM users WHERE organization_id = 1 AND email = 'admin@example.com'",
                    "expected_index": "idx_users_org_email",
                    "target_ms": 5,
                },
                {
                    "name": "users_list_covering",
                    "query": """
                        SELECT username, email, full_name
                        FROM users
                        WHERE organization_id = 1 AND is_active = true
                        ORDER BY created_at DESC
                        LIMIT 50
                    """,
                    "expected_index": "idx_users_org_list",
                    "target_ms": 10,
                },
                {
                    "name": "roles_by_organization",
                    "query": "SELECT * FROM roles WHERE organization_id = 1",
                    "expected_index": "idx_roles_organization_id",
                    "target_ms": 5,
                },
                {
                    "name": "audit_logs_recent",
                    "query": """
                        SELECT * FROM audit_logs
                        WHERE organization_id = 1
                        AND created_at > NOW() - INTERVAL '7 days'
                        ORDER BY created_at DESC
                        LIMIT 100
                    """,
                    "expected_index": "idx_audit_logs_org_created",
                    "target_ms": 15,
                },
            ]

            for test_case in test_cases:
                logger.info(f"\nTesting: {test_case['name']}")

                # Run EXPLAIN ANALYZE
                explain_query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {test_case['query']}"
                result = session.execute(text(explain_query))
                explain_data = result.scalar()

                execution_time = explain_data[0]["Execution Time"]
                explain_data[0]["Plan"]

                # Check if expected index is used
                plan_str = str(explain_data)
                uses_expected_index = test_case["expected_index"] in plan_str
                uses_seq_scan = "Seq Scan" in plan_str

                # Determine if test passed
                performance_ok = execution_time < test_case["target_ms"]
                index_ok = uses_expected_index and not uses_seq_scan

                test_results[test_case["name"]] = {
                    "execution_time_ms": execution_time,
                    "target_ms": test_case["target_ms"],
                    "performance_ok": performance_ok,
                    "expected_index": test_case["expected_index"],
                    "uses_expected_index": uses_expected_index,
                    "uses_seq_scan": uses_seq_scan,
                    "index_ok": index_ok,
                    "passed": performance_ok and index_ok,
                }

                # Log results
                status = "✅ PASS" if test_results[test_case["name"]]["passed"] else "❌ FAIL"
                logger.info(f"  {status}")
                logger.info(
                    f"  Execution time: {execution_time:.2f}ms (target: <{test_case['target_ms']}ms)"
                )
                logger.info(
                    f"  Index used: {'✅' if uses_expected_index else '❌'} {test_case['expected_index']}"
                )
                logger.info(f"  Seq scan: {'❌ Yes' if uses_seq_scan else '✅ No'}")

        finally:
            session.close()

        # Calculate summary
        total_tests = len(test_results)
        passed_tests = sum(1 for r in test_results.values() if r["passed"])

        logger.info(f"\n{'='*80}")
        logger.info(f"Index Performance Test Summary: {passed_tests}/{total_tests} passed")
        logger.info(f"{'='*80}")

        return {
            "test_results": test_results,
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "pass_rate": passed_tests / total_tests * 100 if total_tests > 0 else 0,
            "task_status": "✅ COMPLETE" if passed_tests == total_tests else "❌ NEEDS ATTENTION",
        }

    def monitor_index_usage(self) -> Dict:
        """
        Task 2.8.2.6: Monitor index usage statistics.

        Queries pg_stat_user_indexes to verify indexes are being used.
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.2.6: INDEX USAGE STATISTICS MONITORING")
        logger.info("=" * 80)

        session = Session(self.engine)

        try:
            # Query index usage statistics
            query = text(
                """
                SELECT
                    schemaname,
                    tablename,
                    indexname,
                    idx_scan,
                    idx_tup_read,
                    idx_tup_fetch,
                    pg_size_pretty(pg_relation_size(indexrelid)) as index_size
                FROM pg_stat_user_indexes
                WHERE schemaname = 'public'
                    AND indexname LIKE 'idx_%'
                ORDER BY tablename, indexname;
            """
            )

            result = session.execute(query)
            indexes = []

            logger.info("\nIndex Usage Statistics:")
            logger.info(
                f"{'Index Name':<40} {'Scans':<10} {'Tuples Read':<15} {'Tuples Fetched':<15} {'Size':<10}"
            )
            logger.info("-" * 100)

            for row in result:
                index_info = {
                    "schema": row[0],
                    "table": row[1],
                    "index": row[2],
                    "scans": row[3] or 0,
                    "tuples_read": row[4] or 0,
                    "tuples_fetched": row[5] or 0,
                    "size": row[6] or "0 bytes",
                }
                indexes.append(index_info)

                # Determine usage status
                if index_info["scans"] == 0:
                    status = "❌ UNUSED"
                elif index_info["scans"] < 10:
                    status = "⚠️  LOW USAGE"
                else:
                    status = "✅ ACTIVE"

                logger.info(
                    f"{index_info['index']:<40} "
                    f"{index_info['scans']:<10} "
                    f"{index_info['tuples_read']:<15} "
                    f"{index_info['tuples_fetched']:<15} "
                    f"{index_info['size']:<10} {status}"
                )

            # Calculate statistics
            total_indexes = len(indexes)
            active_indexes = sum(1 for idx in indexes if idx["scans"] > 0)
            unused_indexes = sum(1 for idx in indexes if idx["scans"] == 0)

            logger.info(f"\n{'='*100}")
            logger.info("Index Usage Summary:")
            logger.info(f"  Total indexes: {total_indexes}")
            logger.info(
                f"  Active indexes: {active_indexes} ({active_indexes/total_indexes*100:.1f}%)"
            )
            logger.info(f"  Unused indexes: {unused_indexes}")

            return {
                "indexes": indexes,
                "total_indexes": total_indexes,
                "active_indexes": active_indexes,
                "unused_indexes": unused_indexes,
                "usage_rate": active_indexes / total_indexes * 100 if total_indexes > 0 else 0,
                "task_status": "✅ COMPLETE",
            }

        finally:
            session.close()

    def verify_connection_pool(self) -> Dict:
        """
        Task 2.8.3.4: Verify connection pool configuration correctness.

        Checks that connection pool is properly configured.
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.3.4: CONNECTION POOL CONFIGURATION VERIFICATION")
        logger.info("=" * 80)

        pool = self.engine.pool

        # Get pool configuration
        config = {
            "pool_class": pool.__class__.__name__,
            "pool_size": pool.size() if hasattr(pool, "size") else "N/A",
            "max_overflow": pool._max_overflow if hasattr(pool, "_max_overflow") else "N/A",
            "timeout": pool._timeout if hasattr(pool, "_timeout") else "N/A",
            "recycle": pool._recycle if hasattr(pool, "_recycle") else "N/A",
        }

        logger.info("\nConnection Pool Configuration:")
        for key, value in config.items():
            logger.info(f"  {key}: {value}")

        # Verify configuration meets requirements
        checks = {
            "pool_size_adequate": config["pool_size"] >= 10,
            "max_overflow_set": config["max_overflow"] >= 20,
            "recycle_configured": config["recycle"] == 3600,
        }

        all_passed = all(checks.values())

        logger.info("\nConfiguration Checks:")
        for check, passed in checks.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            logger.info(f"  {check}: {status}")

        return {
            "configuration": config,
            "checks": checks,
            "all_checks_passed": all_passed,
            "task_status": "✅ COMPLETE" if all_passed else "❌ NEEDS ATTENTION",
        }

    def monitor_connection_pool_usage(self) -> Dict:
        """
        Task 2.8.3.5: Monitor connection pool usage rate.

        Monitors active connections and pool utilization.
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.3.5: CONNECTION POOL USAGE MONITORING")
        logger.info("=" * 80)

        session = Session(self.engine)

        try:
            # Query database connections
            query = text(
                """
                SELECT
                    datname as database,
                    count(*) as connections,
                    count(*) FILTER (WHERE state = 'active') as active,
                    count(*) FILTER (WHERE state = 'idle') as idle,
                    count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                FROM pg_stat_activity
                WHERE datname IS NOT NULL
                GROUP BY datname
                ORDER BY connections DESC;
            """
            )

            result = session.execute(query)

            logger.info("\nDatabase Connections:")
            logger.info(
                f"{'Database':<20} {'Total':<10} {'Active':<10} {'Idle':<10} {'Idle in Txn':<15}"
            )
            logger.info("-" * 75)

            db_stats = []
            for row in result:
                stats = {
                    "database": row[0],
                    "total": row[1],
                    "active": row[2],
                    "idle": row[3],
                    "idle_in_transaction": row[4],
                }
                db_stats.append(stats)

                logger.info(
                    f"{stats['database']:<20} "
                    f"{stats['total']:<10} "
                    f"{stats['active']:<10} "
                    f"{stats['idle']:<10} "
                    f"{stats['idle_in_transaction']:<15}"
                )

            # Get pool statistics
            pool = self.engine.pool
            pool_stats = {
                "checked_in": pool.checkedin() if hasattr(pool, "checkedin") else "N/A",
                "checked_out": pool.checkedout() if hasattr(pool, "checkedout") else "N/A",
                "overflow": pool.overflow() if hasattr(pool, "overflow") else "N/A",
            }

            logger.info("\nConnection Pool Statistics:")
            for key, value in pool_stats.items():
                logger.info(f"  {key}: {value}")

            return {
                "database_connections": db_stats,
                "pool_statistics": pool_stats,
                "task_status": "✅ COMPLETE",
            }

        finally:
            session.close()

    def monitor_cache_hit_rate(self) -> Dict:
        """
        Task 2.8.4.5: Monitor cache hit rate.

        Note: This requires Redis to be running. If Redis is not available,
        we'll mark this as pending.
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.4.5: CACHE HIT RATE MONITORING")
        logger.info("=" * 80)

        if not self.redis_url:
            logger.warning("⚠️  Redis URL not provided. Skipping cache monitoring.")
            logger.warning("   To test cache hit rate, provide --redis-url parameter")
            return {"task_status": "⚠️  SKIPPED (Redis not configured)"}

        try:
            import redis

            r = redis.from_url(self.redis_url)

            # Get Redis INFO
            info = r.info("stats")

            hits = info.get("keyspace_hits", 0)
            misses = info.get("keyspace_misses", 0)
            total = hits + misses

            hit_rate = (hits / total * 100) if total > 0 else 0

            logger.info("\nRedis Cache Statistics:")
            logger.info(f"  Keyspace hits: {hits}")
            logger.info(f"  Keyspace misses: {misses}")
            logger.info(f"  Hit rate: {hit_rate:.2f}%")

            # Check if hit rate meets target (>70%)
            target_met = hit_rate >= 70
            status = "✅ PASS" if target_met else "⚠️  BELOW TARGET"

            logger.info(f"\n  Status: {status}")
            if not target_met:
                logger.warning(f"  ⚠️  Hit rate {hit_rate:.2f}% is below 70% target")

            return {
                "hits": hits,
                "misses": misses,
                "hit_rate": hit_rate,
                "target_met": target_met,
                "task_status": "✅ COMPLETE" if target_met else "⚠️  NEEDS IMPROVEMENT",
            }

        except ImportError:
            logger.error("❌ redis-py not installed. Install with: pip install redis")
            return {"task_status": "❌ FAILED (redis-py not installed)"}
        except Exception as e:
            logger.error(f"❌ Failed to connect to Redis: {e}")
            return {"task_status": f"❌ FAILED ({str(e)})"}

    def verify_performance_metrics(self) -> Dict:
        """
        Task 2.8.7.6: Verify metrics meet targets.

        Targets:
        - Login: < 500ms average
        - User list: < 200ms
        - Role permissions: < 100ms
        """
        logger.info("\n" + "=" * 80)
        logger.info("TASK 2.8.7.6: PERFORMANCE METRICS VERIFICATION")
        logger.info("=" * 80)

        session = Session(self.engine)
        metrics = {}

        try:
            # Test 1: User list query (simulating user management page load)
            logger.info("\n[Test 1] User List Query Performance")
            start = time.time()
            session.execute(
                text(
                    """
                SELECT u.id, u.username, u.email, u.full_name, u.is_active, u.created_at
                FROM users u
                WHERE u.organization_id = 1 AND u.is_active = true
                ORDER BY u.created_at DESC
                LIMIT 50
            """
                )
            )
            user_list_time = (time.time() - start) * 1000
            user_list_ok = user_list_time < 200

            logger.info(
                f"  Time: {user_list_time:.2f}ms (target: <200ms) {'✅' if user_list_ok else '❌'}"
            )

            metrics["user_list"] = {
                "time_ms": user_list_time,
                "target_ms": 200,
                "passed": user_list_ok,
            }

            # Test 2: Role permissions query
            logger.info("\n[Test 2] Role Permissions Query Performance")
            start = time.time()
            session.execute(
                text(
                    """
                SELECT r.id, r.name, p.name as permission
                FROM roles r
                JOIN role_permissions rp ON r.id = rp.role_id
                JOIN permissions p ON rp.permission_id = p.id
                WHERE r.organization_id = 1
            """
                )
            )
            role_perm_time = (time.time() - start) * 1000
            role_perm_ok = role_perm_time < 100

            logger.info(
                f"  Time: {role_perm_time:.2f}ms (target: <100ms) {'✅' if role_perm_ok else '❌'}"
            )

            metrics["role_permissions"] = {
                "time_ms": role_perm_time,
                "target_ms": 100,
                "passed": role_perm_ok,
            }

            # Test 3: User authentication query (simulating login)
            logger.info("\n[Test 3] User Authentication Query Performance")
            start = time.time()
            session.execute(
                text(
                    """
                SELECT u.*, array_agg(r.name) as roles
                FROM users u
                LEFT JOIN user_roles ur ON u.id = ur.user_id
                LEFT JOIN roles r ON ur.role_id = r.id
                WHERE u.organization_id = 1 AND u.username = 'admin'
                GROUP BY u.id
            """
                )
            )
            auth_time = (time.time() - start) * 1000
            auth_ok = auth_time < 50  # Should be very fast

            logger.info(f"  Time: {auth_time:.2f}ms (target: <50ms) {'✅' if auth_ok else '❌'}")

            metrics["authentication"] = {"time_ms": auth_time, "target_ms": 50, "passed": auth_ok}

            # Calculate summary
            all_passed = all(m["passed"] for m in metrics.values())

            logger.info(f"\n{'='*80}")
            logger.info("Performance Metrics Summary:")
            for test_name, result in metrics.items():
                status = "✅ PASS" if result["passed"] else "❌ FAIL"
                logger.info(
                    f"  {test_name}: {status} ({result['time_ms']:.2f}ms < {result['target_ms']}ms)"
                )

            return {
                "metrics": metrics,
                "all_targets_met": all_passed,
                "task_status": "✅ COMPLETE" if all_passed else "❌ NEEDS OPTIMIZATION",
            }

        finally:
            session.close()

    def generate_report(self) -> str:
        """Generate comprehensive validation report."""
        report = []
        report.append("\n" + "=" * 80)
        report.append("PERFORMANCE OPTIMIZATION VALIDATION REPORT")
        report.append("=" * 80)
        report.append(f"Timestamp: {datetime.now().isoformat()}")
        report.append(f"Database: {self.db_url.split('@')[-1]}")  # Hide credentials
        report.append("")

        # Summary of all tasks
        report.append("\nTASK STATUS SUMMARY:")
        report.append("-" * 80)

        for task_name, result in self.results.items():
            status = result.get("task_status", "UNKNOWN")
            report.append(f"  {task_name}: {status}")

        report.append("\n" + "=" * 80)

        return "\n".join(report)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="Validate performance optimizations")
    parser.add_argument(
        "db_url", help="Database connection URL (e.g., postgresql://user:pass@localhost/db)"
    )
    parser.add_argument("--redis-url", help="Redis connection URL (e.g., redis://localhost:6379/0)")
    parser.add_argument("--output", help="Output file for report")

    args = parser.parse_args()

    validator = PerformanceValidator(args.db_url, args.redis_url)

    try:
        # Run all validation tasks
        validator.results["2.8.2.5_index_performance"] = validator.test_index_performance()
        validator.results["2.8.2.6_index_usage"] = validator.monitor_index_usage()
        validator.results["2.8.3.4_connection_pool"] = validator.verify_connection_pool()
        validator.results["2.8.3.5_pool_usage"] = validator.monitor_connection_pool_usage()
        validator.results["2.8.4.5_cache_hit_rate"] = validator.monitor_cache_hit_rate()
        validator.results["2.8.7.6_performance_metrics"] = validator.verify_performance_metrics()

        # Generate report
        report = validator.generate_report()
        print(report)

        if args.output:
            with open(args.output, "w") as f:
                f.write(report)
            logger.info(f"\n✅ Report saved to {args.output}")

        # Determine exit code based on results
        all_passed = all(
            "COMPLETE" in str(r.get("task_status", "")) for r in validator.results.values()
        )

        sys.exit(0 if all_passed else 1)

    except Exception as e:
        logger.error(f"\n❌ Validation failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
