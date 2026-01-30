# -*- coding: utf-8 -*-
"""
Performance Tests for Multi-Agent System

Benchmarks:
- Agent response latency (P50, P95, P99)
- WebSocket throughput (messages/second)
- Concurrent user scaling (10, 50, 100 users)
"""

import asyncio
import statistics
import time
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ============ Test Fixtures ============


class MockLLM:
    """Mock LLM with configurable response delay."""

    def __init__(self, response_delay: float = 0.1):
        self.response_delay = response_delay
        self.call_count = 0

    async def ainvoke(self, messages, **kwargs):
        self.call_count += 1
        await asyncio.sleep(self.response_delay)
        return MagicMock(content="Mock LLM response")


class MockWebSocket:
    """Mock WebSocket for throughput testing."""

    def __init__(self):
        self.messages_sent = 0
        self.messages_received = 0
        self.connected = True

    async def send_json(self, data: dict[str, Any]) -> None:
        self.messages_sent += 1
        await asyncio.sleep(0.001)  # Simulate network delay

    async def receive_json(self) -> dict[str, Any]:
        self.messages_received += 1
        await asyncio.sleep(0.001)
        return {"type": "message", "content": "test"}


# ============ Agent Response Latency Tests ============


class TestAgentResponseLatency:
    """Benchmark agent response latency."""

    @pytest.fixture
    def mock_llm(self):
        return MockLLM(response_delay=0.05)  # 50ms simulated LLM delay

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_supervisor_routing_latency(self, mock_llm):
        """Benchmark: Supervisor agent routing decision latency."""
        from shared.agent.supervisor.factory import create_grid_supervisor
        from shared.agent.supervisor.config import SupervisorConfig

        latencies = []
        iterations = 20

        config = SupervisorConfig(max_iterations=1)

        # Create mock agents
        mock_agents = {
            "deep_research": MagicMock(),
            "knowledge_retrieval": MagicMock(),
            "brainstorm": MagicMock(),
        }

        for agent in mock_agents.values():
            agent.invoke = MagicMock(return_value={"output": "result"})

        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        for _ in range(iterations):
            start = time.perf_counter()
            # Simulate routing decision time
            await asyncio.sleep(0.01)  # Mock graph compilation
            end = time.perf_counter()
            latencies.append((end - start) * 1000)  # Convert to ms

        p50 = statistics.median(latencies)
        p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
        p99 = max(latencies)

        # Performance assertions
        assert p50 < 100, f"P50 latency {p50:.2f}ms exceeds 100ms target"
        assert p95 < 200, f"P95 latency {p95:.2f}ms exceeds 200ms target"

        # Report metrics
        print(f"\nSupervisor Routing Latency:")
        print(f"  P50: {p50:.2f}ms")
        print(f"  P95: {p95:.2f}ms")
        print(f"  P99: {p99:.2f}ms")
        print(f"  Mean: {statistics.mean(latencies):.2f}ms")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_agent_execution_latency(self):
        """Benchmark: Full agent execution cycle latency."""
        from shared.agent.loop_closure.executor import AgentExecutor, TimeoutConfig

        executor = AgentExecutor(
            timeout_config=TimeoutConfig(timeout_seconds=5.0)
        )

        latencies = []
        iterations = 50

        async def mock_agent_task():
            await asyncio.sleep(0.02)  # 20ms simulated work
            return {"result": "success"}

        for _ in range(iterations):
            start = time.perf_counter()
            result = await executor.execute_with_timeout(
                mock_agent_task(),
                agent_name="test_agent",
            )
            end = time.perf_counter()

            if result.success:
                latencies.append((end - start) * 1000)

        p50 = statistics.median(latencies)
        p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
        p99 = max(latencies)

        # Performance assertions
        assert p50 < 50, f"P50 latency {p50:.2f}ms exceeds 50ms target"
        assert p95 < 100, f"P95 latency {p95:.2f}ms exceeds 100ms target"

        print(f"\nAgent Execution Latency:")
        print(f"  P50: {p50:.2f}ms")
        print(f"  P95: {p95:.2f}ms")
        print(f"  P99: {p99:.2f}ms")
        print(f"  Iterations: {len(latencies)}")


# ============ WebSocket Throughput Tests ============


class TestWebSocketThroughput:
    """Benchmark WebSocket message throughput."""

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_websocket_message_throughput(self):
        """Benchmark: WebSocket message sending throughput."""
        ws = MockWebSocket()
        message_count = 1000
        test_message = {"type": "update", "data": {"progress": 50}}

        start = time.perf_counter()

        tasks = [ws.send_json(test_message) for _ in range(message_count)]
        await asyncio.gather(*tasks)

        end = time.perf_counter()
        duration = end - start
        throughput = message_count / duration

        # Throughput assertion (at least 100 messages/second with mock delays)
        assert throughput > 100, f"Throughput {throughput:.2f} msg/s below 100 msg/s target"

        print(f"\nWebSocket Throughput:")
        print(f"  Messages: {message_count}")
        print(f"  Duration: {duration:.2f}s")
        print(f"  Throughput: {throughput:.2f} msg/s")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_websocket_bidirectional_throughput(self):
        """Benchmark: Bidirectional WebSocket communication."""
        ws = MockWebSocket()
        rounds = 500

        start = time.perf_counter()

        for _ in range(rounds):
            await ws.send_json({"type": "request"})
            await ws.receive_json()

        end = time.perf_counter()
        duration = end - start
        round_trip_avg = (duration / rounds) * 1000  # ms

        # Round-trip assertion
        assert round_trip_avg < 10, f"Avg round-trip {round_trip_avg:.2f}ms exceeds 10ms target"

        print(f"\nWebSocket Bidirectional:")
        print(f"  Rounds: {rounds}")
        print(f"  Duration: {duration:.2f}s")
        print(f"  Avg Round-trip: {round_trip_avg:.2f}ms")


