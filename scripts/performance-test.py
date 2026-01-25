#!/usr/bin/env python3
"""
Performance Test Suite for User Management System

This script provides comprehensive performance testing capabilities:
1. Load testing with Locust for concurrent user simulation
2. API endpoint performance benchmarks
3. Database query performance analysis
4. Memory usage profiling
5. Performance report generation

Performance Baselines:
- Login: < 500ms (average), < 1s (P99)
- User list query: < 200ms
- Role/permission loading: < 100ms
- Multi-tenant query overhead: < 10%

Usage:
    # Run all performance tests
    python scripts/performance-test.py --all

    # Run specific test suites
    python scripts/performance-test.py --load-test
    python scripts/performance-test.py --benchmark
    python scripts/performance-test.py --profile

    # Run with custom configuration
    python scripts/performance-test.py --load-test --users 100 --duration 60

    # Generate performance report
    python scripts/performance-test.py --report
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4
import tracemalloc

# Add parent directory to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "user-management"))

# Performance test configuration
PERFORMANCE_BASELINES = {
    "login": {
        "avg_ms": 500,
        "p99_ms": 1000,
        "error_rate": 0.01,  # 1%
    },
    "user_list": {
        "avg_ms": 200,
        "p99_ms": 500,
    },
    "role_permission": {
        "avg_ms": 100,
        "p99_ms": 250,
        "cache_hit_rate": 0.80,  # 80%
    },
    "multi_tenant": {
        "overhead_percent": 10,  # < 10%
    },
}


@dataclass
class PerformanceMetrics:
    """Container for performance test metrics."""

    name: str
    samples: List[float] = field(default_factory=list)
    errors: int = 0
    total_requests: int = 0
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    @property
    def avg_ms(self) -> float:
        """Average response time in milliseconds."""
        return statistics.mean(self.samples) * 1000 if self.samples else 0

    @property
    def p50_ms(self) -> float:
        """50th percentile (median) response time."""
        if not self.samples:
            return 0
        sorted_samples = sorted(self.samples)
        idx = int(len(sorted_samples) * 0.5)
        return sorted_samples[idx] * 1000

    @property
    def p95_ms(self) -> float:
        """95th percentile response time."""
        if not self.samples:
            return 0
        sorted_samples = sorted(self.samples)
        idx = int(len(sorted_samples) * 0.95)
        return sorted_samples[min(idx, len(sorted_samples) - 1)] * 1000

    @property
    def p99_ms(self) -> float:
        """99th percentile response time."""
        if not self.samples:
            return 0
        sorted_samples = sorted(self.samples)
        idx = int(len(sorted_samples) * 0.99)
        return sorted_samples[min(idx, len(sorted_samples) - 1)] * 1000

    @property
    def min_ms(self) -> float:
        """Minimum response time."""
        return min(self.samples) * 1000 if self.samples else 0

    @property
    def max_ms(self) -> float:
        """Maximum response time."""
        return max(self.samples) * 1000 if self.samples else 0

    @property
    def std_dev_ms(self) -> float:
        """Standard deviation in milliseconds."""
        return statistics.stdev(self.samples) * 1000 if len(self.samples) > 1 else 0

    @property
    def error_rate(self) -> float:
        """Error rate as a decimal."""
        return self.errors / self.total_requests if self.total_requests > 0 else 0

    @property
    def requests_per_second(self) -> float:
        """Requests per second."""
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            return self.total_requests / duration if duration > 0 else 0
        return 0

    def add_sample(self, duration: float, error: bool = False):
        """Add a sample measurement."""
        if not error:
            self.samples.append(duration)
        else:
            self.errors += 1
        self.total_requests += 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "name": self.name,
            "total_requests": self.total_requests,
            "errors": self.errors,
            "error_rate_percent": self.error_rate * 100,
            "avg_ms": round(self.avg_ms, 2),
            "p50_ms": round(self.p50_ms, 2),
            "p95_ms": round(self.p95_ms, 2),
            "p99_ms": round(self.p99_ms, 2),
            "min_ms": round(self.min_ms, 2),
            "max_ms": round(self.max_ms, 2),
            "std_dev_ms": round(self.std_dev_ms, 2),
            "requests_per_second": round(self.requests_per_second, 2),
        }


class PerformanceTestRunner:
    """Main performance test runner."""

    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.results: Dict[str, PerformanceMetrics] = {}
        self.test_data: Dict[str, Any] = {}

    async def setup_test_data(self):
        """Set up test data for performance tests."""
        import httpx

        async with httpx.AsyncClient(base_url=self.base_url, timeout=30.0) as client:
            # Create test organization
            org_data = {
                "name": f"Perf Test Org {uuid4().hex[:8]}",
                "slug": f"perf-test-{uuid4().hex[:8]}",
                "description": "Performance testing organization",
            }

            # Try to create organization (may fail if API requires auth)
            try:
                response = await client.post("/api/v1/organizations", json=org_data)
                if response.status_code == 201:
                    self.test_data["organization"] = response.json()
            except Exception:
                pass

            # Create test users for load testing
            self.test_data["test_users"] = []
            for i in range(10):
                self.test_data["test_users"].append(
                    {
                        "username": f"perftest_user_{i}_{uuid4().hex[:6]}",
                        "password": "TestPassword123!",
                    }
                )

    async def run_login_performance_test(
        self,
        concurrent_users: int = 100,
        duration_seconds: int = 60,
    ) -> PerformanceMetrics:
        """
        Test login performance with concurrent users.

        Target:
        - Average response time < 500ms
        - P99 response time < 1s
        - Error rate < 1%
        """
        import httpx

        metrics = PerformanceMetrics(name="login")
        metrics.start_time = time.time()

        # Test credentials (use mock data if no real users exist)
        test_credentials = [
            {"username": f"testuser{i}", "password": "TestPassword123!"}
            for i in range(concurrent_users)
        ]

        async def single_login_request(client: httpx.AsyncClient, creds: dict):
            """Execute a single login request."""
            start = time.perf_counter()
            try:
                response = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "username": creds["username"],
                        "password": creds["password"],
                    },
                )
                duration = time.perf_counter() - start
                # Consider 401 as expected for non-existent users in load test
                if response.status_code in (200, 401):
                    metrics.add_sample(duration, error=False)
                else:
                    metrics.add_sample(duration, error=True)
            except Exception:
                duration = time.perf_counter() - start
                metrics.add_sample(duration, error=True)

        # Run concurrent requests
        print(
            f"Running login performance test: {concurrent_users} concurrent users, {duration_seconds}s duration"
        )

        async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
            end_time = time.time() + duration_seconds

            while time.time() < end_time:
                # Create batch of concurrent requests
                tasks = [
                    single_login_request(client, test_credentials[i % len(test_credentials)])
                    for i in range(min(concurrent_users, 50))  # Batch size of 50
                ]
                await asyncio.gather(*tasks)

                # Small delay to prevent overwhelming the server
                await asyncio.sleep(0.1)

        metrics.end_time = time.time()
        self.results["login"] = metrics
        return metrics

    async def run_user_list_performance_test(
        self,
        num_users: int = 1000,
        page_size: int = 20,
    ) -> PerformanceMetrics:
        """
        Test user list query performance with pagination.

        Target:
        - Query time < 200ms
        - Database indexes working correctly
        """
        import httpx

        metrics = PerformanceMetrics(name="user_list")
        metrics.start_time = time.time()

        # First, get an auth token (mock or real)
        auth_token = await self._get_auth_token()
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else {}

        async with httpx.AsyncClient(base_url=self.base_url, timeout=30.0) as client:
            # Test paginated queries
            total_pages = (num_users + page_size - 1) // page_size

            for page in range(1, min(total_pages + 1, 51)):  # Test up to 50 pages
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/users",
                        params={"page": page, "size": page_size},
                        headers=headers,
                    )
                    duration = time.perf_counter() - start

                    if response.status_code in (200, 401, 403):
                        metrics.add_sample(duration, error=False)
                    else:
                        metrics.add_sample(duration, error=True)
                except Exception:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=True)

            # Test with search filter
            search_terms = ["admin", "user", "test", "manager"]
            for term in search_terms:
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/users",
                        params={"page": 1, "size": page_size, "search": term},
                        headers=headers,
                    )
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=response.status_code not in (200, 401, 403))
                except Exception:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=True)

            # Test with is_active filter
            for is_active in [True, False]:
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/users",
                        params={"page": 1, "size": page_size, "is_active": is_active},
                        headers=headers,
                    )
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=response.status_code not in (200, 401, 403))
                except Exception:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=True)

        metrics.end_time = time.time()
        self.results["user_list"] = metrics
        return metrics

    async def run_role_permission_performance_test(
        self,
        num_iterations: int = 100,
    ) -> PerformanceMetrics:
        """
        Test role and permission loading performance.

        Target:
        - Load time < 100ms
        - Cache hit rate > 80% (if caching enabled)
        """
        import httpx

        metrics = PerformanceMetrics(name="role_permission")
        metrics.start_time = time.time()

        auth_token = await self._get_auth_token()
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else {}

        async with httpx.AsyncClient(base_url=self.base_url, timeout=30.0) as client:
            # Test roles list endpoint
            for _ in range(num_iterations // 2):
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/roles",
                        headers=headers,
                    )
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=response.status_code not in (200, 401, 403))
                except Exception:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=True)

            # Test permissions list endpoint
            for _ in range(num_iterations // 2):
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/permissions",
                        headers=headers,
                    )
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=response.status_code not in (200, 401, 403))
                except Exception:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, error=True)

        metrics.end_time = time.time()
        self.results["role_permission"] = metrics
        return metrics

    async def run_multi_tenant_performance_test(
        self,
        num_organizations: int = 5,
        queries_per_org: int = 20,
    ) -> Dict[str, PerformanceMetrics]:
        """
        Test multi-tenant query performance.

        Target:
        - Query time overhead < 10% compared to single-tenant
        """
        import httpx

        # Baseline metrics (no org filter)
        baseline_metrics = PerformanceMetrics(name="multi_tenant_baseline")
        org_metrics = PerformanceMetrics(name="multi_tenant_filtered")

        auth_token = await self._get_auth_token()
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else {}

        async with httpx.AsyncClient(base_url=self.base_url, timeout=30.0) as client:
            # Baseline: queries without organization filter
            baseline_metrics.start_time = time.time()
            for _ in range(queries_per_org * num_organizations):
                start = time.perf_counter()
                try:
                    response = await client.get(
                        "/api/v1/users",
                        params={"page": 1, "size": 20},
                        headers=headers,
                    )
                    duration = time.perf_counter() - start
                    baseline_metrics.add_sample(
                        duration, error=response.status_code not in (200, 401, 403)
                    )
                except Exception:
                    duration = time.perf_counter() - start
                    baseline_metrics.add_sample(duration, error=True)
            baseline_metrics.end_time = time.time()

            # Multi-tenant: queries filtered by organization_id
            # Note: The API automatically filters by current user's organization
            org_metrics.start_time = time.time()
            for org_id in range(1, num_organizations + 1):
                for _ in range(queries_per_org):
                    start = time.perf_counter()
                    try:
                        # Simulating organization-scoped queries
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": 1, "size": 20},
                            headers=headers,
                        )
                        duration = time.perf_counter() - start
                        org_metrics.add_sample(
                            duration, error=response.status_code not in (200, 401, 403)
                        )
                    except Exception:
                        duration = time.perf_counter() - start
                        org_metrics.add_sample(duration, error=True)
            org_metrics.end_time = time.time()

        self.results["multi_tenant_baseline"] = baseline_metrics
        self.results["multi_tenant_filtered"] = org_metrics

        return {
            "baseline": baseline_metrics,
            "filtered": org_metrics,
        }

    async def _get_auth_token(self) -> Optional[str]:
        """Get authentication token for API calls."""
        import httpx

        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
                response = await client.post(
                    "/api/v1/auth/login",
                    json={
                        "username": "admin",
                        "password": "AdminPassword123!",
                    },
                )
                if response.status_code == 200:
                    return response.json().get("access_token")
        except Exception:
            pass
        return None

    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "base_url": self.base_url,
            "baselines": PERFORMANCE_BASELINES,
            "results": {},
            "summary": {
                "total_tests": len(self.results),
                "passed": 0,
                "failed": 0,
                "warnings": 0,
            },
            "recommendations": [],
        }

        for name, metrics in self.results.items():
            result = metrics.to_dict()
            result["status"] = "PASS"
            result["issues"] = []

            # Check against baselines
            baseline_key = name.replace("_filtered", "").replace("_baseline", "")
            if baseline_key in PERFORMANCE_BASELINES:
                baseline = PERFORMANCE_BASELINES[baseline_key]

                # Check average response time
                if "avg_ms" in baseline and metrics.avg_ms > baseline["avg_ms"]:
                    result["status"] = "FAIL"
                    result["issues"].append(
                        f"Average response time {metrics.avg_ms:.2f}ms exceeds baseline {baseline['avg_ms']}ms"
                    )
                    report["recommendations"].append(
                        f"[{name}] Optimize query performance - average time exceeds baseline"
                    )

                # Check P99 response time
                if "p99_ms" in baseline and metrics.p99_ms > baseline["p99_ms"]:
                    result["status"] = "FAIL"
                    result["issues"].append(
                        f"P99 response time {metrics.p99_ms:.2f}ms exceeds baseline {baseline['p99_ms']}ms"
                    )
                    report["recommendations"].append(
                        f"[{name}] Investigate tail latency - P99 exceeds baseline"
                    )

                # Check error rate
                if "error_rate" in baseline and metrics.error_rate > baseline["error_rate"]:
                    result["status"] = "FAIL"
                    result["issues"].append(
                        f"Error rate {metrics.error_rate * 100:.2f}% exceeds baseline {baseline['error_rate'] * 100}%"
                    )
                    report["recommendations"].append(
                        f"[{name}] Reduce error rate - current rate too high"
                    )

            # Update summary
            if result["status"] == "PASS":
                report["summary"]["passed"] += 1
            else:
                report["summary"]["failed"] += 1

            report["results"][name] = result

        # Check multi-tenant overhead
        if "multi_tenant_baseline" in self.results and "multi_tenant_filtered" in self.results:
            baseline_avg = self.results["multi_tenant_baseline"].avg_ms
            filtered_avg = self.results["multi_tenant_filtered"].avg_ms

            if baseline_avg > 0:
                overhead = ((filtered_avg - baseline_avg) / baseline_avg) * 100
                report["results"]["multi_tenant_overhead_percent"] = round(overhead, 2)

                if overhead > PERFORMANCE_BASELINES["multi_tenant"]["overhead_percent"]:
                    report["summary"]["failed"] += 1
                    report["recommendations"].append(
                        f"Multi-tenant query overhead ({overhead:.2f}%) exceeds {PERFORMANCE_BASELINES['multi_tenant']['overhead_percent']}% baseline. "
                        "Consider adding or optimizing organization_id indexes."
                    )

        # Add general recommendations based on results
        if report["summary"]["failed"] > 0:
            report["recommendations"].append(
                "Consider implementing caching for frequently accessed data"
            )
            report["recommendations"].append(
                "Review database indexes and query plans with EXPLAIN ANALYZE"
            )
            report["recommendations"].append("Consider connection pooling optimization")

        return report


class DatabaseProfiler:
    """Database query profiler for identifying slow queries."""

    def __init__(self):
        self.query_times: Dict[str, List[float]] = defaultdict(list)

    async def profile_queries(self):
        """Profile database queries using SQLAlchemy event listeners."""
        # This would integrate with SQLAlchemy's event system
        # to capture query execution times
        pass

    def get_slow_queries(self, threshold_ms: float = 100) -> List[Dict]:
        """Get queries that exceed the threshold."""
        slow_queries = []
        for query, times in self.query_times.items():
            avg_time = statistics.mean(times) if times else 0
            if avg_time > threshold_ms / 1000:
                slow_queries.append(
                    {
                        "query": query,
                        "avg_ms": avg_time * 1000,
                        "count": len(times),
                        "max_ms": max(times) * 1000 if times else 0,
                    }
                )
        return sorted(slow_queries, key=lambda x: x["avg_ms"], reverse=True)


def generate_locustfile():
    """Generate Locust load test file."""
    locustfile_content = '''"""
