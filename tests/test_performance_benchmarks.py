"""
Performance Benchmark Tests

Tests cover:
- RouterAgent rule-based routing latency (<50ms)
- RouterAgent entity extraction throughput
- InMemoryExecutionStore CRUD performance under load
- InMemoryExecutionStore concurrent access scalability
- NotificationManager broadcast throughput (mock WebSocket)
- LLM ProviderManager failover latency
- Encryption encrypt/decrypt throughput
- Permission check throughput

All benchmarks use wall-clock time via time.perf_counter and assert
hard upper bounds to catch performance regressions.
"""

import asyncio
import statistics
import time
from datetime import UTC, datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from chat.agent.router import RouterAgent, RoutingResult
from chat.agent.state import ModuleType, TaskType
from chat.executions.config import ExecutionConfig
from chat.executions.models import (ExecutionEventRecord, ExecutionProgress,
                                    ExecutionSource, ExecutionSummary)
from chat.executions.store import InMemoryExecutionStore
from chat.services.notification_manager import (ConnectionInfo,
                                                NotificationManager)

# ============================================================================
# Helpers
# ============================================================================


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _make_summary(
    exec_id: str, user_id: str = "user-1", session_id: str = "sess-1"
) -> ExecutionSummary:
    return ExecutionSummary(
        execution_id=exec_id,
        session_id=session_id,
        user_id=user_id,
        source=ExecutionSource.CHAT_AGENT,
        title=f"Execution {exec_id}",
        status="running",
        created_at=_now_iso(),
        updated_at=_now_iso(),
    )


def _make_store(max_per_user: int = 100, max_per_session: int = 100) -> InMemoryExecutionStore:
    config = ExecutionConfig(
        max_concurrent_per_user=max_per_user,
        max_concurrent_per_session=max_per_session,
        retention_hours=24,
        event_buffer_size=500,
    )
    return InMemoryExecutionStore(config)


def _run_benchmark(func, iterations: int = 100) -> dict:
    """Run func `iterations` times and return timing statistics (ms)."""
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func()
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)
    return {
        "min": min(times),
        "max": max(times),
        "mean": statistics.mean(times),
        "median": statistics.median(times),
        "p95": sorted(times)[int(len(times) * 0.95)],
        "p99": sorted(times)[int(len(times) * 0.99)],
        "iterations": iterations,
    }


async def _run_async_benchmark(func, iterations: int = 100) -> dict:
    """Run async func `iterations` times and return timing statistics (ms)."""
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        await func()
        elapsed = (time.perf_counter() - start) * 1000  # ms
        times.append(elapsed)
    return {
        "min": min(times),
        "max": max(times),
        "mean": statistics.mean(times),
        "median": statistics.median(times),
        "p95": sorted(times)[int(len(times) * 0.95)],
        "p99": sorted(times)[int(len(times) * 0.99)],
        "iterations": iterations,
    }


# ============================================================================
# 1. RouterAgent Rule-Based Routing Latency
# ============================================================================