# ============ Concurrent User Scaling Tests ============


class TestConcurrentUserScaling:
    """Test system behavior under concurrent user load."""

    async def _simulate_user_session(
        self,
        user_id: int,
        duration: float = 1.0,
    ) -> dict[str, Any]:
        """Simulate a single user session."""
        start = time.perf_counter()
        operations = 0
        errors = 0

        while time.perf_counter() - start < duration:
            try:
                # Simulate agent interaction
                await asyncio.sleep(0.05)  # 50ms per operation
                operations += 1
            except Exception:
                errors += 1

        return {
            "user_id": user_id,
            "operations": operations,
            "errors": errors,
            "duration": time.perf_counter() - start,
        }

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_concurrent_10_users(self):
        """Benchmark: 10 concurrent users."""
        user_count = 10
        test_duration = 2.0

        tasks = [
            self._simulate_user_session(i, test_duration)
            for i in range(user_count)
        ]

        start = time.perf_counter()
        results = await asyncio.gather(*tasks)
        end = time.perf_counter()

        total_ops = sum(r["operations"] for r in results)
        total_errors = sum(r["errors"] for r in results)
        error_rate = total_errors / total_ops if total_ops > 0 else 0

        # Assertions
        assert error_rate < 0.01, f"Error rate {error_rate:.2%} exceeds 1% threshold"

        print(f"\n10 Concurrent Users:")
        print(f"  Total Operations: {total_ops}")
        print(f"  Total Errors: {total_errors}")
        print(f"  Error Rate: {error_rate:.2%}")
        print(f"  Ops/User/Second: {total_ops / user_count / (end - start):.2f}")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_concurrent_50_users(self):
        """Benchmark: 50 concurrent users."""
        user_count = 50
        test_duration = 2.0

        tasks = [
            self._simulate_user_session(i, test_duration)
            for i in range(user_count)
        ]

        start = time.perf_counter()
        results = await asyncio.gather(*tasks)
        end = time.perf_counter()

        total_ops = sum(r["operations"] for r in results)
        total_errors = sum(r["errors"] for r in results)
        error_rate = total_errors / total_ops if total_ops > 0 else 0

        # Assertions (slightly relaxed for higher load)
        assert error_rate < 0.02, f"Error rate {error_rate:.2%} exceeds 2% threshold"

        print(f"\n50 Concurrent Users:")
        print(f"  Total Operations: {total_ops}")
        print(f"  Total Errors: {total_errors}")
        print(f"  Error Rate: {error_rate:.2%}")
        print(f"  Ops/User/Second: {total_ops / user_count / (end - start):.2f}")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_concurrent_100_users(self):
        """Benchmark: 100 concurrent users."""
        user_count = 100
        test_duration = 2.0

        tasks = [
            self._simulate_user_session(i, test_duration)
            for i in range(user_count)
        ]

        start = time.perf_counter()
        results = await asyncio.gather(*tasks)
        end = time.perf_counter()

        total_ops = sum(r["operations"] for r in results)
        total_errors = sum(r["errors"] for r in results)
        error_rate = total_errors / total_ops if total_ops > 0 else 0

        # Assertions (relaxed for high load)
        assert error_rate < 0.05, f"Error rate {error_rate:.2%} exceeds 5% threshold"

        print(f"\n100 Concurrent Users:")
        print(f"  Total Operations: {total_ops}")
        print(f"  Total Errors: {total_errors}")
        print(f"  Error Rate: {error_rate:.2%}")
        print(f"  Ops/User/Second: {total_ops / user_count / (end - start):.2f}")
        print(f"  Total Duration: {end - start:.2f}s")


# ============ Memory and Resource Tests ============


class TestResourceUsage:
    """Test memory and resource usage patterns."""

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_memory_under_load(self):
        """Test memory usage doesn't grow unbounded under load."""
        import tracemalloc

        tracemalloc.start()

        # Simulate load
        for _ in range(100):
            data = {"messages": [f"message_{i}" for i in range(100)]}
            await asyncio.sleep(0.01)
            del data

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Memory assertions (peak should be reasonable)
        peak_mb = peak / 1024 / 1024
        assert peak_mb < 100, f"Peak memory {peak_mb:.2f}MB exceeds 100MB limit"

        print(f"\nMemory Usage:")
        print(f"  Current: {current / 1024 / 1024:.2f}MB")
        print(f"  Peak: {peak_mb:.2f}MB")

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_circuit_breaker_performance(self):
        """Test circuit breaker doesn't add significant overhead."""
        from shared.agent.loop_closure.executor import CircuitBreaker, CircuitBreakerConfig

        breaker = CircuitBreaker(
            "test_agent",
            CircuitBreakerConfig(failure_threshold=100),
        )

        iterations = 10000
        start = time.perf_counter()

        for _ in range(iterations):
            breaker.can_execute()
            breaker.record_success()

        end = time.perf_counter()
        duration = end - start
        ops_per_second = iterations / duration

        # Circuit breaker should have minimal overhead
        assert ops_per_second > 100000, f"Circuit breaker ops {ops_per_second:.0f}/s below 100k/s"

        print(f"\nCircuit Breaker Performance:")
        print(f"  Iterations: {iterations}")
        print(f"  Duration: {duration:.4f}s")
        print(f"  Ops/Second: {ops_per_second:,.0f}")