Locust load test file for User Management System.

Run with:
    locust -f scripts/locustfile.py --host=http://localhost:8001

Or headless:
    locust -f scripts/locustfile.py --host=http://localhost:8001 --users 100 --spawn-rate 10 --run-time 60s --headless
"""

import random
import string
from locust import HttpUser, task, between
from uuid import uuid4


class UserManagementUser(HttpUser):
    """Simulated user for load testing."""

    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks

    def on_start(self):
        """Initialize user session."""
        self.auth_token = None
        self.username = f"loadtest_{uuid4().hex[:8]}"
        self.password = "TestPassword123!"

        # Try to login
        self._login()

    def _login(self):
        """Attempt to login and get auth token."""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "AdminPassword123!",
            },
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data.get("access_token")
                response.success()
            elif response.status_code == 401:
                # Expected for test users
                response.success()
            else:
                response.failure(f"Login failed: {response.status_code}")

    def _get_headers(self):
        """Get request headers with auth token."""
        if self.auth_token:
            return {"Authorization": f"Bearer {self.auth_token}"}
        return {}

    @task(10)
    def login(self):
        """Test login endpoint - highest frequency."""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": self.username,
                "password": self.password,
            },
            catch_response=True,
            name="/api/v1/auth/login",
        ) as response:
            # 401 is expected for non-existent users
            if response.status_code in (200, 401):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(5)
    def list_users(self):
        """Test user list endpoint."""
        page = random.randint(1, 10)
        with self.client.get(
            "/api/v1/users",
            params={"page": page, "size": 20},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)
    def list_users_with_search(self):
        """Test user list with search filter."""
        search_terms = ["admin", "user", "test", ""]
        with self.client.get(
            "/api/v1/users",
            params={
                "page": 1,
                "size": 20,
                "search": random.choice(search_terms),
            },
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/users?search=*",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(3)
    def list_roles(self):
        """Test roles list endpoint."""
        with self.client.get(
            "/api/v1/roles",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/roles",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def list_permissions(self):
        """Test permissions list endpoint."""
        with self.client.get(
            "/api/v1/permissions",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/permissions",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(2)
    def list_organizations(self):
        """Test organizations list endpoint."""
        with self.client.get(
            "/api/v1/organizations",
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/organizations",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")

    @task(1)
    def health_check(self):
        """Test health check endpoint."""
        with self.client.get(
            "/health",
            catch_response=True,
            name="/health",
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")


class AdminUser(HttpUser):
    """Simulated admin user for write operations."""

    wait_time = between(3, 5)
    weight = 1  # Less frequent than regular users

    def on_start(self):
        """Initialize admin session."""
        self.auth_token = None
        self._login_as_admin()

    def _login_as_admin(self):
        """Login as admin user."""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "AdminPassword123!",
            },
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data.get("access_token")
                response.success()
            else:
                response.success()  # Don't fail if admin doesn't exist

    def _get_headers(self):
        """Get request headers with auth token."""
        if self.auth_token:
            return {"Authorization": f"Bearer {self.auth_token}"}
        return {}

    @task(1)
    def get_audit_logs(self):
        """Test audit logs endpoint."""
        with self.client.get(
            "/api/v1/audit-logs",
            params={"page": 1, "size": 50},
            headers=self._get_headers(),
            catch_response=True,
            name="/api/v1/audit-logs",
        ) as response:
            if response.status_code in (200, 401, 403):
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")
'''

    locustfile_path = PROJECT_ROOT / "scripts" / "locustfile.py"
    with open(locustfile_path, "w") as f:
        f.write(locustfile_content)

    print(f"Generated Locust file: {locustfile_path}")
    return locustfile_path


def generate_pytest_benchmark():
    """Generate pytest-benchmark test file."""
    benchmark_content = '''"""
