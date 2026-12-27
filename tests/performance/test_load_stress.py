"""
Load and stress tests for Grid AutoPilot services.

Tests system behavior under sustained load and extreme stress conditions.
"""

import asyncio
import random
import time
from typing import Any, Dict, List

import httpx
import pytest


class LoadTestResults:
    """Container for load test results."""

    def __init__(self):
        self.requests_sent: int = 0
        self.requests_success: int = 0
        self.requests_failed: int = 0
        self.latencies: list[float] = []
        self.errors: dict[str, int] = {}
        self.start_time: float = 0
        self.end_time: float = 0

    def record_request(self, latency_ms: float, success: bool, error_type: str = None):
        """Record a request result."""
        self.requests_sent += 1
        self.latencies.append(latency_ms)

        if success:
            self.requests_success += 1
        else:
            self.requests_failed += 1
            if error_type:
                self.errors[error_type] = self.errors.get(error_type, 0) + 1

    def get_summary(self) -> dict[str, Any]:
        """Get test summary."""
        duration = self.end_time - self.start_time
        throughput = self.requests_sent / duration if duration > 0 else 0

        return {
            "duration_seconds": duration,
            "requests_sent": self.requests_sent,
            "requests_success": self.requests_success,
            "requests_failed": self.requests_failed,
            "success_rate": (
                self.requests_success / self.requests_sent if self.requests_sent > 0 else 0
            ),
            "throughput_rps": throughput,
            "errors": self.errors,
            "latency_stats": {
                "min": min(self.latencies) if self.latencies else 0,
                "max": max(self.latencies) if self.latencies else 0,
                "mean": sum(self.latencies) / len(self.latencies) if self.latencies else 0,
            },
        }


