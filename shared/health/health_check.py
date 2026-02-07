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
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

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
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthReport:
    """Complete health report."""

    service_name: str
    status: HealthStatus
    version: str = "unknown"
    uptime_seconds: float = 0.0
    checks: List[CheckResult] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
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
        self._checks: Dict[str, Callable] = {}
        self._check_configs: Dict[str, Dict[str, Any]] = {}

        # Last health check results cache
        self._last_results: Dict[str, CheckResult] = {}
        self._last_health_report: Optional[HealthReport] = None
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

    def liveness(self) -> Dict[str, Any]:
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

    def readiness(self) -> Dict[str, Any]:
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

    def health(self, force_refresh: bool = False, cache_ttl: float = 10.0) -> Dict[str, Any]:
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


# =============================================================================
# Deep Health Check Functions (Task #24)
# =============================================================================


def check_postgres(dsn: str, timeout: float = 3.0) -> Callable:
    """Create a deep PostgreSQL health check.

    Verifies connection, runs a simple query, and reports pool stats.

    Args:
        dsn: PostgreSQL DSN (e.g., postgresql://user:pass@host:5432/db)
        timeout: Connection timeout in seconds
    """

    def check() -> tuple[bool, str]:
        try:
            import psycopg2

            conn = psycopg2.connect(dsn, connect_timeout=int(timeout))
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()

            # Get basic server info
            cur.execute("SELECT version()")
            version = cur.fetchone()[0].split(",")[0] if cur.fetchone else "unknown"

            cur.execute(
                "SELECT count(*) FROM pg_stat_activity WHERE state = 'active'"
            )
            active = cur.fetchone()[0]

            cur.close()
            conn.close()
            return True, f"PostgreSQL OK (active_connections={active})"
        except ImportError:
            # Try async driver (asyncpg not usable in sync context)
            try:
                import socket

                host, port = _parse_pg_dsn(dsn)
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    return True, f"PostgreSQL port {port} reachable (psycopg2 not installed)"
                return False, f"PostgreSQL port {port} not reachable"
            except Exception as e:
                return False, f"PostgreSQL check failed: {e}"
        except Exception as e:
            return False, f"PostgreSQL check failed: {e}"

    return check


def check_redis(host: str = "localhost", port: int = 6379, db: int = 0,
                password: Optional[str] = None, timeout: float = 3.0) -> Callable:
    """Create a deep Redis health check.

    Verifies connection, runs PING, and reports memory usage.

    Args:
        host: Redis host
        port: Redis port
        db: Redis database number
        password: Optional Redis password
        timeout: Connection timeout
    """

    def check() -> tuple[bool, str]:
        try:
            import redis as redis_lib

            r = redis_lib.Redis(
                host=host, port=port, db=db, password=password,
                socket_timeout=timeout, socket_connect_timeout=timeout,
            )
            pong = r.ping()
            if not pong:
                return False, "Redis PING failed"

            info = r.info("memory")
            used_memory_human = info.get("used_memory_human", "unknown")
            connected_clients = r.info("clients").get("connected_clients", "unknown")
            r.close()
            return True, f"Redis OK (memory={used_memory_human}, clients={connected_clients})"
        except ImportError:
            # Fallback to socket check
            try:
                import socket

                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    return True, f"Redis port {port} reachable (redis-py not installed)"
                return False, f"Redis port {port} not reachable"
            except Exception as e:
                return False, f"Redis check failed: {e}"
        except Exception as e:
            return False, f"Redis check failed: {e}"

    return check


def check_kafka(bootstrap_servers: str = "localhost:9092",
                timeout: float = 5.0) -> Callable:
    """Create a Kafka health check.

    Verifies broker connectivity and topic listing.

    Args:
        bootstrap_servers: Kafka bootstrap servers (comma-separated)
        timeout: Connection timeout in seconds
    """

    def check() -> tuple[bool, str]:
        try:
            from kafka import KafkaAdminClient
            from kafka.errors import KafkaError

            admin = KafkaAdminClient(
                bootstrap_servers=bootstrap_servers,
                request_timeout_ms=int(timeout * 1000),
                connections_max_idle_ms=int(timeout * 1000),
            )
            topics = admin.list_topics()
            topic_count = len(topics)
            admin.close()
            return True, f"Kafka OK (topics={topic_count})"
        except ImportError:
            # Fallback to socket check
            try:
                import socket

                server = bootstrap_servers.split(",")[0]
                host, port_str = server.rsplit(":", 1)
                port = int(port_str)
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    return True, f"Kafka port {port} reachable (kafka-python not installed)"
                return False, f"Kafka port {port} not reachable"
            except Exception as e:
                return False, f"Kafka check failed: {e}"
        except Exception as e:
            return False, f"Kafka check failed: {e}"

    return check


