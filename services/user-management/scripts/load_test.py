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
    # Run all load tests (requires running service)
    python load_test.py --all --host http://localhost:8001

    # Run specific test
    python load_test.py --test login --users 100 --duration 60

    # Run in mock/demo mode (no server required)
    python load_test.py --demo

    # Generate report
    python load_test.py --all --report results.json

Dependencies:
    pip install httpx aiohttp asyncio-throttle
"""

import argparse
import asyncio
import json
import random
import statistics
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ============================================================================
# Performance Baselines (SLA)
# ============================================================================

PERFORMANCE_SLA = {
    "login": {
        "description": "Login API with 100 concurrent users",
        "avg_ms": 500,
        "p95_ms": 800,
        "p99_ms": 1000,
        "error_rate_percent": 1.0,
        "min_rps": 50,  # Minimum requests per second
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
        "avg_ms": 220,  # 10% over user_list baseline
        "p99_ms": 550,
    },
}


# ============================================================================
# Metrics Collection
# ============================================================================


@dataclass
class LoadTestMetrics:
    """Container for load test metrics."""

    name: str
    description: str = ""
    samples: List[float] = field(default_factory=list)
    errors: int = 0
    total_requests: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    status_codes: Dict[int, int] = field(default_factory=dict)
    error_messages: List[str] = field(default_factory=list)

    @property
    def successful_requests(self) -> int:
        return self.total_requests - self.errors

    @property
    def avg_ms(self) -> float:
        return statistics.mean(self.samples) * 1000 if self.samples else 0.0

    @property
    def min_ms(self) -> float:
        return min(self.samples) * 1000 if self.samples else 0.0

    @property
    def max_ms(self) -> float:
        return max(self.samples) * 1000 if self.samples else 0.0

    @property
    def median_ms(self) -> float:
        return statistics.median(self.samples) * 1000 if self.samples else 0.0

    @property
    def std_dev_ms(self) -> float:
        return statistics.stdev(self.samples) * 1000 if len(self.samples) > 1 else 0.0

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

    @property
    def error_rate_percent(self) -> float:
        return (self.errors / self.total_requests * 100) if self.total_requests > 0 else 0.0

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

    def _percentile(self, p: float) -> float:
        if not self.samples:
            return 0.0
        sorted_samples = sorted(self.samples)
        idx = int(len(sorted_samples) * p / 100)
        idx = min(idx, len(sorted_samples) - 1)
        return sorted_samples[idx] * 1000

    def add_sample(
        self, duration: float, status_code: int = 200, error: bool = False, error_msg: str = None
    ):
        """Add a sample measurement."""
        self.total_requests += 1
        self.status_codes[status_code] = self.status_codes.get(status_code, 0) + 1

        if error:
            self.errors += 1
            if error_msg and len(self.error_messages) < 10:
                self.error_messages.append(error_msg)
        else:
            self.samples.append(duration)

    def to_dict(self) -> Dict[str, Any]:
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


def check_sla(metrics: LoadTestMetrics, sla_key: str) -> List[SLACheckResult]:
    """Check metrics against SLA requirements."""
    results = []
    sla = PERFORMANCE_SLA.get(sla_key, {})

    if "avg_ms" in sla:
        passed = metrics.avg_ms <= sla["avg_ms"]
        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name="Average Response Time",
                expected=sla["avg_ms"],
                actual=round(metrics.avg_ms, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: avg {metrics.avg_ms:.2f}ms {'<=' if passed else '>'} {sla['avg_ms']}ms",
            )
        )

    if "p95_ms" in sla:
        passed = metrics.p95_ms <= sla["p95_ms"]
        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name="P95 Response Time",
                expected=sla["p95_ms"],
                actual=round(metrics.p95_ms, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: P95 {metrics.p95_ms:.2f}ms {'<=' if passed else '>'} {sla['p95_ms']}ms",
            )
        )

    if "p99_ms" in sla:
        passed = metrics.p99_ms <= sla["p99_ms"]
        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name="P99 Response Time",
                expected=sla["p99_ms"],
                actual=round(metrics.p99_ms, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: P99 {metrics.p99_ms:.2f}ms {'<=' if passed else '>'} {sla['p99_ms']}ms",
            )
        )

    if "error_rate_percent" in sla:
        passed = metrics.error_rate_percent <= sla["error_rate_percent"]
        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name="Error Rate",
                expected=sla["error_rate_percent"],
                actual=round(metrics.error_rate_percent, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: error rate {metrics.error_rate_percent:.2f}% {'<=' if passed else '>'} {sla['error_rate_percent']}%",
            )
        )

    if "min_rps" in sla:
        passed = metrics.throughput_successful_rps >= sla["min_rps"]
        results.append(
            SLACheckResult(
                metric_name=metrics.name,
                sla_name="Minimum Throughput",
                expected=sla["min_rps"],
                actual=round(metrics.throughput_successful_rps, 2),
                passed=passed,
                message=f"{'PASS' if passed else 'FAIL'}: throughput {metrics.throughput_successful_rps:.2f} RPS {'>=' if passed else '<'} {sla['min_rps']} RPS",
            )
        )

    return results


# ============================================================================
# Load Test Runner
# ============================================================================


class LoadTestRunner:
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
        self.auth_token: Optional[str] = None
        self.results: Dict[str, LoadTestMetrics] = {}

    async def _get_auth_token(self) -> Optional[str]:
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

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {"Content-Type": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def _demo_request(self, delay_base: float = 0.05) -> Tuple[float, int, bool, str]:
        """Simulate a request in demo mode."""
        # Simulate realistic response times with some variation
        delay = delay_base + random.gauss(0, delay_base * 0.3)
        delay = max(0.01, delay)  # Minimum 10ms

        # Simulate occasional slow requests (tail latency)
        if random.random() < 0.05:  # 5% slow requests
            delay *= 3

        await asyncio.sleep(delay)

        # Simulate occasional errors
        if random.random() < 0.005:  # 0.5% error rate
            return delay, 500, True, "Simulated server error"

        return delay, 200, False, None

    # ========================================================================
    # Test 4.2.2: Login Performance (100 concurrent users)
    # ========================================================================

    async def test_login_performance(
        self,
        concurrent_users: int = 100,
        duration_seconds: int = 60,
        ramp_up_seconds: int = 10,
    ) -> LoadTestMetrics:
        """
        Test login API performance with concurrent users.

        SLA Requirements:
        - Average response time < 500ms
        - P99 response time < 1000ms
        - Error rate < 1%
        - Minimum throughput: 50 RPS
        """
        metrics = LoadTestMetrics(
            name="login_performance",
            description=f"Login API with {concurrent_users} concurrent users for {duration_seconds}s",
        )

        logger.info("Starting login performance test")
        logger.info(f"  Concurrent users: {concurrent_users}")
        logger.info(f"  Duration: {duration_seconds}s")
        logger.info(f"  Ramp-up: {ramp_up_seconds}s")

        test_users = [
            {"username": f"testuser_{i}_{uuid4().hex[:6]}", "password": "TestPassword123!"}
            for i in range(concurrent_users)
        ]

        async def single_login(user_idx: int, semaphore: asyncio.Semaphore):
            """Execute single login request."""
            async with semaphore:
                creds = test_users[user_idx % len(test_users)]

                if self.demo_mode:
                    duration, status, error, msg = await self._demo_request(0.08)  # ~80ms base
                    metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.post("/api/v1/auth/login", json=creds)
                        duration = time.perf_counter() - start
                        # 401 is expected for non-existent test users
                        error = response.status_code not in (200, 401)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        # Run load test
        metrics.start_time = time.time()
        end_time = metrics.start_time + duration_seconds
        semaphore = asyncio.Semaphore(concurrent_users)

        request_count = 0
        while time.time() < end_time:
            # Ramp up logic
            elapsed = time.time() - metrics.start_time
            if elapsed < ramp_up_seconds:
                current_users = int(concurrent_users * (elapsed / ramp_up_seconds))
                current_users = max(1, current_users)
            else:
                current_users = concurrent_users

            # Create batch of requests
            batch_size = min(current_users, 50)
            tasks = [single_login(request_count + i, semaphore) for i in range(batch_size)]
            request_count += batch_size
            await asyncio.gather(*tasks)

            # Small delay to control request rate
            await asyncio.sleep(0.05)

        metrics.end_time = time.time()
        self.results["login"] = metrics

        logger.info("Login test completed:")
        logger.info(f"  Total requests: {metrics.total_requests}")
        logger.info(f"  Throughput: {metrics.requests_per_second:.2f} RPS")
        logger.info(f"  Avg response: {metrics.avg_ms:.2f}ms")
        logger.info(f"  P99 response: {metrics.p99_ms:.2f}ms")
        logger.info(f"  Error rate: {metrics.error_rate_percent:.2f}%")

        return metrics

    # ========================================================================
    # Test 4.2.3: User List Query Performance (1000 users)
    # ========================================================================

    async def test_user_list_performance(
        self,
        page_size: int = 20,
        total_pages: int = 50,
        concurrent_requests: int = 10,
    ) -> LoadTestMetrics:
        """
        Test user list query performance with pagination.

        SLA Requirements:
        - Average response time < 200ms
        - P99 response time < 500ms
        - Error rate < 0.5%
        """
        metrics = LoadTestMetrics(
            name="user_list_performance",
            description=f"User list with pagination (page size {page_size}, {total_pages} pages)",
        )

        logger.info("Starting user list performance test")
        logger.info(f"  Page size: {page_size}")
        logger.info(f"  Total pages: {total_pages}")
        logger.info(f"  Concurrent requests: {concurrent_requests}")

        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        async def single_query(page: int, semaphore: asyncio.Semaphore):
            """Execute single user list query."""
            async with semaphore:
                if self.demo_mode:
                    duration, status, error, msg = await self._demo_request(0.04)  # ~40ms base
                    metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": page, "size": page_size},
                            headers=self._get_headers(),
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        # Run test
        metrics.start_time = time.time()
        semaphore = asyncio.Semaphore(concurrent_requests)

        # Run multiple rounds
        rounds = 3
        for round_num in range(rounds):
            tasks = [single_query(page, semaphore) for page in range(1, total_pages + 1)]
            await asyncio.gather(*tasks)
            logger.info(f"  Round {round_num + 1}/{rounds} completed")

        # Test with search filter
        search_terms = ["admin", "user", "test", "manager", "operator"]
        for term in search_terms:
            if self.demo_mode:
                duration, status, error, msg = await self._demo_request(0.06)
                metrics.add_sample(duration, status, error, msg)
            else:
                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": 1, "size": page_size, "search": term},
                            headers=self._get_headers(),
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        # Test with is_active filter
        for is_active in [True, False]:
            if self.demo_mode:
                duration, status, error, msg = await self._demo_request(0.05)
                metrics.add_sample(duration, status, error, msg)
            else:
                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": 1, "size": page_size, "is_active": is_active},
                            headers=self._get_headers(),
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        metrics.end_time = time.time()
        self.results["user_list"] = metrics

        logger.info("User list test completed:")
        logger.info(f"  Total requests: {metrics.total_requests}")
        logger.info(f"  Avg response: {metrics.avg_ms:.2f}ms")
        logger.info(f"  P99 response: {metrics.p99_ms:.2f}ms")
        logger.info(f"  Error rate: {metrics.error_rate_percent:.2f}%")

        return metrics

    # ========================================================================
    # Test 4.2.4: Role/Permission Loading Performance
    # ========================================================================

    async def test_role_permission_performance(
        self,
        iterations: int = 200,
        concurrent_requests: int = 20,
    ) -> LoadTestMetrics:
        """
        Test role and permission loading performance.

        SLA Requirements:
        - Average response time < 100ms
        - P99 response time < 250ms
        - Error rate < 0.5%
        - Cache hit rate > 80% (if caching enabled)
        """
        metrics = LoadTestMetrics(
            name="role_permission_performance",
            description=f"Role/permission loading ({iterations} iterations)",
        )

        logger.info("Starting role/permission performance test")
        logger.info(f"  Iterations: {iterations}")
        logger.info(f"  Concurrent requests: {concurrent_requests}")

        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        async def query_roles(semaphore: asyncio.Semaphore):
            """Query roles endpoint."""
            async with semaphore:
                if self.demo_mode:
                    duration, status, error, msg = await self._demo_request(0.02)  # ~20ms base
                    metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get("/api/v1/roles", headers=self._get_headers())
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        async def query_permissions(semaphore: asyncio.Semaphore):
            """Query permissions endpoint."""
            async with semaphore:
                if self.demo_mode:
                    duration, status, error, msg = await self._demo_request(0.015)  # ~15ms base
                    metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            "/api/v1/permissions", headers=self._get_headers()
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        # Run test
        metrics.start_time = time.time()
        semaphore = asyncio.Semaphore(concurrent_requests)

        # Alternate between roles and permissions queries
        tasks = []
        for i in range(iterations):
            if i % 2 == 0:
                tasks.append(query_roles(semaphore))
            else:
                tasks.append(query_permissions(semaphore))

        await asyncio.gather(*tasks)

        # Test role detail queries
        for role_id in range(1, 6):
            if self.demo_mode:
                duration, status, error, msg = await self._demo_request(0.025)
                metrics.add_sample(duration, status, error, msg)
            else:
                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            f"/api/v1/roles/{role_id}", headers=self._get_headers()
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403, 404)
                        metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    metrics.add_sample(duration, 0, True, str(e))

        metrics.end_time = time.time()
        self.results["role_permission"] = metrics

        logger.info("Role/permission test completed:")
        logger.info(f"  Total requests: {metrics.total_requests}")
        logger.info(f"  Avg response: {metrics.avg_ms:.2f}ms")
        logger.info(f"  P99 response: {metrics.p99_ms:.2f}ms")
        logger.info(f"  Error rate: {metrics.error_rate_percent:.2f}%")

        return metrics

    # ========================================================================
    # Test 4.2.5: Multi-tenant Query Performance
    # ========================================================================

    async def test_multi_tenant_performance(
        self,
        num_organizations: int = 5,
        queries_per_org: int = 50,
        concurrent_requests: int = 10,
    ) -> Tuple[LoadTestMetrics, LoadTestMetrics, float]:
        """
        Test multi-tenant query performance with organization_id filter.

        SLA Requirements:
        - Query overhead < 10% compared to non-filtered queries
        - Average response time < 220ms (10% over baseline)
        - P99 response time < 550ms
        """
        baseline_metrics = LoadTestMetrics(
            name="multi_tenant_baseline", description="Baseline queries without organization filter"
        )
        filtered_metrics = LoadTestMetrics(
            name="multi_tenant_filtered",
            description=f"Queries with organization_id filter ({num_organizations} orgs)",
        )

        logger.info("Starting multi-tenant performance test")
        logger.info(f"  Organizations: {num_organizations}")
        logger.info(f"  Queries per org: {queries_per_org}")
        logger.info(f"  Concurrent requests: {concurrent_requests}")

        if not self.auth_token:
            self.auth_token = await self._get_auth_token()

        async def baseline_query(semaphore: asyncio.Semaphore):
            """Execute baseline query without org filter."""
            async with semaphore:
                if self.demo_mode:
                    duration, status, error, msg = await self._demo_request(0.04)
                    baseline_metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": 1, "size": 20},
                            headers=self._get_headers(),
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        baseline_metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    baseline_metrics.add_sample(duration, 0, True, str(e))

        async def filtered_query(org_id: int, semaphore: asyncio.Semaphore):
            """Execute query with organization filter."""
            async with semaphore:
                if self.demo_mode:
                    # Simulate slight overhead for filtered queries
                    duration, status, error, msg = await self._demo_request(0.043)
                    filtered_metrics.add_sample(duration, status, error, msg)
                    return

                import httpx

                start = time.perf_counter()
                try:
                    async with httpx.AsyncClient(
                        base_url=self.base_url, timeout=self.timeout
                    ) as client:
                        # Note: The API typically auto-filters by user's organization
                        # Here we simulate organization-scoped queries
                        response = await client.get(
                            "/api/v1/users",
                            params={"page": 1, "size": 20, "organization_id": org_id},
                            headers=self._get_headers(),
                        )
                        duration = time.perf_counter() - start
                        error = response.status_code not in (200, 401, 403)
                        filtered_metrics.add_sample(duration, response.status_code, error)
                except Exception as e:
                    duration = time.perf_counter() - start
                    filtered_metrics.add_sample(duration, 0, True, str(e))

        semaphore = asyncio.Semaphore(concurrent_requests)

        # Run baseline queries
        logger.info("  Running baseline queries...")
        baseline_metrics.start_time = time.time()
        baseline_tasks = [
            baseline_query(semaphore) for _ in range(num_organizations * queries_per_org)
        ]
        await asyncio.gather(*baseline_tasks)
        baseline_metrics.end_time = time.time()

        # Run filtered queries
        logger.info("  Running filtered queries...")
        filtered_metrics.start_time = time.time()
        filtered_tasks = []
        for org_id in range(1, num_organizations + 1):
            for _ in range(queries_per_org):
                filtered_tasks.append(filtered_query(org_id, semaphore))
        await asyncio.gather(*filtered_tasks)
        filtered_metrics.end_time = time.time()

        # Calculate overhead
        overhead_percent = 0.0
        if baseline_metrics.avg_ms > 0:
            overhead_percent = (
                (filtered_metrics.avg_ms - baseline_metrics.avg_ms) / baseline_metrics.avg_ms
            ) * 100

        self.results["multi_tenant_baseline"] = baseline_metrics
        self.results["multi_tenant_filtered"] = filtered_metrics

        logger.info("Multi-tenant test completed:")
        logger.info(f"  Baseline avg: {baseline_metrics.avg_ms:.2f}ms")
        logger.info(f"  Filtered avg: {filtered_metrics.avg_ms:.2f}ms")
        logger.info(f"  Overhead: {overhead_percent:.2f}%")

        return baseline_metrics, filtered_metrics, overhead_percent

    # ========================================================================
    # Report Generation
    # ========================================================================

    def generate_report(self) -> Dict[str, Any]:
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

        # Process results
        for name, metrics in self.results.items():
            report["results"][name] = metrics.to_dict()

            # Run SLA checks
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

        # Calculate multi-tenant overhead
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
                if passed:
                    report["summary"]["checks_passed"] += 1
                else:
                    report["summary"]["checks_failed"] += 1

        # Generate recommendations
        if report["summary"]["checks_failed"] > 0:
            report["recommendations"].append(
                "Review and optimize slow queries using EXPLAIN ANALYZE"
            )
            report["recommendations"].append("Consider adding or optimizing database indexes")
            report["recommendations"].append(
                "Implement caching for frequently accessed data (roles, permissions)"
            )
            report["recommendations"].append(
                "Review connection pool settings for concurrent requests"
            )

        # Update pass/fail summary
        report["summary"]["passed"] = 1 if report["summary"]["checks_failed"] == 0 else 0
        report["summary"]["failed"] = 1 if report["summary"]["checks_failed"] > 0 else 0

        return report

    def print_report(self, report: Dict[str, Any]):
        """Print report to console."""
        print("\n" + "=" * 80)
        print("LOAD TEST REPORT")
        print("=" * 80)
        print(f"Generated: {report['metadata']['generated_at']}")
        print(f"Target: {report['metadata']['base_url']}")
        print(f"Demo Mode: {report['metadata']['demo_mode']}")
        print()

        print("SUMMARY")
        print("-" * 40)
        summary = report["summary"]
        print(f"SLA Checks Passed: {summary['checks_passed']}")
        print(f"SLA Checks Failed: {summary['checks_failed']}")
        status = "PASS" if summary["checks_failed"] == 0 else "FAIL"
        print(f"Overall Status: [{status}]")
        print()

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
                print("  Response times:")
                print(f"    Avg: {rt['avg']:.2f}ms")
                print(f"    P50: {rt['p50']:.2f}ms")
                print(f"    P95: {rt['p95']:.2f}ms")
                print(f"    P99: {rt['p99']:.2f}ms")
                print(f"    Min: {rt['min']:.2f}ms")
                print(f"    Max: {rt['max']:.2f}ms")
            elif name == "multi_tenant_overhead_percent":
                print(f"\nMulti-tenant overhead: {result:.2f}%")

        print("\nSLA CHECKS")
        print("-" * 40)
        for test_name, checks in report.get("sla_checks", {}).items():
            if isinstance(checks, list):
                for check in checks:
                    status_icon = "[PASS]" if check["passed"] else "[FAIL]"
                    print(f"{status_icon} {check['message']}")
            elif isinstance(checks, dict):
                status_icon = "[PASS]" if checks["passed"] else "[FAIL]"
                print(f"{status_icon} {checks['message']}")

        if report.get("recommendations"):
            print("\nRECOMMENDATIONS")
            print("-" * 40)
            for rec in report["recommendations"]:
                print(f"  - {rec}")

        print("\n" + "=" * 80)


# ============================================================================
# Main Entry Point
# ============================================================================


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Load testing script for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        "--host",
        type=str,
        default="http://localhost:8001",
        help="Target host URL (default: http://localhost:8001)",
    )
    parser.add_argument("--all", action="store_true", help="Run all load tests")
    parser.add_argument(
        "--test",
        type=str,
        choices=["login", "user_list", "role_permission", "multi_tenant"],
        help="Run specific test",
    )
    parser.add_argument(
        "--users",
        type=int,
        default=100,
        help="Number of concurrent users for login test (default: 100)",
    )
    parser.add_argument(
        "--duration", type=int, default=60, help="Duration of login test in seconds (default: 60)"
    )
    parser.add_argument("--demo", action="store_true", help="Run in demo mode (no server required)")
    parser.add_argument("--report", type=str, help="Output file for JSON report")
    parser.add_argument(
        "--timeout", type=float, default=30.0, help="Request timeout in seconds (default: 30)"
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.all and not args.test and not args.demo:
        parser.print_help()
        print("\nRun with --all, --test, or --demo to execute tests")
        return

    # Initialize runner
    runner = LoadTestRunner(base_url=args.host, timeout=args.timeout, demo_mode=args.demo)

    try:
        # Run tests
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

        # Generate and print report
        report = runner.generate_report()
        runner.print_report(report)

        # Save report if requested
        if args.report:
            with open(args.report, "w") as f:
                json.dump(report, f, indent=2)
            logger.info(f"\nReport saved to: {args.report}")

        # Exit with appropriate code
        if report["summary"]["checks_failed"] > 0:
            logger.warning("\nSome SLA checks failed!")
            sys.exit(1)
        else:
            logger.info("\nAll SLA checks passed!")
            sys.exit(0)

    except KeyboardInterrupt:
        logger.info("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\nTest failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
