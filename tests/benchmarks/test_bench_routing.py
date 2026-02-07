"""
Performance benchmarks for agent routing decision latency.

Target: RouterAgent rule-based routing < 50ms per decision.
Measures pure routing logic with mocked LLM to isolate CPU overhead.
"""

import asyncio
import time

import pytest

from chat.agent.router import RouterAgent, RoutingResult
from chat.agent.state import ModuleType, TaskType


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def router_no_llm():
    """RouterAgent with no LLM client (pure rule-based)."""
    return RouterAgent(llm_client=None)


def _make_state(message: str) -> dict:
    """Create a minimal ChatAgentState with a user message."""
    return {
        "messages": [{"role": "user", "content": message}],
        "session_id": "bench-session",
    }


# ---------------------------------------------------------------------------
# Benchmark helpers
# ---------------------------------------------------------------------------


def _bench_sync(func, iterations=1000):
    """Run a sync function N times and return (total_ms, per_call_ms)."""
    start = time.perf_counter()
    for _ in range(iterations):
        func()
    elapsed = time.perf_counter() - start
    return elapsed * 1000, (elapsed / iterations) * 1000


async def _bench_async(coro_factory, iterations=1000):
    """Run an async callable N times and return (total_ms, per_call_ms)."""
    start = time.perf_counter()
    for _ in range(iterations):
        await coro_factory()
    elapsed = time.perf_counter() - start
    return elapsed * 1000, (elapsed / iterations) * 1000


# ===========================================================================
# Routing benchmarks
# ===========================================================================


class TestRuleBasedRoutingPerformance:
    """Benchmark rule-based routing (no LLM call)."""

    def test_gmcp_routing_latency(self, router_no_llm, benchmark):
        """GMCP keyword routing should be fast."""
        state = _make_state("查看10kV线路的拓扑数据和实时量测状态")
        benchmark(lambda: asyncio.run(router_no_llm.route(state)))

    def test_isdp_routing_latency(self, router_no_llm, benchmark):
        """ISDP keyword routing."""
        state = _make_state("生成下周的检修计划排程，并校核风险")
        benchmark(lambda: asyncio.run(router_no_llm.route(state)))

    def test_fcds_routing_latency(self, router_no_llm, benchmark):
        """FCDS keyword routing."""
        state = _make_state("分析当前告警的根因，给出故障诊断和处置建议")
        benchmark(lambda: asyncio.run(router_no_llm.route(state)))

    @pytest.mark.asyncio
    async def test_routing_latency_under_50ms(self, router_no_llm):
        """Assert rule-based routing stays under 50ms target."""
        messages = [
            "查看10kV线路的拓扑数据",
            "生成检修计划",
            "分析告警根因",
            "查询实时数据",
            "生成操作票",
            "诊断故障原因",
            "查看时序趋势",
            "安排停电检修",
        ]

        max_latency_ms = 0.0
        for msg in messages:
            state = _make_state(msg)
            start = time.perf_counter()
            await router_no_llm.route(state)
            elapsed_ms = (time.perf_counter() - start) * 1000
            max_latency_ms = max(max_latency_ms, elapsed_ms)

        assert max_latency_ms < 50.0, (
            f"Rule-based routing max latency {max_latency_ms:.2f}ms exceeds 50ms target"
        )

    @pytest.mark.asyncio
    async def test_routing_throughput(self, router_no_llm):
        """Measure rule-based routing throughput (calls/second)."""
        state = _make_state("查看10kV变电站的实时数据和拓扑结构")
        iterations = 5000

        total_ms, per_call_ms = await _bench_async(
            lambda: router_no_llm.route(state), iterations
        )

        throughput = iterations / (total_ms / 1000)
        # Should handle at least 10000 routing decisions per second
        assert throughput > 10000, (
            f"Routing throughput {throughput:.0f} ops/s below 10000 ops/s target"
        )

    @pytest.mark.asyncio
    async def test_routing_correctness_across_modules(self, router_no_llm):
        """Verify routing accuracy across all modules."""
        test_cases = [
            ("查看数据监测和拓扑信息", ModuleType.GMCP),
            ("安排调度计划", ModuleType.ISDP),
            ("告警故障诊断", ModuleType.FCDS),
        ]

        for message, expected_module in test_cases:
            state = _make_state(message)
            result = await router_no_llm.route(state)
            assert result.module == expected_module, (
                f"'{message}' routed to {result.module}, expected {expected_module}"
            )


class TestRuleBasedRoutingSubComponents:
    """Benchmark individual routing sub-components."""

    @pytest.fixture
    def router(self):
        return RouterAgent(llm_client=None)

    def test_module_detection_speed(self, router, benchmark):
        """Module detection keyword matching."""
        benchmark(router._detect_module, "查看10kv线路拓扑数据和实时量测状态")

    def test_sub_module_detection_speed(self, router, benchmark):
        """Sub-module detection."""
        benchmark(router._detect_sub_module, ModuleType.GMCP, "查看拓扑数据")

    def test_task_type_detection_speed(self, router, benchmark):
        """Task type detection."""
        benchmark(router._detect_task_type, "查看当前的实时数据")

    def test_risk_level_detection_speed(self, router, benchmark):
        """Risk level detection."""
        benchmark(router._detect_risk_level, "紧急处理断路器故障")

    def test_entity_extraction_speed(self, router, benchmark):
        """Entity extraction from user message."""
        benchmark(
            router._extract_entities,
            '查看变电站"城南站"的CT200设备状态',
        )

    def test_empty_message_fast_path(self, router):
        """Empty messages should return quickly via fast path."""
        start = time.perf_counter()
        for _ in range(10000):
            router._rule_based_route("")
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / 10000
        assert per_call < 1.0, f"Empty message routing {per_call:.3f}ms > 1ms"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--benchmark-enable"])
