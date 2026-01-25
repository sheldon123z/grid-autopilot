#!/usr/bin/env python3
"""
Performance Validation Script for User Management Service.

This script validates that performance metrics meet the defined SLA targets:
- Login API: < 500ms
- User List API: < 200ms
- Role/Permission API: < 100ms

Usage:
    # Run validation against a running service
    python scripts/performance_validation.py --url http://localhost:8001

    # Run with custom thresholds
    python scripts/performance_validation.py --login-threshold 400 --list-threshold 150

    # Generate JSON report
    python scripts/performance_validation.py --output report.json

    # Dry run (show what would be tested)
    python scripts/performance_validation.py --dry-run

Tasks Covered:
    - 2.8.2.5 Test index performance improvement
    - 2.8.7.6 Validate metrics meet targets (login<500ms, user list<200ms, role/permission<100ms)
"""

import argparse
import asyncio
import json
import logging
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class PerformanceTarget:
    """Performance target configuration."""

    name: str
    endpoint: str
    method: str
    threshold_ms: float
    description: str
    payload: Optional[Dict] = None
    headers: Optional[Dict] = None
    requires_auth: bool = False


@dataclass
class ValidationResult:
    """Single validation test result."""

    target: PerformanceTarget
    response_times_ms: List[float] = field(default_factory=list)
    success_count: int = 0
    failure_count: int = 0
    errors: List[str] = field(default_factory=list)

    @property
    def avg_response_time(self) -> float:
        """Calculate average response time."""
        if not self.response_times_ms:
            return 0.0
        return statistics.mean(self.response_times_ms)

    @property
    def p50_response_time(self) -> float:
        """Calculate 50th percentile response time."""
        if not self.response_times_ms:
            return 0.0
        return statistics.median(self.response_times_ms)

    @property
    def p95_response_time(self) -> float:
        """Calculate 95th percentile response time."""
        if len(self.response_times_ms) < 2:
            return self.avg_response_time
        sorted_times = sorted(self.response_times_ms)
        idx = int(len(sorted_times) * 0.95)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def p99_response_time(self) -> float:
        """Calculate 99th percentile response time."""
        if len(self.response_times_ms) < 2:
            return self.avg_response_time
        sorted_times = sorted(self.response_times_ms)
        idx = int(len(sorted_times) * 0.99)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def min_response_time(self) -> float:
        """Calculate minimum response time."""
        return min(self.response_times_ms) if self.response_times_ms else 0.0

    @property
    def max_response_time(self) -> float:
        """Calculate maximum response time."""
        return max(self.response_times_ms) if self.response_times_ms else 0.0

    @property
    def std_dev(self) -> float:
        """Calculate standard deviation."""
        if len(self.response_times_ms) < 2:
            return 0.0
        return statistics.stdev(self.response_times_ms)

    @property
    def passed(self) -> bool:
        """Check if the test passed based on p95."""
        return self.p95_response_time <= self.target.threshold_ms

    @property
    def total_requests(self) -> int:
        """Total number of requests made."""
        return self.success_count + self.failure_count


@dataclass
class ValidationReport:
    """Complete validation report."""

    timestamp: datetime
    base_url: str
    results: List[ValidationResult]
    total_duration_seconds: float

    @property
    def overall_passed(self) -> bool:
        """Check if all tests passed."""
        return all(r.passed for r in self.results)

    @property
    def passed_count(self) -> int:
        """Count of passed tests."""
        return sum(1 for r in self.results if r.passed)

    @property
    def failed_count(self) -> int:
        """Count of failed tests."""
        return sum(1 for r in self.results if not r.passed)

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "base_url": self.base_url,
            "total_duration_seconds": round(self.total_duration_seconds, 2),
            "overall_passed": self.overall_passed,
            "summary": {
                "total_tests": len(self.results),
                "passed": self.passed_count,
                "failed": self.failed_count,
            },
            "results": [
                {
                    "name": r.target.name,
                    "endpoint": r.target.endpoint,
                    "method": r.target.method,
                    "threshold_ms": r.target.threshold_ms,
                    "passed": r.passed,
                    "metrics": {
                        "total_requests": r.total_requests,
                        "success_count": r.success_count,
                        "failure_count": r.failure_count,
                        "avg_ms": round(r.avg_response_time, 2),
                        "p50_ms": round(r.p50_response_time, 2),
                        "p95_ms": round(r.p95_response_time, 2),
                        "p99_ms": round(r.p99_response_time, 2),
                        "min_ms": round(r.min_response_time, 2),
                        "max_ms": round(r.max_response_time, 2),
                        "std_dev_ms": round(r.std_dev, 2),
                    },
                    "errors": r.errors[:5] if r.errors else [],
                }
                for r in self.results
            ],
        }


