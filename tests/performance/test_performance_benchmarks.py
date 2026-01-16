"""
Performance benchmark tests for Grid AutoPilot services.

Measures latency, throughput, resource usage, and scalability under load.
"""

import pytest
import asyncio
import time
import statistics
from typing import Dict, Any, List
from datetime import datetime
import httpx
import psutil
import os


class PerformanceMetrics:
    """Container for performance metrics."""

    def __init__(self):
        self.latencies: List[float] = []
        self.errors: int = 0
        self.success: int = 0
        self.start_time: float = 0
        self.end_time: float = 0

    def add_latency(self, latency: float):
        """Add a latency measurement."""
        self.latencies.append(latency)

    def record_success(self):
        """Record a successful request."""
        self.success += 1

    def record_error(self):
        """Record a failed request."""
        self.errors += 1

    def get_stats(self) -> Dict[str, Any]:
        """Calculate performance statistics."""
        if not self.latencies:
            return {
                "error": "No data collected",
                "success": self.success,
                "errors": self.errors
            }

        duration = self.end_time - self.start_time
        throughput = (self.success + self.errors) / duration if duration > 0 else 0

        return {
            "total_requests": self.success + self.errors,
            "successful": self.success,
            "failed": self.errors,
            "success_rate": self.success / (self.success + self.errors) if (self.success + self.errors) > 0 else 0,
            "duration_seconds": duration,
            "throughput_rps": throughput,
            "latency_ms": {
                "min": min(self.latencies),
                "max": max(self.latencies),
                "mean": statistics.mean(self.latencies),
                "median": statistics.median(self.latencies),
                "p95": self.percentile(self.latencies, 95),
                "p99": self.percentile(self.latencies, 99),
                "stddev": statistics.stdev(self.latencies) if len(self.latencies) > 1 else 0
            }
        }

    @staticmethod
    def percentile(data: List[float], percentile: int) -> float:
        """Calculate percentile value."""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]