class TestRouterRoutingLatency:
    """Benchmark rule-based routing: must complete in <50ms per call."""

    def setup_method(self):
        self.router = RouterAgent(llm_client=None)

    def test_rule_based_route_latency(self):
        """Single rule-based route call is under 5ms."""
        messages = [
            "请查询220kV变电站实时数据",
            "执行停电操作",
            "分析故障原因并生成处置方案",
            "查看今日计划调度安排",
            "告警分析BB01断路器跳闸",
        ]
        for msg in messages:
            stats = _run_benchmark(lambda m=msg: self.router._rule_based_route(m), iterations=200)
            assert (
                stats["p95"] < 5
            ), f"Rule-based route p95={stats['p95']:.2f}ms exceeds 5ms for: {msg}"

    def test_rule_based_route_batch_throughput(self):
        """1000 route calls complete in <1 second total."""
        start = time.perf_counter()
        for i in range(1000):
            self.router._rule_based_route(f"查询变电站{i}的实时运行数据")
        elapsed = time.perf_counter() - start
        assert elapsed < 1.0, f"1000 routes took {elapsed:.2f}s, exceeds 1s"

    def test_detect_module_latency(self):
        """Module detection is fast for various message patterns."""
        messages = [
            "数据接入",  # GMCP
            "调度计划",  # ISDP
            "故障诊断",  # FCDS
            "这是一条普通消息",  # default ISDP
        ]
        for msg in messages:
            stats = _run_benchmark(lambda m=msg: self.router._detect_module(m), iterations=500)
            assert stats["p95"] < 1, f"detect_module p95={stats['p95']:.2f}ms exceeds 1ms"

    def test_entity_extraction_latency(self):
        """Entity extraction with regex is fast."""
        messages = [
            '请检查"BB01"断路器状态',
            "设备编号T12345运行异常",
            '跳闸设备"TR220-01" "TR220-02" "BB-03"需要诊断',
            "无特殊实体的普通消息",
        ]
        for msg in messages:
            stats = _run_benchmark(lambda m=msg: self.router._extract_entities(m), iterations=500)
            assert stats["p95"] < 2, f"entity extraction p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_multimodal_message_extraction_latency(self):
        """Multimodal message extraction is fast."""
        multimodal_msg = {
            "role": "user",
            "content": [
                {"type": "text", "text": "请分析这张图片中的设备状态"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                {"type": "text", "text": "重点关注变压器温度"},
            ],
        }
        messages = [multimodal_msg]

        stats = _run_benchmark(
            lambda: self.router._extract_last_user_message(messages), iterations=500
        )
        assert stats["p95"] < 1, f"multimodal extraction p95={stats['p95']:.2f}ms exceeds 1ms"


# ============================================================================
# 2. InMemoryExecutionStore Performance
# ============================================================================


class TestExecutionStorePerformance:
    """Benchmark ExecutionStore CRUD operations under load."""

    def test_create_throughput(self):
        """Creating 1000 executions takes <2 seconds."""
        store = _make_store()
        start = time.perf_counter()
        for i in range(1000):
            store.create(
                _make_summary(f"exec-{i}", user_id=f"user-{i % 100}", session_id=f"sess-{i}")
            )
        elapsed = time.perf_counter() - start
        assert elapsed < 2.0, f"1000 creates took {elapsed:.2f}s, exceeds 2s"

    def test_get_latency_with_large_store(self):
        """Get by ID is fast even with 1000 stored executions."""
        store = _make_store()
        for i in range(1000):
            store.create(
                _make_summary(f"exec-{i}", user_id=f"user-{i % 100}", session_id=f"sess-{i}")
            )

        stats = _run_benchmark(lambda: store.get("exec-500"), iterations=500)
        assert stats["p95"] < 5, f"get p95={stats['p95']:.2f}ms exceeds 5ms with 1000 records"

    def test_list_latency_with_large_store(self):
        """List with filtering is fast with 1000 records."""
        store = _make_store()
        for i in range(1000):
            store.create(
                _make_summary(f"exec-{i}", user_id=f"user-{i % 50}", session_id=f"sess-{i % 10}")
            )

        # Filter by session
        stats = _run_benchmark(lambda: store.list(session_id="sess-5", limit=20), iterations=200)
        assert stats["p95"] < 20, f"list p95={stats['p95']:.2f}ms exceeds 20ms"

    def test_update_throughput(self):
        """Update operations are fast."""
        store = _make_store()
        for i in range(100):
            store.create(_make_summary(f"exec-{i}"))

        stats = _run_benchmark(
            lambda: store.update("exec-50", status="executing", updated_at=_now_iso()),
            iterations=500,
        )
        assert stats["p95"] < 2, f"update p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_append_event_throughput(self):
        """Appending events is fast."""
        store = _make_store()
        store.create(_make_summary("exec-events"))

        counter = [0]

        def append_one():
            counter[0] += 1
            store.append_event(
                "exec-events",
                event_type="step_update",
                timestamp=_now_iso(),
                data={"step": counter[0], "status": "ok"},
            )

        stats = _run_benchmark(append_one, iterations=500)
        assert stats["p95"] < 2, f"append_event p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_event_buffer_overflow_performance(self):
        """Event buffer trimming doesn't degrade performance."""
        config = ExecutionConfig(
            max_concurrent_per_user=100,
            max_concurrent_per_session=100,
            event_buffer_size=100,  # Small buffer
        )
        store = InMemoryExecutionStore(config)
        store.create(_make_summary("exec-overflow"))

        # Fill beyond buffer
        for i in range(200):
            store.append_event(
                "exec-overflow",
                event_type="step",
                timestamp=_now_iso(),
                data={"n": i},
            )

        # Appending after overflow should still be fast
        stats = _run_benchmark(
            lambda: store.append_event(
                "exec-overflow",
                event_type="step",
                timestamp=_now_iso(),
                data={"overflow": True},
            ),
            iterations=200,
        )
        assert stats["p95"] < 3, f"post-overflow append p95={stats['p95']:.2f}ms exceeds 3ms"

    def test_get_events_with_cursor_performance(self):
        """Cursor-based event retrieval is fast."""
        store = _make_store()
        store.create(_make_summary("exec-cursor"))
        for i in range(500):
            store.append_event(
                "exec-cursor",
                event_type="step",
                timestamp=_now_iso(),
                data={"n": i},
            )

        stats = _run_benchmark(
            lambda: store.get_events("exec-cursor", after_cursor=250, limit=50),
            iterations=200,
        )
        assert stats["p95"] < 10, f"get_events p95={stats['p95']:.2f}ms exceeds 10ms"

    def test_cleanup_expired_performance(self):
        """Cleanup of expired records doesn't cause spikes."""
        config = ExecutionConfig(
            max_concurrent_per_user=5000,
            max_concurrent_per_session=5000,
            retention_hours=1,
        )
        store = InMemoryExecutionStore(config)

        # Create records and mark half as completed with old timestamps
        for i in range(500):
            summary = _make_summary(f"exec-{i}", user_id=f"user-{i}", session_id=f"sess-{i}")
            store.create(summary)
            if i % 2 == 0:
                # Set completed_at to 2 hours ago so it passes retention cutoff
                from datetime import timedelta

                old_time = (datetime.now() - timedelta(hours=2)).isoformat()
                store.update(f"exec-{i}", status="completed", completed_at=old_time)

        stats = _run_benchmark(lambda: store._cleanup_expired(), iterations=100)
        assert stats["p95"] < 50, f"cleanup p95={stats['p95']:.2f}ms exceeds 50ms with 500 records"


# ============================================================================
# 3. NotificationManager Broadcast Throughput
# ============================================================================


class TestNotificationBroadcastThroughput:
    """Benchmark WebSocket broadcast operations."""

    @pytest.mark.asyncio
    async def test_broadcast_to_single_user_latency(self):
        """Broadcasting to a single user with 5 connections is fast."""
        pool = MagicMock()
        manager = NotificationManager(pool, max_connections_per_user=10)

        # Add 5 mock connections for one user
        for _ in range(5):
            ws = AsyncMock()
            ws.send_json = AsyncMock()
            await manager.add_connection("user-1", ws)

        message = {"type": "execution_update", "status": "running", "progress": 50}

        stats = await _run_async_benchmark(
            lambda: manager.broadcast_to_user("user-1", message),
            iterations=200,
        )
        assert stats["p95"] < 5, f"broadcast p95={stats['p95']:.2f}ms exceeds 5ms"

    @pytest.mark.asyncio
    async def test_broadcast_to_many_users_latency(self):
        """Broadcasting to one user among many doesn't degrade."""
        pool = MagicMock()
        manager = NotificationManager(pool, max_connections_per_user=10)

        # Add connections for 50 different users
        for u in range(50):
            for _ in range(3):
                ws = AsyncMock()
                ws.send_json = AsyncMock()
                await manager.add_connection(f"user-{u}", ws)

        message = {"type": "execution_update", "status": "completed"}

        stats = await _run_async_benchmark(
            lambda: manager.broadcast_to_user("user-25", message),
            iterations=200,
        )
        assert stats["p95"] < 5, f"broadcast among 50 users p95={stats['p95']:.2f}ms exceeds 5ms"

    @pytest.mark.asyncio
    async def test_broadcast_with_subscription_filtering(self):
        """Subscription-based filtering doesn't add significant overhead."""
        pool = MagicMock()
        manager = NotificationManager(pool, max_connections_per_user=10)

        # 5 connections, 3 subscribe to specific execution
        for i in range(5):
            ws = AsyncMock()
            ws.send_json = AsyncMock()
            conn_info = await manager.add_connection(f"user-1", ws)
            if i < 3:
                conn_info.subscribe_all = False
                conn_info.subscriptions = {"exec-target"}

        message = {"type": "execution_update", "execution_id": "exec-target"}

        stats = await _run_async_benchmark(
            lambda: manager.broadcast_execution_update("user-1", "exec-target", message),
            iterations=200,
        )
        assert stats["p95"] < 5, f"filtered broadcast p95={stats['p95']:.2f}ms exceeds 5ms"

    @pytest.mark.asyncio
    async def test_add_remove_connection_churn(self):
        """Connection add/remove churn performance."""
        pool = MagicMock()
        manager = NotificationManager(pool, max_connections_per_user=100)

        async def churn_cycle():
            ws = AsyncMock()
            ws.send_json = AsyncMock()
            await manager.add_connection("user-churn", ws)
            await manager.remove_connection("user-churn", ws)

        stats = await _run_async_benchmark(churn_cycle, iterations=200)
        assert stats["p95"] < 3, f"connection churn p95={stats['p95']:.2f}ms exceeds 3ms"


# ============================================================================
# 4. LLM ProviderManager Failover Latency
# ============================================================================


class TestProviderManagerFailoverLatency:
    """Benchmark ProviderManager failover behavior."""

    def _mock_provider(self, name="mock", fail=False):
        from shared.llm.provider import LLMProvider

        provider = MagicMock(spec=LLMProvider)
        provider.name = name
        if fail:
            provider.generate = MagicMock(side_effect=Exception(f"{name} failed"))
            provider.chat = MagicMock(side_effect=Exception(f"{name} failed"))
        else:
            provider.generate = MagicMock(return_value="response")
            provider.chat = MagicMock(return_value="chat_response")
        return provider

    def test_primary_success_latency(self):
        """Successful primary provider call adds minimal overhead."""
        from shared.llm.config import LLMConfig
        from shared.llm.factory import ProviderManager

        config = MagicMock(spec=LLMConfig)
        config.fallback_providers = []
        manager = ProviderManager(config)
        manager._primary_provider = self._mock_provider("primary")
        manager._fallback_providers = []
        manager._initialized = True

        stats = _run_benchmark(lambda: manager.generate("test"), iterations=500)
        assert stats["p95"] < 2, f"primary success p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_failover_to_single_fallback_latency(self):
        """Failover to one fallback adds minimal overhead."""
        from shared.llm.config import LLMConfig
        from shared.llm.factory import ProviderManager

        config = MagicMock(spec=LLMConfig)
        config.fallback_providers = []
        manager = ProviderManager(config)
        manager._primary_provider = self._mock_provider("primary", fail=True)
        manager._fallback_providers = [self._mock_provider("fallback")]
        manager._initialized = True

        stats = _run_benchmark(lambda: manager.generate("test"), iterations=500)
        assert stats["p95"] < 3, f"single failover p95={stats['p95']:.2f}ms exceeds 3ms"

    def test_failover_chain_latency(self):
        """Failover through 5 providers stays bounded."""
        from shared.llm.config import LLMConfig
        from shared.llm.factory import ProviderManager

        config = MagicMock(spec=LLMConfig)
        config.fallback_providers = []
        manager = ProviderManager(config)
        manager._primary_provider = self._mock_provider("primary", fail=True)
        manager._fallback_providers = [
            self._mock_provider(f"fallback-{i}", fail=True) for i in range(4)
        ] + [self._mock_provider("final")]
        manager._initialized = True

        stats = _run_benchmark(lambda: manager.generate("test"), iterations=200)
        assert stats["p95"] < 5, f"5-provider failover p95={stats['p95']:.2f}ms exceeds 5ms"


# ============================================================================
# 5. Encryption Throughput
# ============================================================================


class TestEncryptionThroughput:
    """Benchmark encryption operations."""

    def setup_method(self):
        from cryptography.fernet import Fernet

        from shared.security.encryption import (EncryptionConfig,
                                                EncryptionManager)

        key = Fernet.generate_key().decode()
        config = EncryptionConfig(key=key)
        self.manager = EncryptionManager(config)

    def test_encrypt_short_string_throughput(self):
        """Encrypting short strings is fast."""
        stats = _run_benchmark(
            lambda: self.manager.encrypt("short-api-key-12345"),
            iterations=500,
        )
        assert stats["p95"] < 2, f"encrypt short p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_decrypt_short_string_throughput(self):
        """Decrypting short strings is fast."""
        encrypted = self.manager.encrypt("short-api-key-12345")
        stats = _run_benchmark(
            lambda: self.manager.decrypt(encrypted),
            iterations=500,
        )
        assert stats["p95"] < 2, f"decrypt short p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_encrypt_long_string_throughput(self):
        """Encrypting 10KB strings stays bounded."""
        plaintext = "x" * 10000
        stats = _run_benchmark(
            lambda: self.manager.encrypt(plaintext),
            iterations=200,
        )
        assert stats["p95"] < 5, f"encrypt 10KB p95={stats['p95']:.2f}ms exceeds 5ms"

    def test_encrypt_dict_throughput(self):
        """Dict field encryption with multiple fields is fast."""
        data = {
            "api_key": "secret-key-123",
            "token": "bearer-token-456",
            "endpoint": "https://api.example.com",
            "name": "test service",
        }
        stats = _run_benchmark(
            lambda: self.manager.encrypt_dict(data, ["api_key", "token"]),
            iterations=200,
        )
        assert stats["p95"] < 5, f"dict encrypt p95={stats['p95']:.2f}ms exceeds 5ms"

    def test_key_rotation_decrypt_throughput(self):
        """Decrypting with rotation keys doesn't degrade significantly."""
        from cryptography.fernet import Fernet

        # Encrypt with current key
        encrypted = self.manager.encrypt("rotation-test")

        # Add 3 rotation keys
        for _ in range(3):
            self.manager.add_rotation_key(Fernet.generate_key().decode())

        stats = _run_benchmark(
            lambda: self.manager.decrypt(encrypted),
            iterations=200,
        )
        assert stats["p95"] < 5, f"rotation decrypt p95={stats['p95']:.2f}ms exceeds 5ms"


# ============================================================================
# 6. Permission Check Throughput
# ============================================================================


class TestPermissionCheckThroughput:
    """Benchmark permission checking operations."""

    def test_has_permission_via_role(self):
        """Permission check via role is fast."""
        from shared.security.permissions import Permission, Role, UserContext

        user = UserContext(
            user_id="user-1",
            username="testuser",
            roles=[Role.ENGINEER],
            permissions=set(),
        )
        stats = _run_benchmark(
            lambda: user.has_permission(Permission.ALARM_READ),
            iterations=1000,
        )
        assert stats["p95"] < 1, f"has_permission p95={stats['p95']:.2f}ms exceeds 1ms"

    def test_has_all_permissions_check(self):
        """has_all_permissions with multiple checks is fast."""
        from shared.security.permissions import Permission, Role, UserContext

        user = UserContext(
            user_id="admin-1",
            username="admin",
            roles=[Role.ADMIN],
            permissions=set(),
        )
        all_perms = list(Permission)

        stats = _run_benchmark(
            lambda: user.has_all_permissions(all_perms),
            iterations=500,
        )
        assert stats["p95"] < 2, f"has_all_permissions p95={stats['p95']:.2f}ms exceeds 2ms"

    def test_permission_checker_throughput(self):
        """PermissionChecker.check_permission is fast."""
        from shared.security.permissions import (Permission, PermissionChecker,
                                                 Role, UserContext)

        user = UserContext(
            user_id="user-perf",
            username="perf",
            roles=[Role.SENIOR_ENGINEER],
            permissions=set(),
        )
        checker = PermissionChecker(user_context=user)

        stats = _run_benchmark(
            lambda: checker.check_permission(Permission.ALARM_READ),
            iterations=1000,
        )
        assert stats["p95"] < 1, f"checker.check_permission p95={stats['p95']:.2f}ms exceeds 1ms"

    def test_require_permission_decorator_overhead(self):
        """require_permission decorator adds minimal overhead."""
        from shared.security.permissions import (Permission, Role, UserContext,
                                                 require_permission)

        @require_permission(Permission.ALARM_READ)
        def fast_operation(user_context):
            return 42

        user = UserContext(
            user_id="user-deco",
            username="deco",
            roles=[Role.OPERATOR],
            permissions=set(),
        )

        stats = _run_benchmark(
            lambda: fast_operation(user_context=user),
            iterations=500,
        )
        assert stats["p95"] < 2, f"decorator overhead p95={stats['p95']:.2f}ms exceeds 2ms"


# ============================================================================
# 7. Scalability Tests
# ============================================================================


class TestScalability:
    """Test that performance scales linearly with data size."""

    def test_execution_store_list_scales_linearly(self):
        """List operation time grows roughly linearly with record count."""
        store_sizes = [100, 500, 1000]
        times_by_size = {}

        for size in store_sizes:
            store = _make_store(max_per_user=size + 1, max_per_session=size + 1)
            for i in range(size):
                store.create(_make_summary(f"exec-{i}", user_id=f"user-{i}"))

            stats = _run_benchmark(lambda: store.list(limit=20), iterations=50)
            times_by_size[size] = stats["median"]

        # 10x more records should not cause >20x slowdown
        ratio = times_by_size[1000] / max(times_by_size[100], 0.001)
        assert ratio < 20, f"1000/100 record ratio={ratio:.1f}x, exceeds 20x linear bound"

    def test_notification_broadcast_scales_with_connections(self):
        """Broadcast time scales linearly with connection count."""

        async def measure_broadcast(n_connections: int) -> float:
            pool = MagicMock()
            manager = NotificationManager(pool, max_connections_per_user=n_connections + 1)
            for _ in range(n_connections):
                ws = AsyncMock()
                ws.send_json = AsyncMock()
                await manager.add_connection("user-scale", ws)

            message = {"type": "update", "status": "running"}
            stats = await _run_async_benchmark(
                lambda: manager.broadcast_to_user("user-scale", message),
                iterations=50,
            )
            return stats["median"]

        loop = asyncio.get_event_loop()
        t5 = loop.run_until_complete(measure_broadcast(5))
        t50 = loop.run_until_complete(measure_broadcast(50))

        # 10x more connections should not cause >20x slowdown
        ratio = t50 / max(t5, 0.001)
        assert ratio < 20, f"50/5 connection ratio={ratio:.1f}x, exceeds 20x linear bound"
