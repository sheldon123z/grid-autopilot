"""
Performance benchmarks for database operations.

Measures execution record creation/query and message pagination
overhead using mocked asyncpg pool to isolate repository logic.
"""

import asyncio
import time
import uuid
from datetime import UTC, datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Mock asyncpg infrastructure
# ---------------------------------------------------------------------------


def _make_mock_pool(fetchrow_result=None, fetch_result=None, fetchval_result=0):
    """Create a mock asyncpg pool that returns pre-built results."""
    conn = AsyncMock()
    conn.fetchrow = AsyncMock(
        return_value=fetchrow_result
        or {
            "id": uuid.uuid4(),
            "session_id": uuid.uuid4(),
            "user_id": uuid.uuid4(),
            "status": "running",
            "title": "Test execution",
            "source": "chat-agent",
            "progress": 0,
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        }
    )
    conn.fetch = AsyncMock(return_value=fetch_result or [])
    conn.fetchval = AsyncMock(return_value=fetchval_result)
    conn.execute = AsyncMock()

    pool = AsyncMock()
    pool.acquire = MagicMock()

    # Make acquire work as async context manager
    ctx = AsyncMock()
    ctx.__aenter__ = AsyncMock(return_value=conn)
    ctx.__aexit__ = AsyncMock(return_value=False)
    pool.acquire.return_value = ctx

    return pool, conn


# ===========================================================================
# ExecutionRepository benchmarks
# ===========================================================================


class TestExecutionRepositoryBenchmarks:
    """Benchmark execution record create/query overhead."""

    @pytest.fixture
    def repo_and_pool(self):
        from chat.repositories.execution_repository import ExecutionRepository

        pool, conn = _make_mock_pool(fetchval_result=0)
        repo = ExecutionRepository(pool)
        return repo, pool, conn

    @pytest.mark.asyncio
    async def test_create_execution_latency(self, repo_and_pool):
        """Measure overhead of create_execution (excluding DB I/O)."""
        repo, _, _ = repo_and_pool
        session_id = uuid.uuid4()
        user_id = uuid.uuid4()

        iterations = 1000
        start = time.perf_counter()
        for _ in range(iterations):
            await repo.create_execution(
                session_id=session_id,
                user_id=user_id,
                title="Benchmark task",
            )
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        # Repository overhead (sans DB) should be < 1ms
        assert per_call < 1.0, f"create_execution overhead {per_call:.3f}ms > 1ms target"

    def test_create_execution_with_benchmark(self, repo_and_pool, benchmark):
        """pytest-benchmark: create_execution."""
        repo, _, _ = repo_and_pool
        session_id = uuid.uuid4()
        user_id = uuid.uuid4()

        benchmark(
            lambda: asyncio.run(
                repo.create_execution(
                    session_id=session_id,
                    user_id=user_id,
                    title="Benchmark",
                )
            )
        )

    @pytest.mark.asyncio
    async def test_get_execution_latency(self, repo_and_pool):
        """Measure get_execution (single record) overhead."""
        repo, _, conn = repo_and_pool
        execution_id = uuid.uuid4()

        iterations = 2000
        start = time.perf_counter()
        for _ in range(iterations):
            await repo._pool.acquire().__aenter__()
            await conn.fetchrow("SELECT * FROM executions WHERE id = $1", execution_id)
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 0.5, f"Mock fetchrow overhead {per_call:.3f}ms > 0.5ms"


# ===========================================================================
# MessageRepository benchmarks
# ===========================================================================


class TestMessageRepositoryBenchmarks:
    """Benchmark message CRUD and pagination overhead."""

    @pytest.fixture
    def repo_and_pool(self):
        from chat.repositories.message_repository import MessageRepository

        pool, conn = _make_mock_pool(
            fetch_result=[
                {
                    "id": str(uuid.uuid4()),
                    "session_id": "session-1",
                    "role": "user",
                    "content": f"Message {i}",
                    "tokens_used": 50,
                    "created_at": datetime.now(UTC),
                }
                for i in range(20)
            ],
            fetchval_result=100,
        )
        repo = MessageRepository(pool)
        return repo, pool, conn

    @pytest.mark.asyncio
    async def test_create_message_latency(self, repo_and_pool):
        """Measure create_message overhead."""
        repo, _, _ = repo_and_pool

        iterations = 1000
        start = time.perf_counter()
        for _ in range(iterations):
            await repo.create_message(
                session_id="session-bench",
                role="user",
                content="Benchmark test message content",
                tokens_used=42,
            )
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 1.0, f"create_message overhead {per_call:.3f}ms > 1ms"

    @pytest.mark.asyncio
    async def test_get_messages_pagination_latency(self, repo_and_pool):
        """Measure paginated message query overhead."""
        repo, _, _ = repo_and_pool

        iterations = 1000
        start = time.perf_counter()
        for _ in range(iterations):
            await repo.get_messages(
                session_id="session-bench",
                limit=20,
                offset=0,
            )
        elapsed_ms = (time.perf_counter() - start) * 1000
        per_call = elapsed_ms / iterations

        assert per_call < 1.0, f"get_messages overhead {per_call:.3f}ms > 1ms"

    def test_message_create_with_benchmark(self, repo_and_pool, benchmark):
        """pytest-benchmark: create_message."""
        repo, _, _ = repo_and_pool

        benchmark(
            lambda: asyncio.run(
                repo.create_message(
                    session_id="session-bench",
                    role="user",
                    content="Benchmark message",
                )
            )
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--benchmark-enable"])
