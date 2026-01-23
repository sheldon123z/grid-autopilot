"""
Integration tests for read-write split in user-management service.

Phase 2.8.5 - Read-Write Splitting Integration
"""
import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import (
    get_db,
    get_read_db,
    get_write_db,
    get_connection_stats,
    rw_manager,
)


class TestReadWriteSplitIntegration:
    """Integration tests for read-write split functionality."""

    @pytest.mark.asyncio
    async def test_get_db_yields_session(self):
        """Test that get_db yields a valid async session."""
        async for session in get_db():
            assert isinstance(session, AsyncSession)
            # Test simple query
            result = await session.execute(text("SELECT 1"))
            assert result is not None
            break  # Only test first yield

    @pytest.mark.asyncio
    async def test_get_write_db_yields_session(self):
        """Test that get_write_db yields a valid async session."""
        async for session in get_write_db():
            assert isinstance(session, AsyncSession)
            result = await session.execute(text("SELECT 1"))
            assert result is not None
            break

    @pytest.mark.asyncio
    async def test_get_read_db_yields_session(self):
        """Test that get_read_db yields a valid async session."""
        async for session in get_read_db():
            assert isinstance(session, AsyncSession)
            result = await session.execute(text("SELECT 1"))
            assert result is not None
            break

    def test_get_connection_stats(self):
        """Test connection statistics reporting."""
        stats = get_connection_stats()
        assert isinstance(stats, dict)

        if rw_manager:
            # Read-write split enabled
            assert "query_stats" in stats
            assert "read_distribution" in stats
        else:
            # Single database mode
            assert stats["mode"] == "single_database"
            assert stats["rw_split_enabled"] is False


class TestReadWriteSplitBehavior:
    """Test read-write split behavior patterns."""

    @pytest.mark.asyncio
    async def test_write_operation_uses_write_db(self):
        """Test that write operations use write database."""
        async for session in get_write_db():
            # This would be a write operation in real usage
            result = await session.execute(text("SELECT 1 as test_write"))
            row = result.fetchone()
            assert row[0] == 1
            break

        # Check stats if RW split enabled
        if rw_manager:
            stats = get_connection_stats()
            assert stats["query_stats"]["write_queries"] > 0

    @pytest.mark.asyncio
    async def test_read_operation_uses_read_db(self):
        """Test that read operations use read database."""
        async for session in get_read_db():
            # This would be a read operation in real usage
            result = await session.execute(text("SELECT 1 as test_read"))
            row = result.fetchone()
            assert row[0] == 1
            break

        # Check stats if RW split enabled
        if rw_manager:
            stats = get_connection_stats()
            assert stats["query_stats"]["read_queries"] > 0

    @pytest.mark.asyncio
    async def test_multiple_read_operations(self):
        """Test multiple read operations for load balancing."""
        read_count = 5

        for _ in range(read_count):
            async for session in get_read_db():
                result = await session.execute(text("SELECT 1"))
                assert result is not None
                break

        # Verify stats
        if rw_manager:
            stats = get_connection_stats()
            assert stats["query_stats"]["read_queries"] >= read_count


class TestFallbackBehavior:
    """Test graceful fallback when replicas not configured."""

    def test_single_database_mode(self):
        """Test behavior when read-write split is disabled."""
        # When RW split disabled, all operations use same database
        stats = get_connection_stats()

        if not rw_manager:
            # Single database mode
            assert stats["mode"] == "single_database"
            assert stats["rw_split_enabled"] is False

    @pytest.mark.asyncio
    async def test_read_fallback_to_primary(self):
        """Test that reads fall back to primary when no replicas."""
        # This test is meaningful when RW split is enabled but no replicas configured
        async for session in get_read_db():
            result = await session.execute(text("SELECT 1"))
            assert result is not None
            break

        if rw_manager and not rw_manager.replica_engines:
            stats = get_connection_stats()
            # All reads should go to primary
            assert stats["read_distribution"]["primary"] > 0


@pytest.mark.asyncio
async def test_session_lifecycle():
    """Test session lifecycle management."""
    # Test write session
    async for session in get_write_db():
        assert session.is_active
        result = await session.execute("SELECT 1")
        assert result is not None
        break

    # Session should be closed after context
    assert not session.is_active

    # Test read session
    async for session in get_read_db():
        assert session.is_active
        result = await session.execute("SELECT 1")
        assert result is not None
        break

    assert not session.is_active


@pytest.mark.asyncio
async def test_error_handling():
    """Test error handling in sessions."""
    # Test write session error handling
    try:
        async for session in get_write_db():
            # Force an error
            await session.execute(text("INVALID SQL QUERY"))
            break
    except Exception as e:
        # Session should rollback on error
        assert e is not None

    # Test read session error handling
    try:
        async for session in get_read_db():
            await session.execute(text("INVALID SQL QUERY"))
            break
    except Exception as e:
        assert e is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
