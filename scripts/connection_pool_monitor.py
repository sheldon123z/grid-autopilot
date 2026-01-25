#!/usr/bin/env python3
"""
Connection Pool Monitor for User Management Service.

This script monitors and validates database connection pool configuration:
1. Pool size and utilization monitoring
2. Connection checkout times
3. Overflow connection tracking
4. Pool health validation
5. Connection leak detection

Usage:
    # Validate pool configuration
    python scripts/connection_pool_monitor.py --validate

    # Monitor pool in real-time
    python scripts/connection_pool_monitor.py --monitor --interval 5

    # Stress test the pool
    python scripts/connection_pool_monitor.py --stress-test --connections 50

    # Generate report
    python scripts/connection_pool_monitor.py --output pool_report.json

Tasks Covered:
    - 2.8.3.4 Validate connection pool configuration correctness
    - 2.8.3.5 Monitor connection pool usage rate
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
from typing import Any, Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@dataclass
class PoolConfig:
    """Connection pool configuration."""

    pool_size: int = 20
    max_overflow: int = 10
    pool_recycle: int = 3600
    pool_pre_ping: bool = True
    pool_timeout: int = 30
    echo: bool = False


@dataclass
class PoolSnapshot:
    """Point-in-time snapshot of pool state."""

    timestamp: datetime
    pool_size: int
    checked_in: int
    checked_out: int
    overflow: int
    max_overflow: int
    total_connections: int
    utilization_percent: float
    overflow_percent: float

    @property
    def available(self) -> int:
        """Number of available connections."""
        return self.checked_in

    @property
    def is_healthy(self) -> bool:
        """Check if pool is in healthy state."""
        return self.utilization_percent < 90.0 and self.overflow_percent < 50.0


@dataclass
class ConnectionMetrics:
    """Metrics for connection acquisition."""

    checkout_times_ms: List[float] = field(default_factory=list)
    checkout_errors: int = 0
    timeout_errors: int = 0
    total_checkouts: int = 0

    @property
    def avg_checkout_time(self) -> float:
        """Average checkout time."""
        return statistics.mean(self.checkout_times_ms) if self.checkout_times_ms else 0.0

    @property
    def p95_checkout_time(self) -> float:
        """95th percentile checkout time."""
        if len(self.checkout_times_ms) < 2:
            return self.avg_checkout_time
        sorted_times = sorted(self.checkout_times_ms)
        idx = int(len(sorted_times) * 0.95)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def max_checkout_time(self) -> float:
        """Maximum checkout time."""
        return max(self.checkout_times_ms) if self.checkout_times_ms else 0.0


@dataclass
class PoolValidationResult:
    """Result of pool configuration validation."""

    is_valid: bool
    config: PoolConfig
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    benchmark_results: Optional[ConnectionMetrics] = None


@dataclass
class PoolMonitoringReport:
    """Complete pool monitoring report."""

    timestamp: datetime
    database_url: str
    config: PoolConfig
    snapshots: List[PoolSnapshot]
    metrics: ConnectionMetrics
    validation: PoolValidationResult
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "database_url": self.database_url,
            "config": {
                "pool_size": self.config.pool_size,
                "max_overflow": self.config.max_overflow,
                "pool_recycle": self.config.pool_recycle,
                "pool_pre_ping": self.config.pool_pre_ping,
                "pool_timeout": self.config.pool_timeout,
            },
            "validation": {
                "is_valid": self.validation.is_valid,
                "issues": self.validation.issues,
                "recommendations": self.validation.recommendations,
            },
            "metrics": {
                "total_checkouts": self.metrics.total_checkouts,
                "avg_checkout_time_ms": round(self.metrics.avg_checkout_time, 2),
                "p95_checkout_time_ms": round(self.metrics.p95_checkout_time, 2),
                "max_checkout_time_ms": round(self.metrics.max_checkout_time, 2),
                "checkout_errors": self.metrics.checkout_errors,
                "timeout_errors": self.metrics.timeout_errors,
            },
            "snapshots": [
                {
                    "timestamp": s.timestamp.isoformat(),
                    "pool_size": s.pool_size,
                    "checked_in": s.checked_in,
                    "checked_out": s.checked_out,
                    "overflow": s.overflow,
                    "utilization_percent": round(s.utilization_percent, 2),
                    "is_healthy": s.is_healthy,
                }
                for s in self.snapshots[-20:]  # Last 20 snapshots
            ],
            "summary": self.summary,
        }


class ConnectionPoolMonitor:
    """Monitor and validate database connection pool."""

    # Recommended settings for user management service
    RECOMMENDED_CONFIG = {
        "pool_size_min": 5,
        "pool_size_max": 50,
        "max_overflow_ratio": 0.5,  # max_overflow should be ~50% of pool_size
        "pool_recycle_min": 1800,  # 30 minutes
        "pool_recycle_max": 7200,  # 2 hours
        "checkout_time_threshold_ms": 50.0,
    }

    def __init__(
        self,
        database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        config: Optional[PoolConfig] = None,
    ):
        self.database_url = database_url
        self.config = config or PoolConfig()
        self.snapshots: List[PoolSnapshot] = []
        self.metrics = ConnectionMetrics()

    async def create_engine(self):
        """Create SQLAlchemy engine with pool configuration."""
        from sqlalchemy.ext.asyncio import create_async_engine

        return create_async_engine(
            self.database_url,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            pool_recycle=self.config.pool_recycle,
            pool_pre_ping=self.config.pool_pre_ping,
            pool_timeout=self.config.pool_timeout,
            echo=self.config.echo,
        )

    async def get_pool_snapshot(self, engine) -> PoolSnapshot:
        """Get current pool state snapshot."""
        pool = engine.pool

        # Get pool statistics
        pool_size = pool.size()
        checked_in = pool.checkedin()
        checked_out = pool.checkedout()
        overflow = pool.overflow()
        max_overflow = self.config.max_overflow

        total = pool_size + max(0, overflow)
        utilization = (checked_out / total * 100) if total > 0 else 0.0
        overflow_pct = (overflow / max_overflow * 100) if max_overflow > 0 else 0.0

        return PoolSnapshot(
            timestamp=datetime.now(),
            pool_size=pool_size,
            checked_in=checked_in,
            checked_out=checked_out,
            overflow=overflow,
            max_overflow=max_overflow,
            total_connections=total,
            utilization_percent=utilization,
            overflow_percent=overflow_pct,
        )

    async def measure_checkout_time(self, engine) -> float:
        """Measure time to checkout a connection."""
        from sqlalchemy import text

        start_time = time.perf_counter()
        try:
            async with engine.connect() as conn:
                # Execute a simple query to ensure connection is fully established
                await conn.execute(text("SELECT 1"))
                checkout_time_ms = (time.perf_counter() - start_time) * 1000
                self.metrics.checkout_times_ms.append(checkout_time_ms)
                self.metrics.total_checkouts += 1
                return checkout_time_ms
        except asyncio.TimeoutError:
            self.metrics.timeout_errors += 1
            raise
        except Exception:
            self.metrics.checkout_errors += 1
            raise

    def validate_config(self) -> PoolValidationResult:
        """Validate pool configuration against best practices."""
        issues: List[str] = []
        recommendations: List[str] = []
        rec = self.RECOMMENDED_CONFIG

        # Check pool size
        if self.config.pool_size < rec["pool_size_min"]:
            issues.append(
                f"Pool size ({self.config.pool_size}) is below minimum recommended ({rec['pool_size_min']})"
            )
        elif self.config.pool_size > rec["pool_size_max"]:
            issues.append(
                f"Pool size ({self.config.pool_size}) exceeds maximum recommended ({rec['pool_size_max']})"
            )

        # Check max overflow ratio
        overflow_ratio = (
            self.config.max_overflow / self.config.pool_size if self.config.pool_size > 0 else 0
        )
        if overflow_ratio > rec["max_overflow_ratio"] * 2:
            issues.append(
                f"Max overflow ratio ({overflow_ratio:.2f}) is too high. "
                f"Recommended: {rec['max_overflow_ratio']}"
            )
        elif overflow_ratio < rec["max_overflow_ratio"] * 0.5:
            recommendations.append(
                f"Consider increasing max_overflow for burst handling. "
                f"Current ratio: {overflow_ratio:.2f}, recommended: {rec['max_overflow_ratio']}"
            )

        # Check pool recycle
        if self.config.pool_recycle < rec["pool_recycle_min"]:
            recommendations.append(
                f"Pool recycle ({self.config.pool_recycle}s) is aggressive. "
                f"Consider increasing to reduce connection churn."
            )
        elif self.config.pool_recycle > rec["pool_recycle_max"]:
            recommendations.append(
                f"Pool recycle ({self.config.pool_recycle}s) is very long. "
                f"Consider reducing to handle database server restarts."
            )

        # Check pool_pre_ping
        if not self.config.pool_pre_ping:
            issues.append("pool_pre_ping is disabled. Enable it to detect stale connections.")

        # Calculate total max connections
        max_total = self.config.pool_size + self.config.max_overflow
        if max_total > 100:
            recommendations.append(
                f"Maximum total connections ({max_total}) is high. "
                "Ensure database server can handle this load."
            )

        is_valid = len(issues) == 0

        return PoolValidationResult(
            is_valid=is_valid,
            config=self.config,
            issues=issues,
            recommendations=recommendations,
        )

    async def run_benchmark(
        self,
        engine,
        concurrent_connections: int = 20,
        iterations: int = 100,
    ) -> ConnectionMetrics:
        """Run benchmark to test pool under load."""
        logger.info(
            f"Running benchmark: {concurrent_connections} concurrent, {iterations} iterations"
        )

        self.metrics = ConnectionMetrics()

        async def checkout_worker(worker_id: int, count: int):
            for i in range(count):
                try:
                    checkout_time = await self.measure_checkout_time(engine)
                    if checkout_time > self.RECOMMENDED_CONFIG["checkout_time_threshold_ms"]:
                        logger.debug(f"Worker {worker_id}: Slow checkout {checkout_time:.2f}ms")
                except Exception as e:
                    logger.warning(f"Worker {worker_id}: Checkout error: {e}")

        # Calculate iterations per worker
        per_worker = iterations // concurrent_connections

        # Run concurrent workers
        tasks = [checkout_worker(i, per_worker) for i in range(concurrent_connections)]

        start_time = time.perf_counter()
        await asyncio.gather(*tasks)
        total_time = time.perf_counter() - start_time

        logger.info(
            f"Benchmark complete: {self.metrics.total_checkouts} checkouts in {total_time:.2f}s "
            f"({self.metrics.total_checkouts / total_time:.1f} ops/sec)"
        )

        return self.metrics

    async def stress_test(
        self,
        target_connections: int = 50,
        hold_time_seconds: float = 1.0,
    ) -> List[PoolSnapshot]:
        """Stress test the pool by opening many connections."""
        from sqlalchemy import text

        logger.info(
            f"Starting stress test: {target_connections} connections, hold time: {hold_time_seconds}s"
        )

        engine = await self.create_engine()
        snapshots: List[PoolSnapshot] = []
        connections: List[Any] = []

        try:
            # Gradually acquire connections
            for i in range(target_connections):
                try:
                    conn = await engine.connect()
                    await conn.execute(text("SELECT 1"))
                    connections.append(conn)

                    # Take snapshot every 5 connections
                    if (i + 1) % 5 == 0:
                        snapshot = await self.get_pool_snapshot(engine)
                        snapshots.append(snapshot)
                        logger.info(
                            f"Connections: {i + 1}/{target_connections}, "
                            f"Utilization: {snapshot.utilization_percent:.1f}%, "
                            f"Overflow: {snapshot.overflow}"
                        )

                except Exception as e:
                    logger.warning(f"Failed to acquire connection {i + 1}: {e}")
                    break

            # Final snapshot while holding all connections
            final_snapshot = await self.get_pool_snapshot(engine)
            snapshots.append(final_snapshot)

            logger.info(
                f"Peak state: {len(connections)} connections, "
                f"Utilization: {final_snapshot.utilization_percent:.1f}%"
            )

            # Hold connections
            await asyncio.sleep(hold_time_seconds)

        finally:
            # Release all connections
            for conn in connections:
                try:
                    await conn.close()
                except Exception:
                    pass

            await engine.dispose()

        # Final snapshot after release
        engine = await self.create_engine()
        post_release = await self.get_pool_snapshot(engine)
        snapshots.append(post_release)
        await engine.dispose()

        logger.info(f"Post-release utilization: {post_release.utilization_percent:.1f}%")

        return snapshots

    async def monitor_continuous(
        self,
        interval_seconds: int = 5,
        duration_seconds: Optional[int] = None,
    ):
        """Continuously monitor pool state."""
        logger.info(f"Starting continuous monitoring (interval: {interval_seconds}s)")
        if duration_seconds:
            logger.info(f"Will run for {duration_seconds} seconds")
        logger.info("Press Ctrl+C to stop")

        engine = await self.create_engine()
        start_time = time.time()

        # Print header
        print("\n" + "=" * 80)
        print("CONNECTION POOL MONITOR - Real-time")
        print("=" * 80)
        print(
            f"{'Time':<12} {'Size':<8} {'In':<8} {'Out':<8} {'Overflow':<10} {'Util%':<10} {'Status':<10}"
        )
        print("-" * 80)

        try:
            while True:
                snapshot = await self.get_pool_snapshot(engine)
                self.snapshots.append(snapshot)

                status = "OK" if snapshot.is_healthy else "WARNING"
                status_marker = "[OK]" if snapshot.is_healthy else "[!!]"

                print(
                    f"{snapshot.timestamp.strftime('%H:%M:%S'):<12} "
                    f"{snapshot.pool_size:<8} "
                    f"{snapshot.checked_in:<8} "
                    f"{snapshot.checked_out:<8} "
                    f"{snapshot.overflow:<10} "
                    f"{snapshot.utilization_percent:>6.1f}%    "
                    f"{status_marker} {status}"
                )

                # Check duration limit
                if duration_seconds and (time.time() - start_time) >= duration_seconds:
                    logger.info("Duration limit reached")
                    break

                await asyncio.sleep(interval_seconds)

        except KeyboardInterrupt:
            logger.info("\nMonitoring stopped")
        finally:
            await engine.dispose()

        print("-" * 80)
        print(f"Collected {len(self.snapshots)} snapshots")

    async def generate_report(
        self,
        run_benchmark: bool = True,
        benchmark_connections: int = 20,
        benchmark_iterations: int = 100,
    ) -> PoolMonitoringReport:
        """Generate comprehensive monitoring report."""
        logger.info("Generating connection pool report...")

        # Validate configuration
        validation = self.validate_config()

        engine = await self.create_engine()

        try:
            # Get initial snapshot
            snapshot = await self.get_pool_snapshot(engine)
            self.snapshots.append(snapshot)

            # Run benchmark if requested
            if run_benchmark:
                await self.run_benchmark(
                    engine,
                    concurrent_connections=benchmark_connections,
                    iterations=benchmark_iterations,
                )
                validation.benchmark_results = self.metrics

                # Get post-benchmark snapshot
                post_snapshot = await self.get_pool_snapshot(engine)
                self.snapshots.append(post_snapshot)

        finally:
            await engine.dispose()

        # Build summary
        summary = {
            "config_valid": validation.is_valid,
            "issues_count": len(validation.issues),
            "recommendations_count": len(validation.recommendations),
            "total_checkouts": self.metrics.total_checkouts,
            "avg_checkout_time_ms": round(self.metrics.avg_checkout_time, 2),
            "p95_checkout_time_ms": round(self.metrics.p95_checkout_time, 2),
            "checkout_errors": self.metrics.checkout_errors,
            "timeout_errors": self.metrics.timeout_errors,
            "max_utilization_percent": max(
                (s.utilization_percent for s in self.snapshots), default=0.0
            ),
        }

        # Add benchmark recommendations
        if self.metrics.p95_checkout_time > self.RECOMMENDED_CONFIG["checkout_time_threshold_ms"]:
            validation.recommendations.append(
                f"P95 checkout time ({self.metrics.p95_checkout_time:.2f}ms) exceeds threshold "
                f"({self.RECOMMENDED_CONFIG['checkout_time_threshold_ms']}ms). "
                "Consider increasing pool_size."
            )

        return PoolMonitoringReport(
            timestamp=datetime.now(),
            database_url=self.database_url.split("@")[-1],  # Hide credentials
            config=self.config,
            snapshots=self.snapshots,
            metrics=self.metrics,
            validation=validation,
            summary=summary,
        )

    def print_report(self, report: PoolMonitoringReport):
        """Print formatted report."""
        print("\n" + "=" * 80)
        print("CONNECTION POOL MONITORING REPORT")
        print("=" * 80)
        print(f"Timestamp: {report.timestamp.isoformat()}")
        print(f"Database: {report.database_url}")
        print()

        # Configuration
        print("POOL CONFIGURATION")
        print("-" * 40)
        c = report.config
        print(f"  pool_size: {c.pool_size}")
        print(f"  max_overflow: {c.max_overflow}")
        print(f"  pool_recycle: {c.pool_recycle}s")
        print(f"  pool_pre_ping: {c.pool_pre_ping}")
        print(f"  pool_timeout: {c.pool_timeout}s")
        print(f"  max_total_connections: {c.pool_size + c.max_overflow}")
        print()

        # Validation status
        v = report.validation
        status = "VALID" if v.is_valid else "INVALID"
        status_marker = "[OK]" if v.is_valid else "[!!]"
        print("CONFIGURATION VALIDATION")
        print("-" * 40)
        print(f"  Status: {status_marker} {status}")

        if v.issues:
            print("  Issues:")
            for issue in v.issues:
                print(f"    - {issue}")

        if v.recommendations:
            print("  Recommendations:")
            for rec in v.recommendations:
                print(f"    - {rec}")
        print()

        # Benchmark metrics
        m = report.metrics
        if m.total_checkouts > 0:
            print("BENCHMARK RESULTS")
            print("-" * 40)
            print(f"  Total checkouts: {m.total_checkouts}")
            print(f"  Avg checkout time: {m.avg_checkout_time:.2f}ms")
            print(f"  P95 checkout time: {m.p95_checkout_time:.2f}ms")
            print(f"  Max checkout time: {m.max_checkout_time:.2f}ms")
            print(f"  Checkout errors: {m.checkout_errors}")
            print(f"  Timeout errors: {m.timeout_errors}")

            # Checkout time assessment
            threshold = self.RECOMMENDED_CONFIG["checkout_time_threshold_ms"]
            if m.p95_checkout_time <= threshold:
                print(f"  Assessment: [OK] P95 within threshold ({threshold}ms)")
            else:
                print(f"  Assessment: [!!] P95 exceeds threshold ({threshold}ms)")
            print()

        # Summary
        print("SUMMARY")
        print("-" * 40)
        s = report.summary
        print(f"  Configuration valid: {s.get('config_valid', False)}")
        print(f"  Max utilization: {s.get('max_utilization_percent', 0):.1f}%")
        print(f"  Total issues: {s.get('issues_count', 0)}")
        print(f"  Total recommendations: {s.get('recommendations_count', 0)}")
        print()

        # Final assessment
        print("FINAL ASSESSMENT")
        print("-" * 40)
        all_good = (
            v.is_valid
            and (
                m.total_checkouts == 0
                or m.p95_checkout_time <= self.RECOMMENDED_CONFIG["checkout_time_threshold_ms"]
            )
            and m.checkout_errors == 0
            and m.timeout_errors == 0
        )

        if all_good:
            print("  [OK] Connection pool is properly configured and performing well.")
        else:
            print("  [!!] Connection pool has issues that should be addressed.")
            print("       Review the issues and recommendations above.")
        print()
        print("=" * 80)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Monitor database connection pool for User Management Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --validate                    # Validate pool configuration
  %(prog)s --monitor --interval 5        # Real-time monitoring
  %(prog)s --stress-test --connections 50  # Stress test
  %(prog)s --output pool_report.json     # Generate JSON report
        """,
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        help="Database connection URL",
    )
    parser.add_argument(
        "--pool-size",
        type=int,
        default=20,
        help="Pool size (default: 20)",
    )
    parser.add_argument(
        "--max-overflow",
        type=int,
        default=10,
        help="Max overflow (default: 10)",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate pool configuration only",
    )
    parser.add_argument(
        "--monitor",
        action="store_true",
        help="Enable real-time monitoring",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Monitoring interval in seconds (default: 5)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        help="Monitoring duration in seconds (optional)",
    )
    parser.add_argument(
        "--stress-test",
        action="store_true",
        help="Run stress test",
    )
    parser.add_argument(
        "--connections",
        type=int,
        default=50,
        help="Number of connections for stress test (default: 50)",
    )
    parser.add_argument(
        "--benchmark-iterations",
        type=int,
        default=100,
        help="Number of benchmark iterations (default: 100)",
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output file for JSON report",
    )
    parser.add_argument(
        "--no-benchmark",
        action="store_true",
        help="Skip benchmark in report generation",
    )

    args = parser.parse_args()

    # Check for required packages
    try:
        from sqlalchemy.ext.asyncio import create_async_engine  # noqa: F401
    except ImportError:
        logger.error(
            "SQLAlchemy async is required. Install with: pip install sqlalchemy[asyncio] asyncpg"
        )
        return 1

    # Create config
    config = PoolConfig(
        pool_size=args.pool_size,
        max_overflow=args.max_overflow,
    )

    monitor = ConnectionPoolMonitor(
        database_url=args.database_url,
        config=config,
    )

    if args.validate:
        # Just validate configuration
        validation = monitor.validate_config()
        print("\n" + "=" * 60)
        print("POOL CONFIGURATION VALIDATION")
        print("=" * 60)
        print(f"Pool size: {config.pool_size}")
        print(f"Max overflow: {config.max_overflow}")
        print(f"Pool recycle: {config.pool_recycle}s")
        print()

        status = "VALID" if validation.is_valid else "INVALID"
        print(f"Status: [{status}]")

        if validation.issues:
            print("\nIssues:")
            for issue in validation.issues:
                print(f"  - {issue}")

        if validation.recommendations:
            print("\nRecommendations:")
            for rec in validation.recommendations:
                print(f"  - {rec}")

        print("=" * 60)
        return 0 if validation.is_valid else 1

    if args.monitor:
        await monitor.monitor_continuous(
            interval_seconds=args.interval,
            duration_seconds=args.duration,
        )
        return 0

    if args.stress_test:
        snapshots = await monitor.stress_test(
            target_connections=args.connections,
        )
        print("\n" + "=" * 60)
        print("STRESS TEST RESULTS")
        print("=" * 60)
        print(f"{'Time':<12} {'Checked Out':<15} {'Overflow':<12} {'Utilization':<15}")
        print("-" * 60)
        for s in snapshots:
            print(
                f"{s.timestamp.strftime('%H:%M:%S'):<12} "
                f"{s.checked_out:<15} "
                f"{s.overflow:<12} "
                f"{s.utilization_percent:.1f}%"
            )
        print("=" * 60)
        return 0

    # Generate full report
    report = await monitor.generate_report(
        run_benchmark=not args.no_benchmark,
        benchmark_connections=args.pool_size,
        benchmark_iterations=args.benchmark_iterations,
    )

    # Print report
    monitor.print_report(report)

    # Save JSON report if requested
    if args.output:
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump(report.to_dict(), f, indent=2)
        logger.info(f"Report saved to: {output_path}")

    return 0 if report.validation.is_valid else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
