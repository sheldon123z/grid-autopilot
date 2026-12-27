#!/usr/bin/env python3
"""
Load Testing Script for User Management Service

Comprehensive load testing for Phase 4.2 requirements:
- 4.2.2 Test login performance (100 concurrent users)
- 4.2.3 Test user list query performance (1000 users)
- 4.2.4 Test role/permission loading performance
- 4.2.5 Test multi-tenant query performance (with organization_id filter)

Performance Baselines (SLA):
- Login API: avg < 500ms, P99 < 1000ms, error rate < 1%
- User List (1000 users): avg < 200ms, P99 < 500ms
- Role/Permission Load: avg < 100ms, P99 < 250ms
- Multi-tenant Overhead: < 10%

Usage:
    python load_test.py --all --host http://localhost:8001
    python load_test.py --test login --users 100 --duration 60
    python load_test.py --demo
    python load_test.py --all --report results.json

Dependencies:
    pip install httpx aiohttp asyncio-throttle
"""

import argparse
import asyncio
import json
import logging
import random
import statistics
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# =============================================================================
# SLA Configuration
# =============================================================================

PERFORMANCE_SLA = {
    "login": {
        "description": "Login API with 100 concurrent users",
        "avg_ms": 500,
        "p95_ms": 800,
        "p99_ms": 1000,
        "error_rate_percent": 1.0,
        "min_rps": 50,
    },
    "user_list": {
        "description": "User list query with 1000 users",
        "avg_ms": 200,
        "p95_ms": 400,
        "p99_ms": 500,
        "error_rate_percent": 0.5,
    },
    "user_list_paginated": {
        "description": "Paginated user list (page size 20)",
        "avg_ms": 150,
        "p95_ms": 300,
        "p99_ms": 400,
        "error_rate_percent": 0.5,
    },
    "role_permission": {
        "description": "Role and permission loading",
        "avg_ms": 100,
        "p95_ms": 200,
        "p99_ms": 250,
        "error_rate_percent": 0.5,
        "cache_hit_rate_percent": 80,
    },
    "multi_tenant": {
        "description": "Multi-tenant query (organization_id filter)",
        "overhead_percent": 10,
        "avg_ms": 220,
        "p99_ms": 550,
    },
}


# =============================================================================
# Metrics Collection
# =============================================================================


@dataclass
class LoadTestMetrics:
    """Container for load test metrics with computed properties."""

    name: str
    description: str = ""
    samples: list[float] = field(default_factory=list)
    errors: int = 0
    total_requests: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    status_codes: dict[int, int] = field(default_factory=dict)
    error_messages: list[str] = field(default_factory=list)

    @property
    def successful_requests(self) -> int:
        return self.total_requests - self.errors

    @property
    def duration_seconds(self) -> float:
        return self.end_time - self.start_time if self.end_time > self.start_time else 0.0

    @property
    def requests_per_second(self) -> float:
        return self.total_requests / self.duration_seconds if self.duration_seconds > 0 else 0.0

    @property
    def throughput_successful_rps(self) -> float:
        return (
            self.successful_requests / self.duration_seconds if self.duration_seconds > 0 else 0.0
        )

    @property
    def error_rate_percent(self) -> float:
        return (self.errors / self.total_requests * 100) if self.total_requests > 0 else 0.0

    def _to_ms(self, seconds: float) -> float:
        return seconds * 1000

    def _percentile(self, p: float) -> float:
        if not self.samples:
            return 0.0
        sorted_samples = sorted(self.samples)
        idx = min(int(len(sorted_samples) * p / 100), len(sorted_samples) - 1)
        return self._to_ms(sorted_samples[idx])

    @property
    def avg_ms(self) -> float:
        return self._to_ms(statistics.mean(self.samples)) if self.samples else 0.0

    @property
    def min_ms(self) -> float:
        return self._to_ms(min(self.samples)) if self.samples else 0.0

    @property
    def max_ms(self) -> float:
        return self._to_ms(max(self.samples)) if self.samples else 0.0

    @property
    def median_ms(self) -> float:
        return self._to_ms(statistics.median(self.samples)) if self.samples else 0.0

    @property
    def std_dev_ms(self) -> float:
        return self._to_ms(statistics.stdev(self.samples)) if len(self.samples) > 1 else 0.0

    @property
    def p50_ms(self) -> float:
        return self._percentile(50)

    @property
    def p75_ms(self) -> float:
        return self._percentile(75)

    @property
    def p90_ms(self) -> float:
        return self._percentile(90)

    @property
    def p95_ms(self) -> float:
        return self._percentile(95)

    @property
    def p99_ms(self) -> float:
        return self._percentile(99)

    def add_sample(
        self,
        duration: float,
        status_code: int = 200,
        error: bool = False,
        error_msg: str | None = None,
    ) -> None:
        """Add a sample measurement."""
        self.total_requests += 1
        self.status_codes[status_code] = self.status_codes.get(status_code, 0) + 1

        if error:
            self.errors += 1
            if error_msg and len(self.error_messages) < 10:
                self.error_messages.append(error_msg)
        else:
            self.samples.append(duration)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "description": self.description,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "errors": self.errors,
            "error_rate_percent": round(self.error_rate_percent, 2),
            "duration_seconds": round(self.duration_seconds, 2),
            "requests_per_second": round(self.requests_per_second, 2),
            "throughput_successful_rps": round(self.throughput_successful_rps, 2),
            "response_times_ms": {
                "avg": round(self.avg_ms, 2),
                "min": round(self.min_ms, 2),
                "max": round(self.max_ms, 2),
                "median": round(self.median_ms, 2),
                "std_dev": round(self.std_dev_ms, 2),
                "p50": round(self.p50_ms, 2),
                "p75": round(self.p75_ms, 2),
                "p90": round(self.p90_ms, 2),
                "p95": round(self.p95_ms, 2),
                "p99": round(self.p99_ms, 2),
            },
            "status_codes": self.status_codes,
            "sample_errors": self.error_messages[:5],
        }