class PerformanceValidator:
    """Validates performance targets for user management service."""

    DEFAULT_TARGETS = [
        PerformanceTarget(
            name="Login API",
            endpoint="/api/v1/auth/login",
            method="POST",
            threshold_ms=500.0,
            description="User authentication (target: <500ms)",
            payload={"username": "admin", "password": "AdminPassword123!"},
        ),
        PerformanceTarget(
            name="User List API",
            endpoint="/api/v1/users",
            method="GET",
            threshold_ms=200.0,
            description="List users with pagination (target: <200ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="User List with Filters",
            endpoint="/api/v1/users?is_active=true&limit=20",
            method="GET",
            threshold_ms=200.0,
            description="List users with active filter (target: <200ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="Role List API",
            endpoint="/api/v1/roles",
            method="GET",
            threshold_ms=100.0,
            description="List all roles (target: <100ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="Permission List API",
            endpoint="/api/v1/roles/permissions",
            method="GET",
            threshold_ms=100.0,
            description="List all permissions (target: <100ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="User Detail API",
            endpoint="/api/v1/users/me",
            method="GET",
            threshold_ms=100.0,
            description="Get current user details (target: <100ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="Organization List API",
            endpoint="/api/v1/organizations",
            method="GET",
            threshold_ms=150.0,
            description="List organizations (target: <150ms)",
            requires_auth=True,
        ),
        PerformanceTarget(
            name="Audit Log List API",
            endpoint="/api/v1/audit?limit=50",
            method="GET",
            threshold_ms=200.0,
            description="List audit logs (target: <200ms)",
            requires_auth=True,
        ),
    ]

    def __init__(
        self,
        base_url: str = "http://localhost:8001",
        iterations: int = 50,
        warmup_iterations: int = 5,
        concurrency: int = 1,
    ):
        self.base_url = base_url.rstrip("/")
        self.iterations = iterations
        self.warmup_iterations = warmup_iterations
        self.concurrency = concurrency
        self.auth_token: Optional[str] = None
        self.targets = self.DEFAULT_TARGETS.copy()

    def set_thresholds(
        self,
        login_threshold: Optional[float] = None,
        list_threshold: Optional[float] = None,
        role_threshold: Optional[float] = None,
    ):
        """Override default thresholds."""
        for target in self.targets:
            if login_threshold and "login" in target.endpoint.lower():
                target.threshold_ms = login_threshold
            elif list_threshold and "users" in target.endpoint.lower():
                target.threshold_ms = list_threshold
            elif role_threshold and (
                "role" in target.endpoint.lower() or "permission" in target.endpoint.lower()
            ):
                target.threshold_ms = role_threshold

    async def _get_auth_token(self) -> Optional[str]:
        """Obtain authentication token for protected endpoints."""
        try:
            import httpx

            async with httpx.AsyncClient(base_url=self.base_url, timeout=30.0) as client:
                response = await client.post(
                    "/api/v1/auth/login",
                    json={"username": "admin", "password": "AdminPassword123!"},
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("access_token")
                else:
                    logger.warning(f"Failed to get auth token: {response.status_code}")
                    return None
        except Exception as e:
            logger.error(f"Auth token error: {e}")
            return None

    async def _make_request(
        self,
        client: Any,
        target: PerformanceTarget,
    ) -> Tuple[float, bool, Optional[str]]:
        """Make a single request and measure response time."""
        headers = target.headers or {}
        if target.requires_auth and self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        start_time = time.perf_counter()
        try:
            if target.method == "GET":
                response = await client.get(target.endpoint, headers=headers)
            elif target.method == "POST":
                response = await client.post(
                    target.endpoint,
                    json=target.payload,
                    headers=headers,
                )
            else:
                return 0.0, False, f"Unsupported method: {target.method}"

            duration_ms = (time.perf_counter() - start_time) * 1000

            if response.status_code < 400:
                return duration_ms, True, None
            else:
                return duration_ms, False, f"HTTP {response.status_code}"

        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return duration_ms, False, str(e)

    async def _validate_target(
        self,
        target: PerformanceTarget,
    ) -> ValidationResult:
        """Validate a single performance target."""
        import httpx

        result = ValidationResult(target=target)

        logger.info(f"Testing: {target.name} ({target.endpoint})")
        logger.info(f"  Threshold: {target.threshold_ms}ms, Iterations: {self.iterations}")

        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
        ) as client:
            # Warmup phase
            logger.info(f"  Warmup: {self.warmup_iterations} requests...")
            for _ in range(self.warmup_iterations):
                await self._make_request(client, target)

            # Test phase
            logger.info(f"  Testing: {self.iterations} requests...")
            for i in range(self.iterations):
                duration_ms, success, error = await self._make_request(client, target)

                if success:
                    result.response_times_ms.append(duration_ms)
                    result.success_count += 1
                else:
                    result.failure_count += 1
                    if error:
                        result.errors.append(error)

                # Progress indicator
                if (i + 1) % 10 == 0:
                    logger.info(f"  Progress: {i + 1}/{self.iterations}")

        # Log results
        status = "PASSED" if result.passed else "FAILED"
        logger.info(
            f"  Result: {status} - "
            f"Avg: {result.avg_response_time:.2f}ms, "
            f"P95: {result.p95_response_time:.2f}ms, "
            f"Threshold: {target.threshold_ms}ms"
        )

        return result

    async def validate_all(self) -> ValidationReport:
        """Validate all performance targets."""
        start_time = time.perf_counter()
        results: List[ValidationResult] = []

        # Get auth token for protected endpoints
        logger.info("Obtaining authentication token...")
        self.auth_token = await self._get_auth_token()
        if not self.auth_token:
            logger.warning("Could not obtain auth token. Protected endpoints will fail.")

        # Run validation for each target
        for target in self.targets:
            result = await self._validate_target(target)
            results.append(result)
            await asyncio.sleep(0.5)  # Brief pause between tests

        total_duration = time.perf_counter() - start_time

        report = ValidationReport(
            timestamp=datetime.now(),
            base_url=self.base_url,
            results=results,
            total_duration_seconds=total_duration,
        )

        return report

    def print_report(self, report: ValidationReport):
        """Print formatted validation report."""
        print("\n" + "=" * 80)
        print("PERFORMANCE VALIDATION REPORT")
        print("=" * 80)
        print(f"Timestamp: {report.timestamp.isoformat()}")
        print(f"Base URL: {report.base_url}")
        print(f"Duration: {report.total_duration_seconds:.2f} seconds")
        print()

        # Summary
        overall = "PASSED" if report.overall_passed else "FAILED"
        print(f"OVERALL: {overall}")
        print(
            f"Tests: {len(report.results)} total, {report.passed_count} passed, {report.failed_count} failed"
        )
        print()

        # Results table
        print("-" * 80)
        print(f"{'Test Name':<30} {'Threshold':<12} {'P95':<12} {'Avg':<12} {'Status':<10}")
        print("-" * 80)

        for result in report.results:
            status = "PASS" if result.passed else "FAIL"
            status_indicator = "[OK]" if result.passed else "[!!]"
            print(
                f"{result.target.name:<30} "
                f"{result.target.threshold_ms:>8.0f}ms   "
                f"{result.p95_response_time:>8.2f}ms   "
                f"{result.avg_response_time:>8.2f}ms   "
                f"{status_indicator} {status}"
            )

        print("-" * 80)
        print()

        # Detailed results for failed tests
        failed_results = [r for r in report.results if not r.passed]
        if failed_results:
            print("FAILED TESTS DETAILS:")
            print("-" * 40)
            for result in failed_results:
                print(f"\n{result.target.name}:")
                print(f"  Endpoint: {result.target.endpoint}")
                print(f"  Threshold: {result.target.threshold_ms}ms")
                print(
                    f"  P95: {result.p95_response_time:.2f}ms (exceeded by {result.p95_response_time - result.target.threshold_ms:.2f}ms)"
                )
                print(f"  P99: {result.p99_response_time:.2f}ms")
                print(f"  Max: {result.max_response_time:.2f}ms")
                if result.errors:
                    print(f"  Errors: {result.errors[:3]}")

        # Performance recommendations
        print("\nPERFORMANCE RECOMMENDATIONS:")
        print("-" * 40)

        slow_tests = [
            r for r in report.results if r.p95_response_time > r.target.threshold_ms * 0.8
        ]
        if slow_tests:
            print("  - Tests approaching threshold (>80%):")
            for r in slow_tests:
                pct = (r.p95_response_time / r.target.threshold_ms) * 100
                print(f"    * {r.target.name}: {pct:.1f}% of threshold")

        high_variance = [r for r in report.results if r.std_dev > r.avg_response_time * 0.5]
        if high_variance:
            print("  - Tests with high variance (std_dev > 50% of avg):")
            for r in high_variance:
                print(
                    f"    * {r.target.name}: std_dev={r.std_dev:.2f}ms, avg={r.avg_response_time:.2f}ms"
                )

        if not slow_tests and not high_variance:
            print("  - All tests are well within thresholds with stable performance.")

        print("\n" + "=" * 80)