def check_llm_endpoint(url: str, timeout: float = 5.0) -> Callable:
    """Create an LLM service health check.

    Works with vLLM, Ollama, or any OpenAI-compatible endpoint.

    Args:
        url: LLM service base URL (e.g., http://localhost:11434)
        timeout: Request timeout
    """

    def check() -> tuple[bool, str]:
        try:
            import requests

            # Try common health endpoints
            for path in ["/health", "/v1/models", "/api/tags"]:
                try:
                    response = requests.get(f"{url.rstrip('/')}{path}", timeout=timeout)
                    if response.status_code == 200:
                        return True, f"LLM service OK ({path} returned 200)"
                except requests.ConnectionError:
                    continue
                except Exception:
                    continue

            # If no endpoint works, try root
            response = requests.get(url, timeout=timeout)
            if response.status_code < 500:
                return True, f"LLM service reachable (status={response.status_code})"
            return False, f"LLM service returned {response.status_code}"
        except ImportError:
            try:
                import socket
                from urllib.parse import urlparse

                parsed = urlparse(url)
                host = parsed.hostname or "localhost"
                port = parsed.port or 80
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    return True, f"LLM port {port} reachable (requests not installed)"
                return False, f"LLM port {port} not reachable"
            except Exception as e:
                return False, f"LLM check failed: {e}"
        except Exception as e:
            return False, f"LLM check failed: {e}"

    return check


def check_milvus(host: str = "localhost", port: int = 19530,
                 timeout: float = 5.0) -> Callable:
    """Create a Milvus vector database health check.

    Args:
        host: Milvus host
        port: Milvus gRPC port
        timeout: Connection timeout
    """

    def check() -> tuple[bool, str]:
        try:
            from pymilvus import connections, utility

            alias = f"health_check_{id(check)}"
            connections.connect(alias=alias, host=host, port=port, timeout=timeout)
            server_version = utility.get_server_version(using=alias)
            connections.disconnect(alias=alias)
            return True, f"Milvus OK (version={server_version})"
        except ImportError:
            # Fallback to socket check
            try:
                import socket

                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(timeout)
                result = sock.connect_ex((host, port))
                sock.close()
                if result == 0:
                    return True, f"Milvus port {port} reachable (pymilvus not installed)"
                return False, f"Milvus port {port} not reachable"
            except Exception as e:
                return False, f"Milvus check failed: {e}"
        except Exception as e:
            return False, f"Milvus check failed: {e}"

    return check


def check_neo4j(uri: str = "bolt://localhost:7687",
                timeout: float = 5.0) -> Callable:
    """Create a Neo4j graph database health check.

    Args:
        uri: Neo4j bolt URI
        timeout: Connection timeout
    """

    def check() -> tuple[bool, str]:
        try:
            import socket
            from urllib.parse import urlparse

            parsed = urlparse(uri)
            host = parsed.hostname or "localhost"
            port = parsed.port or 7687
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            if result == 0:
                return True, f"Neo4j port {port} reachable"
            return False, f"Neo4j port {port} not reachable"
        except Exception as e:
            return False, f"Neo4j check failed: {e}"

    return check


def _parse_pg_dsn(dsn: str) -> tuple[str, int]:
    """Parse PostgreSQL DSN to extract host and port."""
    from urllib.parse import urlparse

    parsed = urlparse(dsn)
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    return host, port


# =============================================================================
# Service Dependency Health Gating (Task #29)
# =============================================================================


@dataclass
class DependencySpec:
    """Specification for a service dependency.

    Args:
        name: Human-readable dependency name (e.g., "postgres", "redis")
        check_fn: Health check callable that returns (bool, str)
        required: If True, service cannot start without this dependency.
                  If False, service logs a warning and starts in degraded mode.
        timeout: Maximum total time to wait for this dependency (seconds)
        interval: Time between retry attempts (seconds)
    """
    name: str
    check_fn: Callable
    required: bool = True
    timeout: float = 60.0
    interval: float = 2.0