@dataclass
class SLACheckResult:
    """Result of SLA check."""

    metric_name: str
    sla_name: str
    expected: float
    actual: float
    passed: bool
    message: str


def check_sla(metrics: LoadTestMetrics, sla_key: str) -> list[SLACheckResult]:
    """Check metrics against SLA requirements."""
    results = []
    sla = PERFORMANCE_SLA.get(sla_key, {})

    checks = [
        ("avg_ms", "Average Response Time", metrics.avg_ms, "ms", "<="),
        ("p95_ms", "P95 Response Time", metrics.p95_ms, "ms", "<="),
        ("p99_ms", "P99 Response Time", metrics.p99_ms, "ms", "<="),
        ("error_rate_percent", "Error Rate", metrics.error_rate_percent, "%", "<="),
        ("min_rps", "Minimum Throughput", metrics.throughput_successful_rps, " RPS", ">="),
    ]

    for sla_field, sla_name, actual_value, unit, operator in checks:
        if sla_field not in sla:
            continue

        expected = sla[sla_field]
        passed = actual_value <= expected if operator == "<=" else actual_value >= expected
        op_symbol = "<=" if operator == "<=" else ">="

        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name=sla_name,
                expected=expected,
                actual=round(actual_value, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: {sla_name.lower()} {actual_value:.2f}{unit} {op_symbol if passed else ('>' if operator == '<=' else '<')} {expected}{unit}",
            )
        )

    return results


# =============================================================================
# HTTP Client Mixin
# =============================================================================


class HTTPRequestMixin:
    """Mixin providing common HTTP request patterns for load testing."""

    base_url: str
    timeout: float
    demo_mode: bool
    auth_token: str | None

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def _demo_request(self, delay_base: float = 0.05) -> tuple[float, int, bool, str | None]:
        """Simulate a request in demo mode."""
        delay = max(0.01, delay_base + random.gauss(0, delay_base * 0.3))

        if random.random() < 0.05:  # 5% slow requests
            delay *= 3

        await asyncio.sleep(delay)

        if random.random() < 0.005:  # 0.5% error rate
            return delay, 500, True, "Simulated server error"

        return delay, 200, False, None

    async def _http_request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        json_data: dict | None = None,
        valid_statuses: tuple[int, ...] = (200,),
    ) -> tuple[float, int, bool, str | None]:
        """Execute an HTTP request and return timing/status info."""
        import httpx

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.request(
                    method=method,
                    url=path,
                    params=params,
                    json=json_data,
                    headers=self._get_headers(),
                )
                duration = time.perf_counter() - start
                error = response.status_code not in valid_statuses
                return duration, response.status_code, error, None
        except Exception as e:
            duration = time.perf_counter() - start
            return duration, 0, True, str(e)

    async def _execute_request(
        self,
        metrics: LoadTestMetrics,
        demo_delay: float,
        method: str = "GET",
        path: str = "",
        params: dict | None = None,
        json_data: dict | None = None,
        valid_statuses: tuple[int, ...] = (200, 401, 403),
    ) -> None:
        """Execute a request (demo or real) and record metrics."""
        if self.demo_mode:
            duration, status, error, msg = await self._demo_request(demo_delay)
        else:
            duration, status, error, msg = await self._http_request(
                method, path, params, json_data, valid_statuses
            )
        metrics.add_sample(duration, status, error, msg)