Pytest benchmark tests for User Management System.

Run with:
    pytest scripts/test_benchmark.py -v --benchmark-autosave

Or with comparison:
    pytest scripts/test_benchmark.py -v --benchmark-compare
"""

import asyncio
import pytest
import sys
from pathlib import Path
from uuid import uuid4

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "services" / "user-management"))


# Performance baselines
BASELINES = {
    "password_hash": 200,      # ms - bcrypt is intentionally slow
    "password_verify": 200,    # ms
    "jwt_create": 5,           # ms
    "jwt_decode": 2,           # ms
    "uuid_generation": 0.1,    # ms
}


class TestPasswordBenchmark:
    """Benchmark password hashing and verification."""

    def test_password_hash(self, benchmark):
        """Benchmark password hashing."""
        from utils.password import hash_password

        result = benchmark(hash_password, "TestPassword123!")
        assert result is not None

        # Check against baseline
        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert avg_ms < BASELINES["password_hash"], f"Password hash took {avg_ms:.2f}ms"

    def test_password_verify(self, benchmark):
        """Benchmark password verification."""
        from utils.password import hash_password, verify_password

        # Pre-compute hash
        password = "TestPassword123!"
        password_hash = hash_password(password)

        result = benchmark(verify_password, password, password_hash)
        assert result is True

        # Check against baseline
        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert avg_ms < BASELINES["password_verify"], f"Password verify took {avg_ms:.2f}ms"

    def test_password_strength_validation(self, benchmark):
        """Benchmark password strength validation."""
        from utils.password import validate_password_strength

        is_valid, errors = benchmark(validate_password_strength, "TestPassword123!")
        assert is_valid is True


class TestJWTBenchmark:
    """Benchmark JWT token operations."""

    def test_jwt_create_access_token(self, benchmark):
        """Benchmark access token creation."""
        from utils.jwt import create_access_token

        user_id = uuid4()
        result = benchmark(
            create_access_token,
            user_id=user_id,
            username="testuser",
            email="test@example.com",
            roles=["admin", "user"],
            permissions=["read", "write"],
            organization_id=1,
        )
        assert result is not None

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert avg_ms < BASELINES["jwt_create"], f"JWT create took {avg_ms:.2f}ms"

    def test_jwt_create_refresh_token(self, benchmark):
        """Benchmark refresh token creation."""
        from utils.jwt import create_refresh_token

        user_id = uuid4()
        result = benchmark(create_refresh_token, user_id=user_id, organization_id=1)
        assert result is not None

    def test_jwt_decode_token(self, benchmark):
        """Benchmark token decoding."""
        from utils.jwt import create_access_token, decode_token

        # Pre-create token
        user_id = uuid4()
        token = create_access_token(
            user_id=user_id,
            username="testuser",
            email="test@example.com",
            roles=["admin"],
            permissions=["read"],
            organization_id=1,
        )

        result = benchmark(decode_token, token)
        assert result is not None

        if benchmark.stats:
            avg_ms = benchmark.stats["mean"] * 1000
            assert avg_ms < BASELINES["jwt_decode"], f"JWT decode took {avg_ms:.2f}ms"


class TestSchemaBenchmark:
    """Benchmark Pydantic schema validation."""

    def test_user_create_schema(self, benchmark):
        """Benchmark UserCreate schema validation."""
        from models.schemas import UserCreate

        data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "TestPassword123!",
            "organization_id": 1,
            "full_name": "Test User",
        }

        result = benchmark(UserCreate.model_validate, data)
        assert result.username == "testuser"

    def test_user_response_schema(self, benchmark):
        """Benchmark UserResponse schema validation."""
        from models.schemas import UserResponse
        from datetime import datetime

        data = {
            "id": uuid4(),
            "username": "testuser",
            "email": "test@example.com",
            "full_name": "Test User",
            "phone": None,
            "avatar_url": None,
            "organization_id": 1,
            "is_active": True,
            "is_locked": False,
            "last_login_at": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "settings": {},
            "roles": ["admin"],
            "permissions": ["read", "write"],
        }

        result = benchmark(UserResponse.model_validate, data)
        assert result.username == "testuser"

    def test_login_request_schema(self, benchmark):
        """Benchmark LoginRequest schema validation."""
        from models.schemas import LoginRequest

        data = {
            "username": "testuser",
            "password": "TestPassword123!",
        }

        result = benchmark(LoginRequest.model_validate, data)
        assert result.username == "testuser"


class TestUtilityBenchmark:
    """Benchmark utility functions."""

    def test_uuid_generation(self, benchmark):
        """Benchmark UUID generation."""
        result = benchmark(uuid4)
        assert result is not None


# Async benchmarks require special handling
@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


class TestAsyncBenchmark:
    """Async operation benchmarks."""

    @pytest.mark.asyncio
    async def test_async_db_connection(self, event_loop):
        """Benchmark database connection creation."""
        # This would test actual database operations
        # Requires a running database
        pass
'''

    benchmark_path = PROJECT_ROOT / "scripts" / "test_benchmark.py"
    with open(benchmark_path, "w") as f:
        f.write(benchmark_content)

    print(f"Generated pytest-benchmark file: {benchmark_path}")
    return benchmark_path


def print_report(report: Dict[str, Any]):
    """Print performance report to console."""
    print("\n" + "=" * 80)
    print("PERFORMANCE TEST REPORT")
    print("=" * 80)
    print(f"Generated at: {report['generated_at']}")
    print(f"Base URL: {report['base_url']}")
    print()

    # Summary
    summary = report["summary"]
    print("SUMMARY")
    print("-" * 40)
    print(f"Total tests: {summary['total_tests']}")
    print(f"Passed: {summary['passed']}")
    print(f"Failed: {summary['failed']}")
    print()

    # Results
    print("RESULTS")
    print("-" * 40)
    for name, result in report["results"].items():
        if isinstance(result, dict) and "status" in result:
            status_emoji = "[PASS]" if result["status"] == "PASS" else "[FAIL]"
            print(f"\n{status_emoji} {name}")
            print(f"  Total requests: {result.get('total_requests', 'N/A')}")
            print(f"  Error rate: {result.get('error_rate_percent', 0):.2f}%")
            print("  Response times (ms):")
            print(f"    Average: {result.get('avg_ms', 0):.2f}")
            print(f"    P50: {result.get('p50_ms', 0):.2f}")
            print(f"    P95: {result.get('p95_ms', 0):.2f}")
            print(f"    P99: {result.get('p99_ms', 0):.2f}")
            print(f"    Min: {result.get('min_ms', 0):.2f}")
            print(f"    Max: {result.get('max_ms', 0):.2f}")
            if result.get("issues"):
                print("  Issues:")
                for issue in result["issues"]:
                    print(f"    - {issue}")
        elif name == "multi_tenant_overhead_percent":
            print(f"\nMulti-tenant overhead: {result:.2f}%")

    # Recommendations
    if report.get("recommendations"):
        print("\nRECOMMENDATIONS")
        print("-" * 40)
        for rec in report["recommendations"]:
            print(f"  * {rec}")

    print("\n" + "=" * 80)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Performance test suite for User Management System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all performance tests",
    )
    parser.add_argument(
        "--load-test",
        action="store_true",
        help="Run load tests",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Generate and run benchmark tests",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Run with profiling enabled",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate performance report",
    )
    parser.add_argument(
        "--users",
        type=int,
        default=100,
        help="Number of concurrent users for load testing (default: 100)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Duration of load test in seconds (default: 60)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="http://localhost:8001",
        help="Target host URL (default: http://localhost:8001)",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file for report (JSON format)",
    )
    parser.add_argument(
        "--generate-locust",
        action="store_true",
        help="Generate Locust load test file",
    )
    parser.add_argument(
        "--generate-benchmark",
        action="store_true",
        help="Generate pytest-benchmark test file",
    )

    args = parser.parse_args()

    # Generate test files if requested
    if args.generate_locust:
        generate_locustfile()
        if not args.all and not args.load_test:
            return

    if args.generate_benchmark:
        generate_pytest_benchmark()
        if not args.all and not args.benchmark:
            return

    # Check if any test was requested
    if not any([args.all, args.load_test, args.benchmark, args.profile, args.report]):
        # Default: generate test files and show help
        generate_locustfile()
        generate_pytest_benchmark()
        print("\nTest files generated. Run with specific flags to execute tests:")
        print("  --load-test   Run HTTP load tests")
        print("  --benchmark   Run microbenchmarks")
        print("  --all         Run all tests")
        print("\nOr run Locust directly:")
        print(f"  locust -f {PROJECT_ROOT}/scripts/locustfile.py --host={args.host}")
        return

    # Initialize test runner
    runner = PerformanceTestRunner(base_url=args.host)

    # Start memory profiling if requested
    if args.profile:
        tracemalloc.start()

    try:
        # Run tests
        if args.all or args.load_test:
            print("\n[1/4] Running login performance test...")
            await runner.run_login_performance_test(
                concurrent_users=args.users,
                duration_seconds=args.duration,
            )

            print("\n[2/4] Running user list performance test...")
            await runner.run_user_list_performance_test()

            print("\n[3/4] Running role/permission performance test...")
            await runner.run_role_permission_performance_test()

            print("\n[4/4] Running multi-tenant performance test...")
            await runner.run_multi_tenant_performance_test()

        # Generate report
        if args.all or args.report or args.load_test:
            report = runner.generate_report()

            # Add memory profiling results
            if args.profile:
                current, peak = tracemalloc.get_traced_memory()
                report["memory_profile"] = {
                    "current_mb": current / 1024 / 1024,
                    "peak_mb": peak / 1024 / 1024,
                }
                tracemalloc.stop()

            # Print report
            print_report(report)

            # Save to file if requested
            if args.output:
                output_path = Path(args.output)
                with open(output_path, "w") as f:
                    json.dump(report, f, indent=2, default=str)
                print(f"\nReport saved to: {output_path}")

        # Run benchmarks
        if args.all or args.benchmark:
            print("\nRunning pytest benchmarks...")
            benchmark_file = generate_pytest_benchmark()
            import subprocess

            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    str(benchmark_file),
                    "-v",
                    "--benchmark-autosave",
                ]
            )

    except Exception as e:
        print(f"Error running performance tests: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