class TestServiceLatencyBenchmarks:
    """Latency benchmark tests for individual services."""

    SERVICES = {
        "isdp-llm-engine": "http://localhost:8000",
        "isdp-retrieval": "http://localhost:8001",
        "isdp-scheduling": "http://localhost:8002",
        "gmcp-data-ingestion": "http://localhost:9000",
        "gmcp-vision": "http://localhost:9002",
        "gmcp-nlp": "http://localhost:9003",
        "fcds-alarm-fusion": "http://localhost:7000",
        "fcds-diagnosis": "http://localhost:7001",
    }

    LATENCY_TARGETS = {
        "health_check": 50,  # Health checks should be < 50ms
        "simple_api": 200,   # Simple API calls < 200ms
        "data_processing": 500,  # Data processing < 500ms
        "ml_inference": 1000,  # ML inference < 1s
        "complex_analysis": 3000,  # Complex analysis < 3s
    }

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_health_check_latency(self):
        """
        Benchmark: Health check endpoint latency.
        Target: < 50ms average latency
        """
        metrics = PerformanceMetrics()
        metrics.start_time = time.time()

        async with httpx.AsyncClient(timeout=5.0) as client:
            for _ in range(100):  # 100 requests
                start = time.time()
                try:
                    response = await client.get(f"{list(self.SERVICES.values())[0]}/health/live")
                    latency_ms = (time.time() - start) * 1000
                    metrics.add_latency(latency_ms)
                    if response.status_code == 200:
                        metrics.record_success()
                    else:
                        metrics.record_error()
                except Exception:
                    metrics.record_error()
                    metrics.add_latency(5000)  # Timeout penalty

        metrics.end_time = time.time()
        stats = metrics.get_stats()

        # Print results
        print("\n" + "=" * 60)
        print("BENCHMARK: Health Check Latency")
        print("=" * 60)
        print(f"Requests:       {stats['total_requests']}")
        print(f"Success Rate:   {stats['success_rate']:.2%}")
        print(f"Throughput:     {stats['throughput_rps']:.2f} req/s")
        print(f"Latency (ms):")
        print(f"  Min:          {stats['latency_ms']['min']:.2f}")
        print(f"  Mean:         {stats['latency_ms']['mean']:.2f}")
        print(f"  Median:       {stats['latency_ms']['median']:.2f}")
        print(f"  P95:          {stats['latency_ms']['p95']:.2f}")
        print(f"  P99:          {stats['latency_ms']['p99']:.2f}")
        print(f"  Max:          {stats['latency_ms']['max']:.2f}")
        print("=" * 60)

        # Assert performance target
        assert stats['latency_ms']['mean'] < self.LATENCY_TARGETS['health_check'], \
            f"Health check latency {stats['latency_ms']['mean']:.2f}ms exceeds target {self.LATENCY_TARGETS['health_check']}ms"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_llm_inference_latency(self):
        """
        Benchmark: LLM inference latency.
        Target: < 1s for simple completions
        """
        metrics = PerformanceMetrics()
        metrics.start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            test_prompt = "总结以下内容：电网设备运行正常"

            for _ in range(20):  # 20 inferences
                start = time.time()
                try:
                    response = await client.post(
                        f"{self.SERVICES['isdp-llm-engine']}/v1/completions",
                        json={
                            "prompt": test_prompt,
                            "max_tokens": 100,
                            "temperature": 0.1
                        }
                    )
                    latency_ms = (time.time() - start) * 1000
                    metrics.add_latency(latency_ms)
                    if response.status_code == 200:
                        metrics.record_success()
                    else:
                        metrics.record_error()
                except Exception:
                    metrics.record_error()
                    metrics.add_latency(30000)

        metrics.end_time = time.time()
        stats = metrics.get_stats()

        print("\n" + "=" * 60)
        print("BENCHMARK: LLM Inference Latency")
        print("=" * 60)
        print(f"Requests:       {stats['total_requests']}")
        print(f"Success Rate:   {stats['success_rate']:.2%}")
        print(f"Throughput:     {stats['throughput_rps']:.2f} req/s")
        print(f"Latency (ms):")
        print(f"  Mean:         {stats['latency_ms']['mean']:.2f}")
        print(f"  P95:          {stats['latency_ms']['p95']:.2f}")
        print(f"  P99:          {stats['latency_ms']['p99']:.2f}")
        print("=" * 60)

        assert stats['latency_ms']['p95'] < self.LATENCY_TARGETS['ml_inference'], \
            f"LLM P95 latency {stats['latency_ms']['p95']:.2f}ms exceeds target {self.LATENCY_TARGETS['ml_inference']}ms"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_vision_recognition_latency(self):
        """
        Benchmark: Vision recognition (YOLO + OCR) latency.
        Target: < 1s for single image
        """
        metrics = PerformanceMetrics()
        metrics.start_time = time.time()

        test_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="  # 1x1 pixel

        async with httpx.AsyncClient(timeout=30.0) as client:
            for _ in range(10):
                start = time.time()
                try:
                    response = await client.post(
                        f"{self.SERVICES['gmcp-vision']}/api/v1/recognize",
                        json={
                            "source": "test",
                            "timestamp": datetime.now().isoformat(),
                            "image": test_image
                        }
                    )
                    latency_ms = (time.time() - start) * 1000
                    metrics.add_latency(latency_ms)
                    if response.status_code == 200:
                        metrics.record_success()
                    else:
                        metrics.record_error()
                except Exception:
                    metrics.record_error()
                    metrics.add_latency(30000)

        metrics.end_time = time.time()
        stats = metrics.get_stats()

        print("\n" + "=" * 60)
        print("BENCHMARK: Vision Recognition Latency")
        print("=" * 60)
        print(f"Requests:       {stats['total_requests']}")
        print(f"Success Rate:   {stats['success_rate']:.2%}")
        print(f"Latency (ms):")
        print(f"  Mean:         {stats['latency_ms']['mean']:.2f}")
        print(f"  P95:          {stats['latency_ms']['p95']:.2f}")
        print("=" * 60)

        assert stats['latency_ms']['p95'] < self.LATENCY_TARGETS['ml_inference']

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_alarm_fusion_latency(self):
        """
        Benchmark: Alarm fusion processing latency.
        Target: < 500ms for batch of 10 alarms
        """
        metrics = PerformanceMetrics()
        metrics.start_time = time.time()

        test_alarms = [
            {
                "alarm_id": f"ALM-PERF-{i}",
                "timestamp": datetime.now().isoformat(),
                "type": "breaker_trip",
                "device": f"DEVICE-{i}",
                "severity": "high"
            }
            for i in range(10)
        ]

        async with httpx.AsyncClient(timeout=30.0) as client:
            for _ in range(50):
                start = time.time()
                try:
                    response = await client.post(
                        f"{self.SERVICES['fcds-alarm-fusion']}/api/v1/fuse",
                        json={"alarms": test_alarms}
                    )
                    latency_ms = (time.time() - start) * 1000
                    metrics.add_latency(latency_ms)
                    if response.status_code == 200:
                        metrics.record_success()
                    else:
                        metrics.record_error()
                except Exception:
                    metrics.record_error()
                    metrics.add_latency(30000)

        metrics.end_time = time.time()
        stats = metrics.get_stats()

        print("\n" + "=" * 60)
        print("BENCHMARK: Alarm Fusion Latency")
        print("=" * 60)
        print(f"Requests:       {stats['total_requests']}")
        print(f"Success Rate:   {stats['success_rate']:.2%}")
        print(f"Latency (ms):")
        print(f"  Mean:         {stats['latency_ms']['mean']:.2f}")
        print(f"  P95:          {stats['latency_ms']['p95']:.2f}")
        print("=" * 60)

        assert stats['latency_ms']['p95'] < self.LATENCY_TARGETS['data_processing']


