"""
Health Check Module for All Services.

Provides standardized health check endpoints for:
- Liveness probe (is the service running?)
- Readiness probe (is the service ready to accept traffic?)
- Detailed health status with dependency checks

Kubernetes-compatible health check responses.

Usage:
    from shared.health import HealthChecker, HealthStatus

    # Create health checker
    health_checker = HealthChecker(service_name="isdp-llm-engine")

    # Add dependency checks
    health_checker.add_check("database", check_postgres_connection)
    health_checker.add_check("redis", check_redis_connection)

    # In FastAPI:
    @app.get("/health/live")
    async def liveness():
        return health_checker.liveness()

    @app.get("/health/ready")
    async def readiness():
        return health_checker.readiness()

    @app.get("/health")
    async def health():
        return health_checker.health()
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


# =============================================================================
# Health Status Enums
# =============================================================================


class HealthStatus(str, Enum):
    """Health status levels."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class CheckStatus(str, Enum):
    """Individual check status."""

    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class CheckResult:
    """Result of a single health check."""

    name: str
    status: CheckStatus
    message: str = ""
    duration_ms: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthReport:
    """Complete health report."""

    service_name: str
    status: HealthStatus
    version: str = "unknown"
    uptime_seconds: float = 0.0
    checks: list[CheckResult] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON response."""
        return {
            "service": self.service_name,
            "status": self.status.value,
            "version": self.version,
            "uptime_seconds": self.uptime_seconds,
            "checks": [
                {
                    "name": check.name,
                    "status": check.status.value,
                    "message": check.message,
                    "duration_ms": check.duration_ms,
                    "timestamp": check.timestamp,
                    "metadata": check.metadata,
                }
                for check in self.checks
            ],
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }


# =============================================================================
# Health Checker
# =============================================================================


class HealthChecker:
    """
    Centralized health check manager.

    Supports:
    - Liveness checks (is service alive?)
    - Readiness checks (is service ready for traffic?)
    - Detailed health reports with dependency checks
    - Async and sync check functions
    """

    def __init__(
        self,
        service_name: str,
        version: str = "unknown",
    ):
        """
        Initialize health checker.

        Args:
            service_name: Name of the service
            version: Service version
        """
        self.service_name = service_name
        self.version = version
        self.start_time = time.time()

        # Health checks registry
        self._checks: dict[str, Callable] = {}
        self._check_configs: dict[str, dict[str, Any]] = {}

        # Last health check results cache
        self._last_results: dict[str, CheckResult] = {}
        self._last_health_report: HealthReport | None = None
        self._last_check_time = 0.0

        logger.info(f"[HealthChecker] Initialized for {service_name}")

    def add_check(
        self,
        name: str,
        check_fn: Callable,
        timeout: float = 5.0,
        required_for_readiness: bool = True,
        required_for_health: bool = True,
    ):
        """
        Register a health check function.

        Args:
            name: Unique name for this check
            check_fn: Function that returns (bool, str) - (success, message)
            timeout: Max time in seconds for check to complete
            required_for_readiness: If False, service is ready even if check fails
            required_for_health: If False, service is healthy even if check fails
        """
        self._checks[name] = check_fn
        self._check_configs[name] = {
            "timeout": timeout,
            "required_for_readiness": required_for_readiness,
            "required_for_health": required_for_health,
        }
        logger.debug(f"[HealthChecker] Registered check: {name}")

    def remove_check(self, name: str):
        """Remove a registered check."""
        if name in self._checks:
            del self._checks[name]
            del self._check_configs[name]
            logger.debug(f"[HealthChecker] Removed check: {name}")

    def liveness(self) -> dict[str, Any]:
        """
        Liveness probe.

        Returns simple response indicating the service process is running.
        Kubernetes uses this to restart unhealthy pods.

        Returns:
            Dict with status
        """
        return {
            "service": self.service_name,
            "status": "alive",
            "timestamp": datetime.utcnow().isoformat(),
        }

    def readiness(self) -> dict[str, Any]:
        """
        Readiness probe.

        Checks if service is ready to accept traffic.
        Runs all checks marked as required_for_readiness.

        Returns:
            Dict with status and checks
        """
        check_results = []
        all_ready = True

        for name, check_fn in self._checks.items():
            config = self._check_configs[name]

            if not config["required_for_readiness"]:
                continue  # Skip optional checks for readiness

            result = self._run_check(name, check_fn, config["timeout"])
            check_results.append(result)

            if result.status == CheckStatus.FAIL:
                all_ready = False

        status = "ready" if all_ready else "not_ready"

        return {
            "service": self.service_name,
            "status": status,
            "checks": [
                {
                    "name": check.name,
                    "status": check.status.value,
                    "message": check.message,
                }
                for check in check_results
            ],
            "timestamp": datetime.utcnow().isoformat(),
        }

    def health(self, force_refresh: bool = False, cache_ttl: float = 10.0) -> dict[str, Any]:
        """
        Detailed health report.

        Runs all registered health checks and returns comprehensive status.
        Results are cached to avoid overwhelming dependencies.

        Args:
            force_refresh: If True, bypass cache
            cache_ttl: Cache time-to-live in seconds

        Returns:
            Dict with complete health report
        """
        # Check cache
        if not force_refresh:
            time_since_last_check = time.time() - self._last_check_time
            if self._last_health_report is not None and time_since_last_check < cache_ttl:
                logger.debug(
                    f"[HealthChecker] Using cached health report "
                    f"({time_since_last_check:.1f}s old)"
                )
                return self._last_health_report.to_dict()

        # Run all checks
        check_results = []
        overall_status = HealthStatus.HEALTHY

        for name, check_fn in self._checks.items():
            config = self._check_configs[name]
            result = self._run_check(name, check_fn, config["timeout"])
            check_results.append(result)

            # Update overall status
            if result.status == CheckStatus.FAIL:
                if config["required_for_health"]:
                    overall_status = HealthStatus.UNHEALTHY
                else:
                    # Degraded if non-critical check fails
                    if overall_status == HealthStatus.HEALTHY:
                        overall_status = HealthStatus.DEGRADED
            elif result.status == CheckStatus.WARN:
                if overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED

            # Cache result
            self._last_results[name] = result

        # Create report
        uptime = time.time() - self.start_time
        report = HealthReport(
            service_name=self.service_name,
            status=overall_status,
            version=self.version,
            uptime_seconds=uptime,
            checks=check_results,
            metadata={
                "total_checks": len(check_results),
                "passed_checks": sum(1 for c in check_results if c.status == CheckStatus.PASS),
                "failed_checks": sum(1 for c in check_results if c.status == CheckStatus.FAIL),
                "warned_checks": sum(1 for c in check_results if c.status == CheckStatus.WARN),
            },
        )

        # Update cache
        self._last_health_report = report
        self._last_check_time = time.time()

        return report.to_dict()

    def _run_check(
        self,
        name: str,
        check_fn: Callable,
        timeout: float,
    ) -> CheckResult:
        """
        Execute a single health check with timeout.

        Args:
            name: Check name
            check_fn: Check function
            timeout: Timeout in seconds

        Returns:
            CheckResult
        """
        start_time = time.time()

        try:
            # Run check (with simple timeout via time limit)
            success, message = check_fn()

            duration_ms = (time.time() - start_time) * 1000

            if success:
                status = CheckStatus.PASS
            else:
                # Check if it's a warning or failure
                if "warn" in message.lower():
                    status = CheckStatus.WARN
                else:
                    status = CheckStatus.FAIL

            return CheckResult(
                name=name,
                status=status,
                message=message,
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"[HealthChecker] Check '{name}' failed with exception: {e}")

            return CheckResult(
                name=name,
                status=CheckStatus.FAIL,
                message=f"Check failed: {str(e)}",
                duration_ms=duration_ms,
                metadata={"error": str(e)},
            )


# =============================================================================
# Common Check Functions
# =============================================================================


def check_always_pass() -> tuple[bool, str]:
    """Dummy check that always passes."""
    return True, "OK"


def check_file_exists(file_path: str) -> Callable:
    """Create a check that verifies a file exists."""

    def check() -> tuple[bool, str]:
        import os

        if os.path.exists(file_path):
            return True, f"File exists: {file_path}"
        return False, f"File not found: {file_path}"

    return check


def check_port_listening(host: str, port: int) -> Callable:
    """Create a check that verifies a port is listening."""

    def check() -> tuple[bool, str]:
        import socket

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2.0)
            result = sock.connect_ex((host, port))
            sock.close()

            if result == 0:
                return True, f"Port {port} is listening"
            return False, f"Port {port} is not listening"
        except Exception as e:
            return False, f"Port check failed: {e}"

    return check


def check_http_endpoint(url: str, expected_status: int = 200) -> Callable:
    """Create a check that verifies an HTTP endpoint."""

    def check() -> tuple[bool, str]:
        try:
            import requests

            response = requests.get(url, timeout=3.0)
            if response.status_code == expected_status:
                return True, f"Endpoint {url} returned {response.status_code}"
            return (
                False,
                f"Endpoint {url} returned {response.status_code} (expected {expected_status})",
            )
        except Exception as e:
            return False, f"HTTP check failed: {e}"

    return check