async def run_dry_run():
    """Show what would be tested without actually running."""
    print("\n" + "=" * 80)
    print("PERFORMANCE VALIDATION - DRY RUN")
    print("=" * 80)
    print("\nTargets to be validated:")
    print("-" * 60)
    print(f"{'Name':<30} {'Endpoint':<35} {'Threshold':<10}")
    print("-" * 60)

    for target in PerformanceValidator.DEFAULT_TARGETS:
        print(f"{target.name:<30} {target.endpoint:<35} {target.threshold_ms:>6.0f}ms")

    print("-" * 60)
    print("\nPerformance SLA Targets:")
    print("  - Login API: < 500ms (P95)")
    print("  - User List API: < 200ms (P95)")
    print("  - Role/Permission API: < 100ms (P95)")
    print()
    print("Run without --dry-run to execute validation.")
    print("=" * 80)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate performance metrics for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Performance SLA Targets:
  - Login API: < 500ms (P95)
  - User List API: < 200ms (P95)
  - Role/Permission API: < 100ms (P95)

Examples:
  %(prog)s --url http://localhost:8001
  %(prog)s --iterations 100 --output report.json
  %(prog)s --login-threshold 400 --list-threshold 150
        """,
    )
    parser.add_argument(
        "--url",
        type=str,
        default="http://localhost:8001",
        help="Base URL of the user management service (default: http://localhost:8001)",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=50,
        help="Number of test iterations per endpoint (default: 50)",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=5,
        help="Number of warmup iterations (default: 5)",
    )
    parser.add_argument(
        "--login-threshold",
        type=float,
        help="Override login API threshold in ms (default: 500)",
    )
    parser.add_argument(
        "--list-threshold",
        type=float,
        help="Override user list API threshold in ms (default: 200)",
    )
    parser.add_argument(
        "--role-threshold",
        type=float,
        help="Override role/permission API threshold in ms (default: 100)",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file path for JSON report",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be tested without running",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Exit immediately on first failed test",
    )

    args = parser.parse_args()

    if args.dry_run:
        await run_dry_run()
        return 0

    # Check for httpx
    try:
        import httpx  # noqa: F401
    except ImportError:
        logger.error("httpx is required. Install with: pip install httpx")
        return 1

    # Create validator
    validator = PerformanceValidator(
        base_url=args.url,
        iterations=args.iterations,
        warmup_iterations=args.warmup,
    )

    # Apply custom thresholds
    if args.login_threshold or args.list_threshold or args.role_threshold:
        validator.set_thresholds(
            login_threshold=args.login_threshold,
            list_threshold=args.list_threshold,
            role_threshold=args.role_threshold,
        )

    # Run validation
    logger.info(f"Starting performance validation against {args.url}")
    report = await validator.validate_all()

    # Print report
    validator.print_report(report)

    # Save JSON report if requested
    if args.output:
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump(report.to_dict(), f, indent=2)
        logger.info(f"Report saved to: {output_path}")

    # Return exit code based on results
    return 0 if report.overall_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
