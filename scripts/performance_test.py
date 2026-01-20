#!/usr/bin/env python3
"""
Performance Testing Script

Tests multi-tenant system performance under various loads.

Usage:
    python scripts/performance_test.py <db_url> --test all
    python scripts/performance_test.py <db_url> --test login
    python scripts/performance_test.py <db_url> --test queries
"""
import argparse
import asyncio
import logging
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Dict, Tuple

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PerformanceTest:
    """Performance testing suite for user management system."""

    def __init__(
        self,
        db_url: str,
        api_base_url: str = "http://localhost:8000",
    ):
        self.db_url = db_url
        self.api_base_url = api_base_url
        self.engine = create_engine(db_url)
        self.results = {}

    def run_query_test(
        self,
        query: str,
        iterations: int = 100,
        description: str = "Query"
    ) -> Dict:
        """
        Run a database query multiple times and measure performance.

        Args:
            query: SQL query to execute
            iterations: Number of times to run query
            description: Test description

        Returns:
            Dictionary with performance metrics
        """
        logger.info(f"\n[Testing] {description}")
        logger.info(f"Running {iterations} iterations...")

        durations = []
        session = Session(self.engine)

        try:
            # Warm-up run
            session.execute(text(query))

            # Actual test runs
            for i in range(iterations):
                start_time = time.time()
                session.execute(text(query))
                duration = (time.time() - start_time) * 1000  # Convert to ms
                durations.append(duration)

                if (i + 1) % 20 == 0:
                    logger.info(f"  Progress: {i + 1}/{iterations}")

        finally:
            session.close()

        # Calculate statistics
        result = {
            "description": description,
            "iterations": iterations,
            "mean": statistics.mean(durations),
            "median": statistics.median(durations),
            "min": min(durations),
            "max": max(durations),
            "p95": statistics.quantiles(durations, n=20)[18],  # 95th percentile
            "p99": statistics.quantiles(durations, n=100)[98],  # 99th percentile
        }

        logger.info(f"✅ Results:")
        logger.info(f"  Mean:   {result['mean']:.2f}ms")
        logger.info(f"  Median: {result['median']:.2f}ms")
        logger.info(f"  P95:    {result['p95']:.2f}ms")
        logger.info(f"  P99:    {result['p99']:.2f}ms")
        logger.info(f"  Min:    {result['min']:.2f}ms")
        logger.info(f"  Max:    {result['max']:.2f}ms")

        return result

    async def run_api_load_test(
        self,
        endpoint: str,
        method: str = "GET",
        json_data: Dict = None,
        concurrent_users: int = 100,
        requests_per_user: int = 10,
        description: str = "API Load Test"
    ) -> Dict:
        """
        Run concurrent API requests to test load handling.

        Args:
            endpoint: API endpoint path
            method: HTTP method
            json_data: Request body (for POST/PUT)
            concurrent_users: Number of concurrent users
            requests_per_user: Requests per user
            description: Test description

        Returns:
            Dictionary with performance metrics
        """
        logger.info(f"\n[Testing] {description}")
        logger.info(f"Concurrent users: {concurrent_users}")
        logger.info(f"Requests per user: {requests_per_user}")
        logger.info(f"Total requests: {concurrent_users * requests_per_user}")

        url = f"{self.api_base_url}{endpoint}"
        durations = []
        errors = []

        async def make_request(client: httpx.AsyncClient, user_id: int):
            """Make a single API request."""
            for i in range(requests_per_user):
                start_time = time.time()
                try:
                    if method == "GET":
                        response = await client.get(url)
                    elif method == "POST":
                        response = await client.post(url, json=json_data)
                    else:
                        raise ValueError(f"Unsupported method: {method}")

                    duration = (time.time() - start_time) * 1000
                    durations.append(duration)

                    if response.status_code >= 400:
                        errors.append(f"User {user_id}, Request {i}: {response.status_code}")

                except Exception as e:
                    errors.append(f"User {user_id}, Request {i}: {str(e)}")

        # Run concurrent requests
        async with httpx.AsyncClient(timeout=30.0) as client:
            tasks = [make_request(client, i) for i in range(concurrent_users)]
            await asyncio.gather(*tasks)

        # Calculate statistics
        if not durations:
            logger.error("❌ All requests failed!")
            return {"error": "All requests failed", "errors": errors}

        result = {
            "description": description,
            "concurrent_users": concurrent_users,
            "requests_per_user": requests_per_user,
            "total_requests": len(durations) + len(errors),
            "successful_requests": len(durations),
            "failed_requests": len(errors),
            "success_rate": len(durations) / (len(durations) + len(errors)) * 100,
            "mean": statistics.mean(durations),
            "median": statistics.median(durations),
            "min": min(durations),
            "max": max(durations),
            "p95": statistics.quantiles(durations, n=20)[18],
            "p99": statistics.quantiles(durations, n=100)[98],
        }

        logger.info(f"✅ Results:")
        logger.info(f"  Success rate: {result['success_rate']:.2f}%")
        logger.info(f"  Mean:   {result['mean']:.2f}ms")
        logger.info(f"  Median: {result['median']:.2f}ms")
        logger.info(f"  P95:    {result['p95']:.2f}ms")
        logger.info(f"  P99:    {result['p99']:.2f}ms")

        if errors:
            logger.warning(f"⚠️  {len(errors)} errors occurred")
            for error in errors[:5]:  # Show first 5 errors
                logger.warning(f"  {error}")

        return result

    def test_organization_queries(self) -> Dict:
        """Test organization-filtered queries."""
        logger.info("\n" + "="*60)
        logger.info("ORGANIZATION QUERY PERFORMANCE")
        logger.info("="*60)

        results = {}

        # Test 1: Simple organization filter
        results["users_by_org"] = self.run_query_test(
            "SELECT * FROM users WHERE organization_id = 1;",
            iterations=100,
            description="Users by organization (simple filter)"
        )

        # Test 2: Organization with JOIN
        results["users_with_roles"] = self.run_query_test(
            """
            SELECT u.*, r.name as role_name
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            WHERE u.organization_id = 1;
            """,
            iterations=100,
            description="Users with roles (JOIN query)"
        )

        # Test 3: Composite index usage
        results["user_by_org_username"] = self.run_query_test(
            "SELECT * FROM users WHERE organization_id = 1 AND username = 'admin';",
            iterations=100,
            description="User lookup by org + username"
        )

        # Test 4: Covering index usage
        results["user_list_covering"] = self.run_query_test(
            """
            SELECT username, email, full_name
            FROM users
            WHERE organization_id = 1 AND is_active = true
            ORDER BY created_at DESC
            LIMIT 50;
            """,
            iterations=100,
            description="User list with covering index"
        )

        return results

    def test_audit_log_queries(self) -> Dict:
        """Test audit log queries."""
        logger.info("\n" + "="*60)
        logger.info("AUDIT LOG QUERY PERFORMANCE")
        logger.info("="*60)

        results = {}

        # Test 1: Recent audit logs by organization
        results["recent_audit_logs"] = self.run_query_test(
            """
            SELECT *
            FROM audit_logs
            WHERE organization_id = 1
            AND created_at > NOW() - INTERVAL '7 days'
            ORDER BY created_at DESC
            LIMIT 100;
            """,
            iterations=100,
            description="Recent audit logs (7 days)"
        )

        # Test 2: Audit logs by action and user
        results["audit_by_action_user"] = self.run_query_test(
            """
            SELECT *
            FROM audit_logs
            WHERE organization_id = 1
            AND action = 'user.login'
            AND user_id = '00000000-0000-0000-0000-000000000001'
            ORDER BY created_at DESC
            LIMIT 50;
            """,
            iterations=100,
            description="Audit logs by action and user"
        )

        return results

    def test_index_effectiveness(self) -> Dict:
        """Test index effectiveness using EXPLAIN ANALYZE."""
        logger.info("\n" + "="*60)
        logger.info("INDEX EFFECTIVENESS ANALYSIS")
        logger.info("="*60)

        session = Session(self.engine)
        results = {}

        try:
            # Test query plans
            queries = [
                ("users_by_org", "SELECT * FROM users WHERE organization_id = 1;"),
                ("users_org_username", "SELECT * FROM users WHERE organization_id = 1 AND username = 'admin';"),
                ("roles_by_org", "SELECT * FROM roles WHERE organization_id = 1;"),
                ("audit_logs_recent", "SELECT * FROM audit_logs WHERE organization_id = 1 AND created_at > NOW() - INTERVAL '1 day';"),
            ]

            for name, query in queries:
                logger.info(f"\n[Analyzing] {name}")
                result = session.execute(text(f"EXPLAIN ANALYZE {query}"))
                plan = "\n".join([row[0] for row in result])

                # Check if index is used
                uses_index = "Index" in plan and "Seq Scan" not in plan
                execution_time = None

                # Extract execution time
                for line in plan.split("\n"):
                    if "Execution Time:" in line:
                        execution_time = float(line.split(":")[1].strip().split()[0])

                results[name] = {
                    "uses_index": uses_index,
                    "execution_time_ms": execution_time,
                    "plan": plan
                }

                logger.info(f"  Index used: {'✅ Yes' if uses_index else '❌ No'}")
                if execution_time:
                    logger.info(f"  Execution time: {execution_time:.2f}ms")

        finally:
            session.close()

        return results

    async def test_login_load(self) -> Dict:
        """Test login API under load."""
        logger.info("\n" + "="*60)
        logger.info("LOGIN API LOAD TEST")
        logger.info("="*60)

        result = await self.run_api_load_test(
            endpoint="/api/auth/login",
            method="POST",
            json_data={
                "username": "admin",
                "password": "admin123",
                "organization_id": 1
            },
            concurrent_users=100,
            requests_per_user=5,
            description="Login API (100 concurrent users)"
        )

        # Check SLA: < 500ms average, < 1s P99
        if result.get("mean", float('inf')) < 500 and result.get("p99", float('inf')) < 1000:
            logger.info("✅ Login performance meets SLA")
        else:
            logger.warning("⚠️  Login performance below SLA")

        return result

    def generate_report(self) -> str:
        """Generate performance test report."""
        report = []
        report.append("\n" + "="*60)
        report.append("PERFORMANCE TEST REPORT")
        report.append("="*60)
        report.append(f"Timestamp: {datetime.now().isoformat()}")
        report.append("")

        for test_name, results in self.results.items():
            report.append(f"\n## {test_name}")
            report.append("-" * 60)

            if isinstance(results, dict):
                for key, value in results.items():
                    if isinstance(value, dict):
                        report.append(f"\n### {key}")
                        for k, v in value.items():
                            if isinstance(v, float):
                                report.append(f"  {k}: {v:.2f}")
                            else:
                                report.append(f"  {k}: {v}")
                    else:
                        report.append(f"  {key}: {value}")

        return "\n".join(report)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Performance testing tool"
    )
    parser.add_argument(
        "db_url",
        help="Database connection URL"
    )
    parser.add_argument(
        "--api-url",
        default="http://localhost:8000",
        help="API base URL"
    )
    parser.add_argument(
        "--test",
        choices=["all", "queries", "login", "indexes"],
        default="all",
        help="Test suite to run"
    )
    parser.add_argument(
        "--output",
        help="Output file for report"
    )

    args = parser.parse_args()

    tester = PerformanceTest(args.db_url, args.api_url)

    try:
        if args.test in ["all", "queries"]:
            tester.results["organization_queries"] = tester.test_organization_queries()
            tester.results["audit_log_queries"] = tester.test_audit_log_queries()

        if args.test in ["all", "indexes"]:
            tester.results["index_effectiveness"] = tester.test_index_effectiveness()

        if args.test in ["all", "login"]:
            tester.results["login_load"] = asyncio.run(tester.test_login_load())

        # Generate report
        report = tester.generate_report()
        print(report)

        if args.output:
            with open(args.output, "w") as f:
                f.write(report)
            logger.info(f"\n✅ Report saved to {args.output}")

        sys.exit(0)

    except Exception as e:
        logger.error(f"\n❌ Performance test failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