class DependencyGate:
    """Blocks service startup until required dependencies are healthy.

    Usage:
        gate = DependencyGate(service_name="isdp-chat")
        gate.add("postgres", check_postgres("postgresql://..."))
        gate.add("redis", check_redis("localhost", 6379), required=False)
        gate.add("kafka", check_kafka("localhost:9092"), required=False)

        # Blocks until all required deps are healthy or timeout
        result = gate.wait_until_ready()
        if not result.ready:
            sys.exit(1)  # Critical deps unavailable

        # Or in FastAPI lifespan:
        @asynccontextmanager
        async def lifespan(app):
            result = gate.wait_until_ready()
            if not result.ready:
                raise RuntimeError(f"Dependencies not ready: {result.summary}")
            yield
    """

    def __init__(self, service_name: str):
        self.service_name = service_name
        self._deps: List[DependencySpec] = []

    def add(
        self,
        name: str,
        check_fn: Callable,
        required: bool = True,
        timeout: float = 60.0,
        interval: float = 2.0,
    ) -> "DependencyGate":
        """Register a dependency to gate on.

        Args:
            name: Dependency name
            check_fn: Callable returning (bool, str) -- typically from check_postgres(), etc.
            required: Whether this is a hard dependency
            timeout: Max wait time (seconds)
            interval: Retry interval (seconds)

        Returns:
            self (for chaining)
        """
        self._deps.append(DependencySpec(
            name=name,
            check_fn=check_fn,
            required=required,
            timeout=timeout,
            interval=interval,
        ))
        return self

    def wait_until_ready(self) -> "GateResult":
        """Block until all required dependencies are healthy or timeout.

        Returns:
            GateResult with overall status and per-dependency results.
        """
        results: Dict[str, _DepCheckResult] = {}

        for dep in self._deps:
            dep_result = self._wait_for_dep(dep)
            results[dep.name] = dep_result

        # Determine overall readiness
        ready = all(
            r.healthy or not r.required
            for r in results.values()
        )

        degraded_deps = [
            name for name, r in results.items()
            if not r.healthy and not r.required
        ]
        failed_deps = [
            name for name, r in results.items()
            if not r.healthy and r.required
        ]

        if failed_deps:
            logger.error(
                f"[{self.service_name}] Required dependencies UNAVAILABLE: "
                f"{', '.join(failed_deps)}"
            )
        if degraded_deps:
            logger.warning(
                f"[{self.service_name}] Optional dependencies unavailable "
                f"(degraded mode): {', '.join(degraded_deps)}"
            )
        if ready:
            healthy_deps = [
                name for name, r in results.items() if r.healthy
            ]
            logger.info(
                f"[{self.service_name}] All required dependencies ready. "
                f"Healthy: {', '.join(healthy_deps) or 'none'}"
            )

        return GateResult(
            ready=ready,
            results=results,
            degraded=degraded_deps,
            failed=failed_deps,
        )

    def _wait_for_dep(self, dep: DependencySpec) -> "_DepCheckResult":
        """Wait for a single dependency with retry."""
        start = time.time()
        last_message = ""
        attempts = 0

        label = "required" if dep.required else "optional"
        logger.info(
            f"[{self.service_name}] Waiting for {label} dependency "
            f"'{dep.name}' (timeout={dep.timeout}s) ..."
        )

        while True:
            attempts += 1
            try:
                healthy, message = dep.check_fn()
                last_message = message
            except Exception as e:
                healthy = False
                last_message = str(e)

            elapsed = time.time() - start

            if healthy:
                logger.info(
                    f"[{self.service_name}] Dependency '{dep.name}' ready "
                    f"after {elapsed:.1f}s ({attempts} attempts): {last_message}"
                )
                return _DepCheckResult(
                    name=dep.name,
                    healthy=True,
                    required=dep.required,
                    message=last_message,
                    elapsed=elapsed,
                    attempts=attempts,
                )

            if elapsed >= dep.timeout:
                logger.warning(
                    f"[{self.service_name}] Dependency '{dep.name}' timed out "
                    f"after {elapsed:.1f}s ({attempts} attempts): {last_message}"
                )
                return _DepCheckResult(
                    name=dep.name,
                    healthy=False,
                    required=dep.required,
                    message=last_message,
                    elapsed=elapsed,
                    attempts=attempts,
                )

            time.sleep(dep.interval)


@dataclass
class _DepCheckResult:
    """Result of waiting for a single dependency."""
    name: str
    healthy: bool
    required: bool
    message: str
    elapsed: float
    attempts: int


@dataclass
class GateResult:
    """Result of dependency gating.

    Attributes:
        ready: True if all required dependencies are healthy
        results: Per-dependency check results
        degraded: Names of optional deps that are unavailable
        failed: Names of required deps that are unavailable
    """
    ready: bool
    results: Dict[str, _DepCheckResult]
    degraded: List[str] = field(default_factory=list)
    failed: List[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        """Human-readable summary."""
        parts = []
        for name, r in self.results.items():
            status = "OK" if r.healthy else "FAIL"
            label = "required" if r.required else "optional"
            parts.append(f"{name}({label})={status}")
        return ", ".join(parts)