class TestSustainedLoadTests:
    """Sustained load tests - realistic production traffic."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.load
    async def test_sustained_load_1hour(self):
        """
        Load Test: 1 hour sustained load at 50 req/s.
        Total: ~180,000 requests over 1 hour.
        """
        base_url = "http://localhost:8000"
        target_rps = 50
        duration_seconds = 3600  # 1 hour
        delay_between_requests = 1.0 / target_rps

        print("\n" + "=" * 70)
        print(
            f"LOAD TEST: Sustained Load - {target_rps} req/s for {duration_seconds/3600:.1f} hour"
        )
        print("=" * 70)

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            request_count = 0
            start = time.time()

            while (time.time() - start) < duration_seconds:
                # Make request
                req_start = time.time()
                try:
                    response = await client.get(f"{base_url}/health/live")
                    latency_ms = (time.time() - req_start) * 1000
                    success = response.status_code == 200
                    results.record_request(
                        latency_ms, success, None if success else f"status_{response.status_code}"
                    )
                except Exception as e:
                    latency_ms = (time.time() - req_start) * 1000
                    results.record_request(latency_ms, False, type(e).__name__)

                request_count += 1

                # Print progress every 1000 requests
                if request_count % 1000 == 0:
                    elapsed = time.time() - start
                    actual_rps = request_count / elapsed
                    print(
                        f"  Progress: {request_count:6d} requests ({elapsed/60:.1f}m elapsed, {actual_rps:.1f} req/s)"
                    )

                # Rate limiting
                await asyncio.sleep(delay_between_requests)

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Duration:       {summary['duration_seconds']/3600:.2f} hours")
        print(f"  Total Requests: {summary['requests_sent']:,}")
        print(f"  Success:        {summary['requests_success']:,} ({summary['success_rate']:.2%})")
        print(f"  Failed:         {summary['requests_failed']:,}")
        print(f"  Throughput:     {summary['throughput_rps']:.2f} req/s")
        print("  Latency (ms):")
        print(f"    Min:          {summary['latency_stats']['min']:.2f}")
        print(f"    Mean:         {summary['latency_stats']['mean']:.2f}")
        print(f"    Max:          {summary['latency_stats']['max']:.2f}")
        if summary["errors"]:
            print("  Errors:")
            for error_type, count in summary["errors"].items():
                print(f"    {error_type}: {count}")
        print("=" * 70)

        # Assert acceptable performance
        assert (
            summary["success_rate"] > 0.99
        ), f"Success rate {summary['success_rate']:.2%} below 99% threshold"
        assert (
            summary["latency_stats"]["mean"] < 200
        ), f"Mean latency {summary['latency_stats']['mean']:.2f}ms exceeds 200ms"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.load
    async def test_sustained_load_realistic_traffic(self):
        """
        Load Test: Realistic traffic pattern with varying load.
        Simulates actual user behavior with peaks and valleys.
        Duration: 15 minutes
        """
        base_url = "http://localhost:8000"
        duration_seconds = 900  # 15 minutes

        print("\n" + "=" * 70)
        print("LOAD TEST: Realistic Traffic Pattern (15 minutes)")
        print("=" * 70)

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            start = time.time()
            request_count = 0

            while (time.time() - start) < duration_seconds:
                elapsed_minutes = (time.time() - start) / 60

                # Vary load based on time (simulate daily pattern)
                if elapsed_minutes < 3:
                    # Morning ramp-up: 20 req/s
                    target_rps = 20
                elif elapsed_minutes < 8:
                    # Peak hours: 80 req/s
                    target_rps = 80
                elif elapsed_minutes < 12:
                    # Afternoon: 50 req/s
                    target_rps = 50
                else:
                    # Evening ramp-down: 30 req/s
                    target_rps = 30

                # Make burst of requests
                batch_size = min(10, target_rps)
                tasks = []
                for _ in range(batch_size):
                    task = self._make_request(client, f"{base_url}/health/live", results)
                    tasks.append(task)

                await asyncio.gather(*tasks, return_exceptions=True)
                request_count += batch_size

                # Progress report
                if request_count % 500 == 0:
                    actual_rps = request_count / (time.time() - start)
                    print(
                        f"  {elapsed_minutes:4.1f}m: {request_count:5d} requests ({actual_rps:5.1f} req/s, target: {target_rps} req/s)"
                    )

                # Rate control
                await asyncio.sleep(batch_size / target_rps)

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Duration:       {summary['duration_seconds']/60:.1f} minutes")
        print(f"  Total Requests: {summary['requests_sent']:,}")
        print(f"  Success Rate:   {summary['success_rate']:.2%}")
        print(f"  Avg Throughput: {summary['throughput_rps']:.2f} req/s")
        print(f"  Mean Latency:   {summary['latency_stats']['mean']:.2f}ms")
        print("=" * 70)

        assert summary["success_rate"] > 0.98

    @staticmethod
    async def _make_request(client: httpx.AsyncClient, url: str, results: LoadTestResults):
        """Make a request and record results."""
        req_start = time.time()
        try:
            response = await client.get(url)
            latency_ms = (time.time() - req_start) * 1000
            success = response.status_code == 200
            results.record_request(
                latency_ms, success, None if success else f"status_{response.status_code}"
            )
        except Exception as e:
            latency_ms = (time.time() - req_start) * 1000
            results.record_request(latency_ms, False, type(e).__name__)


class TestStressTests:
    """Stress tests - push system beyond normal limits."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.stress
    async def test_spike_stress(self):
        """
        Stress Test: Sudden traffic spike.
        Simulate sudden surge from 10 to 500 concurrent requests.
        """
        base_url = "http://localhost:8000"

        print("\n" + "=" * 70)
        print("STRESS TEST: Sudden Traffic Spike (10 → 500 concurrent requests)")
        print("=" * 70)

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Phase 1: Normal load (10 concurrent)
            print("\nPhase 1: Normal load (10 concurrent)")
            tasks = [
                self._make_request(client, f"{base_url}/health/live", results) for _ in range(10)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(2)

            # Phase 2: Spike (500 concurrent)
            print("Phase 2: Spike (500 concurrent)")
            spike_start = time.time()
            tasks = [
                self._make_request(client, f"{base_url}/health/live", results) for _ in range(500)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)
            spike_duration = time.time() - spike_start

            # Phase 3: Recovery (10 concurrent)
            print("Phase 3: Recovery (10 concurrent)")
            await asyncio.sleep(5)
            tasks = [
                self._make_request(client, f"{base_url}/health/live", results) for _ in range(10)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Spike Duration: {spike_duration:.2f}s")
        print(f"  Total Requests: {summary['requests_sent']}")
        print(f"  Success Rate:   {summary['success_rate']:.2%}")
        print(f"  Peak Latency:   {summary['latency_stats']['max']:.2f}ms")
        print(f"  Mean Latency:   {summary['latency_stats']['mean']:.2f}ms")
        if summary["errors"]:
            print("  Errors:")
            for error_type, count in summary["errors"].items():
                print(f"    {error_type}: {count}")
        print("=" * 70)

        # System should handle spike with degraded performance but no failures
        assert summary["success_rate"] > 0.90, "Success rate dropped below 90% during spike"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.stress
    async def test_endurance_stress(self):
        """
        Stress Test: Sustained high load for extended period.
        Run at 150 req/s for 30 minutes (270,000 requests).
        """
        base_url = "http://localhost:8000"
        target_rps = 150
        duration_seconds = 1800  # 30 minutes

        print("\n" + "=" * 70)
        print(f"STRESS TEST: Endurance - {target_rps} req/s for {duration_seconds/60:.0f} minutes")
        print("=" * 70)

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            start = time.time()
            request_count = 0

            while (time.time() - start) < duration_seconds:
                # Send batch of requests
                batch_size = 50
                tasks = [
                    self._make_request(client, f"{base_url}/health/live", results)
                    for _ in range(batch_size)
                ]
                await asyncio.gather(*tasks, return_exceptions=True)
                request_count += batch_size

                # Progress report every 10,000 requests
                if request_count % 10000 == 0:
                    elapsed = time.time() - start
                    actual_rps = request_count / elapsed
                    print(
                        f"  {request_count:7d} requests ({elapsed/60:.1f}m elapsed, {actual_rps:.1f} req/s)"
                    )

                # Rate control
                await asyncio.sleep(batch_size / target_rps)

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Duration:       {summary['duration_seconds']/60:.1f} minutes")
        print(f"  Total Requests: {summary['requests_sent']:,}")
        print(f"  Success Rate:   {summary['success_rate']:.2%}")
        print(f"  Throughput:     {summary['throughput_rps']:.2f} req/s")
        print(f"  Mean Latency:   {summary['latency_stats']['mean']:.2f}ms")
        print("=" * 70)

        # Should maintain high success rate under sustained load
        assert summary["success_rate"] > 0.95, "Success rate dropped below 95% under sustained load"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.stress
    async def test_chaos_stress(self):
        """
        Stress Test: Chaotic traffic pattern.
        Random burst sizes, random delays, mixed endpoints.
        """
        base_urls = [
            "http://localhost:8000/health/live",
            "http://localhost:9000/health/live",
            "http://localhost:7000/health/live",
        ]
        duration_seconds = 300  # 5 minutes

        print("\n" + "=" * 70)
        print("STRESS TEST: Chaos Traffic (5 minutes)")
        print("=" * 70)

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            start = time.time()
            iteration = 0

            while (time.time() - start) < duration_seconds:
                # Random burst size (1-100 requests)
                burst_size = random.randint(1, 100)

                # Random endpoint
                url = random.choice(base_urls)

                # Send burst
                tasks = [self._make_request(client, url, results) for _ in range(burst_size)]
                await asyncio.gather(*tasks, return_exceptions=True)

                # Random delay (0.1-2 seconds)
                delay = random.uniform(0.1, 2.0)
                await asyncio.sleep(delay)

                iteration += 1
                if iteration % 20 == 0:
                    elapsed = time.time() - start
                    print(
                        f"  {elapsed/60:.1f}m: {results.requests_sent} requests ({results.requests_success} success, {results.requests_failed} failed)"
                    )

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Duration:       {summary['duration_seconds']/60:.1f} minutes")
        print(f"  Total Requests: {summary['requests_sent']:,}")
        print(f"  Success Rate:   {summary['success_rate']:.2%}")
        print(f"  Avg Throughput: {summary['throughput_rps']:.2f} req/s")
        print("  Latency (ms):")
        print(f"    Min:          {summary['latency_stats']['min']:.2f}")
        print(f"    Mean:         {summary['latency_stats']['mean']:.2f}")
        print(f"    Max:          {summary['latency_stats']['max']:.2f}")
        print("=" * 70)

        # System should handle chaos with reasonable success rate
        assert summary["success_rate"] > 0.85, "Success rate dropped below 85% under chaotic load"

    @staticmethod
    async def _make_request(client: httpx.AsyncClient, url: str, results: LoadTestResults):
        """Make a request and record results."""
        req_start = time.time()
        try:
            response = await client.get(url)
            latency_ms = (time.time() - req_start) * 1000
            success = response.status_code == 200
            results.record_request(
                latency_ms, success, None if success else f"status_{response.status_code}"
            )
        except Exception as e:
            latency_ms = (time.time() - req_start) * 1000
            results.record_request(latency_ms, False, type(e).__name__)


class TestFailureRecoveryTests:
    """Test system recovery from failures."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running and manual intervention")
    @pytest.mark.stress
    async def test_service_restart_recovery(self):
        """
        Stress Test: Service restart during load.

        Manual steps required:
        1. Start test
        2. When prompted, restart one service: docker restart isdp-llm-engine
        3. Observe recovery time and success rate
        """
        base_url = "http://localhost:8000"
        duration_seconds = 180  # 3 minutes

        print("\n" + "=" * 70)
        print("STRESS TEST: Service Restart Recovery")
        print("=" * 70)
        print("\n⚠️  When you see 'RESTART SERVICE NOW', run:")
        print("    docker restart isdp-llm-engine\n")

        results = LoadTestResults()
        results.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            start = time.time()
            request_count = 0
            restart_triggered = False

            while (time.time() - start) < duration_seconds:
                elapsed = time.time() - start

                # Trigger restart at 30 seconds
                if elapsed > 30 and not restart_triggered:
                    print("\n🔴 RESTART SERVICE NOW! (docker restart isdp-llm-engine)")
                    print("   Continuing load test...\n")
                    restart_triggered = True

                # Make request
                req_start = time.time()
                try:
                    response = await client.get(f"{base_url}/health/live")
                    latency_ms = (time.time() - req_start) * 1000
                    success = response.status_code == 200
                    results.record_request(latency_ms, success)
                except Exception as e:
                    latency_ms = (time.time() - req_start) * 1000
                    results.record_request(latency_ms, False, type(e).__name__)

                request_count += 1

                if request_count % 50 == 0:
                    print(
                        f"  {elapsed:.1f}s: {request_count} requests ({results.requests_success} success, {results.requests_failed} failed)"
                    )

                await asyncio.sleep(0.1)  # 10 req/s

        results.end_time = time.time()
        summary = results.get_summary()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print(f"  Total Requests: {summary['requests_sent']}")
        print(f"  Success Rate:   {summary['success_rate']:.2%}")
        print(f"  Failed Requests: {summary['requests_failed']}")
        if summary["errors"]:
            print("  Error Types:")
            for error_type, count in summary["errors"].items():
                print(f"    {error_type}: {count}")
        print("\nExpected: Temporary failures during restart, then recovery")
        print("=" * 70)


if __name__ == "__main__":
    # Run load tests
    pytest.main([__file__, "-v", "-s", "-m", "load"])

    # Run stress tests
    # pytest.main([__file__, "-v", "-s", "-m", "stress"])