# =============================================================================
# Load Test Runner
# =============================================================================


class LoadTestRunner(HTTPRequestMixin):
    """Load test runner with async HTTP client."""

    def __init__(
        self,
        base_url: str = "http://localhost:8001",
        timeout: float = 30.0,
        demo_mode: bool = False,
    ):
        self.base_url = base_url
        self.timeout = timeout
        self.demo_mode = demo_mode
        self.auth_token: str | None = None
        self.results: dict[str, LoadTestMetrics] = {}

    async def _get_auth_token(self) -> str | None:
        """Get authentication token for API calls."""
        if self.demo_mode:
            return "mock_token_for_demo"

        try:
            import httpx

            async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
                response = await client.post(
                    "/api/v1/auth/login",
                    json={"username": "admin", "password": "AdminPassword123!"},
                )
                if response.status_code == 200:
                    return response.json().get("access_token")
        except Exception as e:
            logger.warning(f"Could not get auth token: {e}")
        return None

    async def _run_concurrent_test(
        self,
        test_fn: Callable,
        iterations: int,
        concurrent: int,
        description: str = "",
    ) -> None:
        """Run a test function concurrently with semaphore control."""
        semaphore = asyncio.Semaphore(concurrent)

        async def wrapped(*args, **kwargs):
            async with semaphore:
                await test_fn(*args, **kwargs)

        tasks = [wrapped() for _ in range(iterations)]
        await asyncio.gather(*tasks)

    def _log_test_results(self, test_name: str, metrics: LoadTestMetrics) -> None:
        """Log test results."""
        logger.info(f"{test_name} test completed:")
        logger.info(f"  Total requests: {metrics.total_requests}")
        logger.info(f"  Throughput: {metrics.requests_per_second:.2f} RPS")
        logger.info(f"  Avg response: {metrics.avg_ms:.2f}ms")
        logger.info(f"  P99 response: {metrics.p99_ms:.2f}ms")
        logger.info(f"  Error rate: {metrics.error_rate_percent:.2f}%")

    # =========================================================================
    # Test 4.2.2: Login Performance
    # =========================================================================

    async def test_login_performance(
        self,
        concurrent_users: int = 100,
        duration_seconds: int = 60,
        ramp_up_seconds: int = 10,
    ) -> LoadTestMetrics:
        """Test login API performance with concurrent users."""
        metrics = LoadTestMetrics(
            name="login_performance",
            description=f"Login API with {concurrent_users} concurrent users for {duration_seconds}s",
        )

        logger.info("Starting login performance test")
        logger.info(f"  Concurrent users: {concurrent_users}, Duration: {duration_seconds}s")

        test_users = [
            {"username": f"testuser_{i}_{uuid4().hex[:6]}", "password": "TestPassword123!"}
            for i in range(concurrent_users)
        ]

        metrics.start_time = time.time()
        end_time = metrics.start_time + duration_seconds
        semaphore = asyncio.Semaphore(concurrent_users)
        request_count = 0

        while time.time() < end_time:
            elapsed = time.time() - metrics.start_time
            current_users = (
                max(1, int(concurrent_users * (elapsed / ramp_up_seconds)))
                if elapsed < ramp_up_seconds
                else concurrent_users
            )

            batch_size = min(current_users, 50)

            async def single_login(idx: int):
                async with semaphore:
                    creds = test_users[idx % len(test_users)]
                    await self._execute_request(
                        metrics,
                        demo_delay=0.08,
                        method="POST",
                        path="/api/v1/auth/login",
                        json_data=creds,
                        valid_statuses=(200, 401),
                    )

            tasks = [single_login(request_count + i) for i in range(batch_size)]
            request_count += batch_size
            await asyncio.gather(*tasks)
            await asyncio.sleep(0.05)

        metrics.end_time = time.time()
        self.results["login"] = metrics
        self._log_test_results("Login", metrics)
        return metrics

    # =========================================================================
    # Test 4.2.3: User List Performance
    # =========================================================================

    async def test_user_list_performance(
        self,
        page_size: int = 20,
        total_pages: int = 50,
        concurrent_requests: int = 10,
    ) -> LoadTestMetrics:
        """Test user list query performance with pagination."""
        metrics = LoadTestMetrics(
            name="user_list_performance",
            description=f"User list with pagination (page size {page_size}, {total_pages} pages)",
        )

        logger.info("Starting user list performance test")
        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        metrics.start_time = time.time()
        semaphore = asyncio.Semaphore(concurrent_requests)

        # Paginated queries (3 rounds)
        for round_num in range(3):

            async def page_query(page: int):
                async with semaphore:
                    await self._execute_request(
                        metrics,
                        demo_delay=0.04,
                        path="/api/v1/users",
                        params={"page": page, "size": page_size},
                    )

            await asyncio.gather(*[page_query(p) for p in range(1, total_pages + 1)])
            logger.info(f"  Round {round_num + 1}/3 completed")

        # Search filter queries
        for term in ["admin", "user", "test", "manager", "operator"]:
            await self._execute_request(
                metrics,
                demo_delay=0.06,
                path="/api/v1/users",
                params={"page": 1, "size": page_size, "search": term},
            )

        # Active filter queries
        for is_active in [True, False]:
            await self._execute_request(
                metrics,
                demo_delay=0.05,
                path="/api/v1/users",
                params={"page": 1, "size": page_size, "is_active": is_active},
            )

        metrics.end_time = time.time()
        self.results["user_list"] = metrics
        self._log_test_results("User list", metrics)
        return metrics

    # =========================================================================
    # Test 4.2.4: Role/Permission Performance
    # =========================================================================

    async def test_role_permission_performance(
        self,
        iterations: int = 200,
        concurrent_requests: int = 20,
    ) -> LoadTestMetrics:
        """Test role and permission loading performance."""
        metrics = LoadTestMetrics(
            name="role_permission_performance",
            description=f"Role/permission loading ({iterations} iterations)",
        )

        logger.info("Starting role/permission performance test")
        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        metrics.start_time = time.time()
        semaphore = asyncio.Semaphore(concurrent_requests)

        # Alternating roles and permissions queries
        async def query_endpoint(is_role: bool):
            async with semaphore:
                path = "/api/v1/roles" if is_role else "/api/v1/permissions"
                await self._execute_request(
                    metrics, demo_delay=0.02 if is_role else 0.015, path=path
                )

        await asyncio.gather(*[query_endpoint(i % 2 == 0) for i in range(iterations)])

        # Role detail queries
        for role_id in range(1, 6):
            await self._execute_request(
                metrics,
                demo_delay=0.025,
                path=f"/api/v1/roles/{role_id}",
                valid_statuses=(200, 401, 403, 404),
            )

        metrics.end_time = time.time()
        self.results["role_permission"] = metrics
        self._log_test_results("Role/permission", metrics)
        return metrics

    # =========================================================================
    # Test 4.2.5: Multi-tenant Performance
    # =========================================================================

    async def test_multi_tenant_performance(
        self,
        num_organizations: int = 5,
        queries_per_org: int = 50,
        concurrent_requests: int = 10,
    ) -> tuple[LoadTestMetrics, LoadTestMetrics, float]:
        """Test multi-tenant query performance with organization_id filter."""
        baseline_metrics = LoadTestMetrics(
            name="multi_tenant_baseline",
            description="Baseline queries without organization filter",
        )
        filtered_metrics = LoadTestMetrics(
            name="multi_tenant_filtered",
            description=f"Queries with organization_id filter ({num_organizations} orgs)",
        )

        logger.info("Starting multi-tenant performance test")
        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        semaphore = asyncio.Semaphore(concurrent_requests)
        total_queries = num_organizations * queries_per_org

        # Baseline queries
        logger.info("  Running baseline queries...")
        baseline_metrics.start_time = time.time()

        async def baseline_query():
            async with semaphore:
                await self._execute_request(
                    baseline_metrics,
                    demo_delay=0.04,
                    path="/api/v1/users",
                    params={"page": 1, "size": 20},
                )

        await asyncio.gather(*[baseline_query() for _ in range(total_queries)])
        baseline_metrics.end_time = time.time()

        # Filtered queries
        logger.info("  Running filtered queries...")
        filtered_metrics.start_time = time.time()

        async def filtered_query(org_id: int):
            async with semaphore:
                await self._execute_request(
                    filtered_metrics,
                    demo_delay=0.043,
                    path="/api/v1/users",
                    params={"page": 1, "size": 20, "organization_id": org_id},
                )

        tasks = [
            filtered_query(org_id)
            for org_id in range(1, num_organizations + 1)
            for _ in range(queries_per_org)
        ]
        await asyncio.gather(*tasks)
        filtered_metrics.end_time = time.time()

        # Calculate overhead
        overhead_percent = (
            ((filtered_metrics.avg_ms - baseline_metrics.avg_ms) / baseline_metrics.avg_ms) * 100
            if baseline_metrics.avg_ms > 0
            else 0.0
        )

        self.results["multi_tenant_baseline"] = baseline_metrics
        self.results["multi_tenant_filtered"] = filtered_metrics

        logger.info("Multi-tenant test completed:")
        logger.info(f"  Baseline avg: {baseline_metrics.avg_ms:.2f}ms")
        logger.info(f"  Filtered avg: {filtered_metrics.avg_ms:.2f}ms")
        logger.info(f"  Overhead: {overhead_percent:.2f}%")

        return baseline_metrics, filtered_metrics, overhead_percent

    # =========================================================================
    # Report Generation
    # =========================================================================

    def generate_report(self) -> dict[str, Any]:
        """Generate comprehensive performance report."""
        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "base_url": self.base_url,
                "demo_mode": self.demo_mode,
            },
            "sla_requirements": PERFORMANCE_SLA,
            "results": {},
            "sla_checks": {},
            "summary": {
                "total_tests": len(self.results),
                "passed": 0,
                "failed": 0,
                "checks_passed": 0,
                "checks_failed": 0,
            },
            "recommendations": [],
        }

        for name, metrics in self.results.items():
            report["results"][name] = metrics.to_dict()
            sla_key = (
                name.replace("_performance", "").replace("_baseline", "").replace("_filtered", "")
            )

            if sla_key in PERFORMANCE_SLA:
                checks = check_sla(metrics, sla_key)
                report["sla_checks"][name] = [asdict(c) for c in checks]
                for check in checks:
                    if check.passed:
                        report["summary"]["checks_passed"] += 1
                    else:
                        report["summary"]["checks_failed"] += 1

        # Multi-tenant overhead check
        if "multi_tenant_baseline" in self.results and "multi_tenant_filtered" in self.results:
            baseline_avg = self.results["multi_tenant_baseline"].avg_ms
            filtered_avg = self.results["multi_tenant_filtered"].avg_ms

            if baseline_avg > 0:
                overhead = ((filtered_avg - baseline_avg) / baseline_avg) * 100
                report["results"]["multi_tenant_overhead_percent"] = round(overhead, 2)

                sla_overhead = PERFORMANCE_SLA["multi_tenant"]["overhead_percent"]
                passed = overhead <= sla_overhead
                report["sla_checks"]["multi_tenant_overhead"] = {
                    "metric_name": "multi_tenant_overhead",
                    "sla_name": "Multi-tenant Overhead",
                    "expected": sla_overhead,
                    "actual": round(overhead, 2),
                    "passed": passed,
                    "message": f"{'PASS' if passed else 'FAIL'}: overhead {overhead:.2f}% {'<=' if passed else '>'} {sla_overhead}%",
                }
                report["summary"]["checks_passed" if passed else "checks_failed"] += 1

        if report["summary"]["checks_failed"] > 0:
            report["recommendations"] = [
                "Review and optimize slow queries using EXPLAIN ANALYZE",
                "Consider adding or optimizing database indexes",
                "Implement caching for frequently accessed data (roles, permissions)",
                "Review connection pool settings for concurrent requests",
            ]

        report["summary"]["passed"] = 1 if report["summary"]["checks_failed"] == 0 else 0
        report["summary"]["failed"] = 1 if report["summary"]["checks_failed"] > 0 else 0

        return report

    def print_report(self, report: dict[str, Any]) -> None:
        """Print report to console."""
        print("\n" + "=" * 80)
        print("LOAD TEST REPORT")
        print("=" * 80)
        print(f"Generated: {report['metadata']['generated_at']}")
        print(f"Target: {report['metadata']['base_url']}")
        print(f"Demo Mode: {report['metadata']['demo_mode']}\n")

        summary = report["summary"]
        print("SUMMARY")
        print("-" * 40)
        print(f"SLA Checks Passed: {summary['checks_passed']}")
        print(f"SLA Checks Failed: {summary['checks_failed']}")
        print(f"Overall Status: [{'PASS' if summary['checks_failed'] == 0 else 'FAIL'}]\n")

        print("TEST RESULTS")
        print("-" * 40)
        for name, result in report["results"].items():
            if isinstance(result, dict) and "response_times_ms" in result:
                print(f"\n{name}")
                print(f"  Total requests: {result['total_requests']}")
                print(f"  Successful: {result['successful_requests']}")
                print(f"  Error rate: {result['error_rate_percent']:.2f}%")
                print(f"  Throughput: {result['requests_per_second']:.2f} RPS")
                rt = result["response_times_ms"]
                print(
                    f"  Response times: Avg={rt['avg']:.2f}ms, P50={rt['p50']:.2f}ms, P95={rt['p95']:.2f}ms, P99={rt['p99']:.2f}ms"
                )
            elif name == "multi_tenant_overhead_percent":
                print(f"\nMulti-tenant overhead: {result:.2f}%")

        print("\nSLA CHECKS")
        print("-" * 40)
        for checks in report.get("sla_checks", {}).values():
            if isinstance(checks, list):
                for check in checks:
                    print(f"[{'PASS' if check['passed'] else 'FAIL'}] {check['message']}")
            elif isinstance(checks, dict):
                print(f"[{'PASS' if checks['passed'] else 'FAIL'}] {checks['message']}")

        if report.get("recommendations"):
            print("\nRECOMMENDATIONS")
            print("-" * 40)
            for rec in report["recommendations"]:
                print(f"  - {rec}")

        print("\n" + "=" * 80)