class TestThroughputBenchmarks:
    """Throughput benchmark tests."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_concurrent_request_throughput(self):
        """
        Benchmark: Concurrent request throughput.
        Test with 10, 50, 100 concurrent requests.
        """
        base_url = "http://localhost:8000"
        concurrency_levels = [10, 50, 100]

        print("\n" + "=" * 60)
        print("BENCHMARK: Concurrent Request Throughput")
        print("=" * 60)

        for concurrency in concurrency_levels:
            metrics = PerformanceMetrics()
            metrics.start_time = time.time()

            async with httpx.AsyncClient(timeout=30.0) as client:
                tasks = []
                for i in range(concurrency):
                    task = self._make_request(client, f"{base_url}/health/live", metrics)
                    tasks.append(task)

                await asyncio.gather(*tasks, return_exceptions=True)

            metrics.end_time = time.time()
            stats = metrics.get_stats()

            print(f"\nConcurrency: {concurrency}")
            print(f"  Throughput:     {stats['throughput_rps']:.2f} req/s")
            print(f"  Success Rate:   {stats['success_rate']:.2%}")
            print(f"  Mean Latency:   {stats['latency_ms']['mean']:.2f}ms")
            print(f"  P95 Latency:    {stats['latency_ms']['p95']:.2f}ms")

        print("=" * 60)

    @staticmethod
    async def _make_request(client: httpx.AsyncClient, url: str, metrics: PerformanceMetrics):
        """Make a single HTTP request and record metrics."""
        start = time.time()
        try:
            response = await client.get(url)
            latency_ms = (time.time() - start) * 1000
            metrics.add_latency(latency_ms)
            if response.status_code == 200:
                metrics.record_success()
            else:
                metrics.record_error()
        except Exception:
            metrics.record_error()
            metrics.add_latency(30000)


class TestResourceUsageBenchmarks:
    """Resource usage benchmark tests."""

    @pytest.mark.benchmark
    def test_service_cpu_memory_usage(self):
        """
        Benchmark: CPU and memory usage of services.
        Measure baseline resource consumption.
        """
        print("\n" + "=" * 60)
        print("BENCHMARK: Resource Usage")
        print("=" * 60)

        # Get current process info
        process = psutil.Process(os.getpid())

        # System-wide metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        print(f"\nSystem Resources:")
        print(f"  CPU Usage:      {cpu_percent:.1f}%")
        print(f"  Memory Total:   {memory.total / (1024**3):.2f} GB")
        print(f"  Memory Used:    {memory.used / (1024**3):.2f} GB ({memory.percent:.1f}%)")
        print(f"  Memory Avail:   {memory.available / (1024**3):.2f} GB")
        print(f"  Disk Usage:     {disk.used / (1024**3):.2f} GB / {disk.total / (1024**3):.2f} GB ({disk.percent:.1f}%)")

        print(f"\nTest Process Resources:")
        print(f"  PID:            {process.pid}")
        print(f"  CPU Percent:    {process.cpu_percent(interval=0.1):.1f}%")
        print(f"  Memory RSS:     {process.memory_info().rss / (1024**2):.2f} MB")
        print(f"  Memory VMS:     {process.memory_info().vms / (1024**2):.2f} MB")
        print(f"  Open Files:     {len(process.open_files())}")
        print(f"  Connections:    {len(process.net_connections())}")

        print("=" * 60)

        # Assert reasonable resource usage
        assert memory.percent < 90, "Memory usage too high (>90%)"
        assert disk.percent < 90, "Disk usage too high (>90%)"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_memory_leak_detection(self):
        """
        Benchmark: Memory leak detection.
        Run sustained load and check for memory growth.
        """
        print("\n" + "=" * 60)
        print("BENCHMARK: Memory Leak Detection")
        print("=" * 60)

        process = psutil.Process(os.getpid())
        memory_samples = []

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Run 1000 requests and sample memory every 100 requests
            for i in range(10):
                # Sample memory
                mem_mb = process.memory_info().rss / (1024**2)
                memory_samples.append(mem_mb)
                print(f"  Iteration {i*100:4d}: {mem_mb:.2f} MB")

                # Make 100 requests
                tasks = []
                for _ in range(100):
                    task = client.get("http://localhost:8000/health/live")
                    tasks.append(task)
                await asyncio.gather(*tasks, return_exceptions=True)

        # Check for memory growth
        if len(memory_samples) > 2:
            growth = memory_samples[-1] - memory_samples[0]
            growth_percent = (growth / memory_samples[0]) * 100
            print(f"\nMemory Growth: {growth:.2f} MB ({growth_percent:.1f}%)")

            # Alert if memory grew more than 50%
            if growth_percent > 50:
                print("⚠️  WARNING: Potential memory leak detected")
            else:
                print("✓ No significant memory leak detected")

        print("=" * 60)


class TestScalabilityBenchmarks:
    """Scalability benchmark tests."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires services running")
    @pytest.mark.benchmark
    async def test_load_scaling(self):
        """
        Benchmark: Performance under increasing load.
        Test with 10, 100, 500, 1000 requests.
        """
        base_url = "http://localhost:8000"
        load_levels = [10, 100, 500, 1000]

        print("\n" + "=" * 60)
        print("BENCHMARK: Load Scaling")
        print("=" * 60)

        results = []

        for num_requests in load_levels:
            metrics = PerformanceMetrics()
            metrics.start_time = time.time()

            async with httpx.AsyncClient(timeout=30.0) as client:
                # Send requests in batches of 50
                batch_size = 50
                for i in range(0, num_requests, batch_size):
                    batch = min(batch_size, num_requests - i)
                    tasks = [
                        self._make_request_with_metrics(client, f"{base_url}/health/live", metrics)
                        for _ in range(batch)
                    ]
                    await asyncio.gather(*tasks, return_exceptions=True)

            metrics.end_time = time.time()
            stats = metrics.get_stats()
            results.append(stats)

            print(f"\nLoad: {num_requests} requests")
            print(f"  Throughput:     {stats['throughput_rps']:.2f} req/s")
            print(f"  Success Rate:   {stats['success_rate']:.2%}")
            print(f"  P95 Latency:    {stats['latency_ms']['p95']:.2f}ms")
            print(f"  P99 Latency:    {stats['latency_ms']['p99']:.2f}ms")

        # Check if throughput scales linearly
        print("\n" + "-" * 60)
        print("Scalability Analysis:")
        if len(results) >= 2:
            throughput_ratio = results[-1]["throughput_rps"] / results[0]["throughput_rps"]
            load_ratio = load_levels[-1] / load_levels[0]
            scalability_score = throughput_ratio / load_ratio
            print(f"  Throughput Ratio: {throughput_ratio:.2f}x")
            print(f"  Load Ratio:       {load_ratio:.2f}x")
            print(f"  Scalability:      {scalability_score:.2%} (1.0 = perfect linear scaling)")

            if scalability_score > 0.8:
                print("  ✓ Good scalability")
            elif scalability_score > 0.5:
                print("  ⚠️  Moderate scalability")
            else:
                print("  ✗ Poor scalability - investigation needed")

        print("=" * 60)

    @staticmethod
    async def _make_request_with_metrics(client: httpx.AsyncClient, url: str, metrics: PerformanceMetrics):
        """Make request and record metrics."""
        start = time.time()
        try:
            response = await client.get(url)
            latency_ms = (time.time() - start) * 1000
            metrics.add_latency(latency_ms)
            if response.status_code == 200:
                metrics.record_success()
            else:
                metrics.record_error()
        except Exception:
            metrics.record_error()
            metrics.add_latency(30000)


if __name__ == "__main__":
    # Run benchmarks with pytest
    pytest.main([__file__, "-v", "-s", "-m", "benchmark"])