# =============================================================================
# Main Entry Point
# =============================================================================


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Load testing script for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument("--host", type=str, default="http://localhost:8001", help="Target host URL")
    parser.add_argument("--all", action="store_true", help="Run all load tests")
    parser.add_argument(
        "--test",
        type=str,
        choices=["login", "user_list", "role_permission", "multi_tenant"],
        help="Run specific test",
    )
    parser.add_argument("--users", type=int, default=100, help="Concurrent users for login test")
    parser.add_argument(
        "--duration", type=int, default=60, help="Duration of login test in seconds"
    )
    parser.add_argument("--demo", action="store_true", help="Run in demo mode (no server required)")
    parser.add_argument("--report", type=str, help="Output file for JSON report")
    parser.add_argument("--timeout", type=float, default=30.0, help="Request timeout in seconds")

    args = parser.parse_args()

    if not args.all and not args.test and not args.demo:
        parser.print_help()
        print("\nRun with --all, --test, or --demo to execute tests")
        return

    runner = LoadTestRunner(base_url=args.host, timeout=args.timeout, demo_mode=args.demo)

    try:
        if args.all or args.test == "login":
            logger.info("\n[1/4] Login Performance Test")
            await runner.test_login_performance(
                concurrent_users=args.users, duration_seconds=args.duration
            )

        if args.all or args.test == "user_list":
            logger.info("\n[2/4] User List Performance Test")
            await runner.test_user_list_performance()

        if args.all or args.test == "role_permission":
            logger.info("\n[3/4] Role/Permission Performance Test")
            await runner.test_role_permission_performance()

        if args.all or args.test == "multi_tenant":
            logger.info("\n[4/4] Multi-tenant Performance Test")
            await runner.test_multi_tenant_performance()

        report = runner.generate_report()
        runner.print_report(report)

        if args.report:
            with open(args.report, "w") as f:
                json.dump(report, f, indent=2)
            logger.info(f"\nReport saved to: {args.report}")

        sys.exit(1 if report["summary"]["checks_failed"] > 0 else 0)

    except KeyboardInterrupt:
        logger.info("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\nTest failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
