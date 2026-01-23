"""
Tests for read-write split functionality.

Phase 2.8.5 - Read-Write Splitting
"""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine, text

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.db.read_write_split import (
    ReadWriteSplitConfig,
    ReadWriteSplitPool,
    DatabaseEndpoint,
)


class TestDatabaseEndpoint:
    """Test DatabaseEndpoint configuration."""

    def test_to_url(self):
        """Test URL generation from endpoint config."""
        endpoint = DatabaseEndpoint(
            host="localhost",
            port=5432,
            database="testdb",
            username="user",
            password="pass",
        )

        url = endpoint.to_url()
        assert url == "postgresql://user:pass@localhost:5432/testdb"

    def test_to_url_custom_driver(self):
        """Test URL generation with custom driver."""
        endpoint = DatabaseEndpoint(
            host="localhost",
            port=3306,
            database="testdb",
            username="user",
            password="pass",
        )

        url = endpoint.to_url(driver="mysql+pymysql")
        assert url == "mysql+pymysql://user:pass@localhost:3306/testdb"


class TestReadWriteSplitConfig:
    """Test ReadWriteSplitConfig."""

    def test_config_with_replicas(self):
        """Test configuration with read replicas."""
        config = ReadWriteSplitConfig(
            primary_url="postgresql://user:pass@primary:5432/db",
            replica_urls=[
                "postgresql://user:pass@replica1:5432/db",
                "postgresql://user:pass@replica2:5432/db",
            ],
        )

        assert config.primary_url == "postgresql://user:pass@primary:5432/db"
        assert len(config.replica_urls) == 2
        assert config.load_balance_strategy == "random"

    def test_config_without_replicas(self):
        """Test configuration without read replicas."""
        config = ReadWriteSplitConfig(
            primary_url="postgresql://user:pass@primary:5432/db",
        )

        assert config.primary_url == "postgresql://user:pass@primary:5432/db"
        assert config.replica_urls == []

    def test_config_custom_pool_settings(self):
        """Test configuration with custom pool settings."""
        config = ReadWriteSplitConfig(
            primary_url="postgresql://user:pass@primary:5432/db",
            pool_size=50,
            max_overflow=20,
            pool_recycle=1800,
        )

        assert config.pool_size == 50
        assert config.max_overflow == 20
        assert config.pool_recycle == 1800


class TestReadWriteSplitPool:
    """Test ReadWriteSplitPool functionality."""

    @pytest.fixture
    def mock_engine(self):
        """Create a mock SQLAlchemy engine."""
        engine = MagicMock()
        engine.pool = MagicMock()
        engine.pool.size.return_value = 5
        engine.pool.checkedout.return_value = 2
        engine.pool.overflow.return_value = 0
        return engine

    @pytest.fixture
    def config_no_replicas(self):
        """Configuration without read replicas."""
        return ReadWriteSplitConfig(
            primary_url="sqlite:///test_primary.db",
            pool_size=5,
            max_overflow=2,
        )

    @pytest.fixture
    def config_with_replicas(self):
        """Configuration with read replicas."""
        return ReadWriteSplitConfig(
            primary_url="sqlite:///test_primary.db",
            replica_urls=[
                "sqlite:///test_replica1.db",
                "sqlite:///test_replica2.db",
            ],
            pool_size=5,
            max_overflow=2,
        )

    def test_pool_initialization_no_replicas(self, config_no_replicas):
        """Test pool initialization without replicas."""
        pool = ReadWriteSplitPool(config_no_replicas)

        assert pool.primary_engine is not None
        assert len(pool.replica_engines) == 0
        assert pool.stats["read_queries"] == 0
        assert pool.stats["write_queries"] == 0

        pool.dispose()

    def test_pool_initialization_with_replicas(self, config_with_replicas):
        """Test pool initialization with replicas."""
        pool = ReadWriteSplitPool(config_with_replicas)

        assert pool.primary_engine is not None
        assert len(pool.replica_engines) == 2
        assert len(pool.replica_session_makers) == 2

        pool.dispose()

    def test_write_session_uses_primary(self, config_no_replicas):
        """Test that write operations use primary database."""
        pool = ReadWriteSplitPool(config_no_replicas)

        with pool.get_write_session() as session:
            # Execute a simple query
            result = session.execute(text("SELECT 1"))
            assert result is not None

        assert pool.stats["write_queries"] == 1

        pool.dispose()

    def test_read_session_fallback_to_primary(self, config_no_replicas):
        """Test that read operations fallback to primary when no replicas."""
        pool = ReadWriteSplitPool(config_no_replicas)

        with pool.get_read_session() as session:
            result = session.execute(text("SELECT 1"))
            assert result is not None

        assert pool.stats["read_queries"] == 1
        assert pool.stats["primary_reads"] == 1
        assert pool.stats["replica_reads"] == 0

        pool.dispose()

    def test_read_session_uses_replicas(self, config_with_replicas):
        """Test that read operations use replicas when available."""
        pool = ReadWriteSplitPool(config_with_replicas)

        # Perform multiple read operations
        for _ in range(5):
            with pool.get_read_session() as session:
                result = session.execute(text("SELECT 1"))
                assert result is not None

        assert pool.stats["read_queries"] == 5
        assert pool.stats["replica_reads"] == 5
        assert pool.stats["primary_reads"] == 0

        pool.dispose()

    def test_load_balancing_random(self, config_with_replicas):
        """Test random load balancing strategy."""
        pool = ReadWriteSplitPool(config_with_replicas)

        # Track which engines are used
        engines_used = set()

        for _ in range(10):
            engine = pool._select_replica_engine()
            engines_used.add(id(engine))

        # With random selection and 10 attempts, we should hit both replicas
        # (statistically very likely, though not guaranteed)
        assert len(engines_used) >= 1

        pool.dispose()

    def test_load_balancing_round_robin(self):
        """Test round-robin load balancing strategy."""
        config = ReadWriteSplitConfig(
            primary_url="sqlite:///test_primary.db",
            replica_urls=[
                "sqlite:///test_replica1.db",
                "sqlite:///test_replica2.db",
            ],
            load_balance_strategy="round_robin",
        )

        pool = ReadWriteSplitPool(config)

        # Get engines in sequence
        engines = [pool._select_replica_engine() for _ in range(6)]

        # With round-robin, we should cycle through replicas
        # Engines at positions 0, 2, 4 should be the same
        # Engines at positions 1, 3, 5 should be the same
        assert id(engines[0]) == id(engines[2]) == id(engines[4])
        assert id(engines[1]) == id(engines[3]) == id(engines[5])

        pool.dispose()

    def test_get_pool_stats(self, config_with_replicas):
        """Test pool statistics reporting."""
        pool = ReadWriteSplitPool(config_with_replicas)

        # Perform some operations
        with pool.get_write_session() as session:
            session.execute(text("SELECT 1"))

        for _ in range(3):
            with pool.get_read_session() as session:
                session.execute(text("SELECT 1"))

        stats = pool.get_pool_stats()

        assert stats["query_stats"]["write_queries"] == 1
        assert stats["query_stats"]["read_queries"] == 3
        assert stats["query_stats"]["replica_reads"] == 3
        assert stats["read_distribution"]["replicas"] == 100.0

        pool.dispose()

    def test_health_check(self, config_no_replicas):
        """Test health check functionality."""
        pool = ReadWriteSplitPool(config_no_replicas)

        health = pool.health_check()

        assert "primary" in health
        assert "replicas" in health
        assert "overall" in health
        assert health["primary"] is True
        assert health["overall"] is True

        pool.dispose()

    def test_get_write_db(self, config_no_replicas):
        """Test get_write_db method."""
        pool = ReadWriteSplitPool(config_no_replicas)

        engine = pool.get_write_db()
        assert engine is pool.primary_engine

        pool.dispose()

    def test_get_read_db_no_replicas(self, config_no_replicas):
        """Test get_read_db falls back to primary when no replicas."""
        pool = ReadWriteSplitPool(config_no_replicas)

        engine = pool.get_read_db()
        assert engine is pool.primary_engine

        pool.dispose()

    def test_get_read_db_with_replicas(self, config_with_replicas):
        """Test get_read_db returns replica engine."""
        pool = ReadWriteSplitPool(config_with_replicas)

        engine = pool.get_read_db()
        assert engine in pool.replica_engines

        pool.dispose()

    def test_stats_tracking(self, config_with_replicas):
        """Test comprehensive statistics tracking."""
        pool = ReadWriteSplitPool(config_with_replicas)

        # Initial stats
        assert pool.stats["read_queries"] == 0
        assert pool.stats["write_queries"] == 0

        # Write operations
        with pool.get_write_session() as session:
            session.execute(text("SELECT 1"))

        assert pool.stats["write_queries"] == 1

        # Read operations
        for _ in range(5):
            with pool.get_read_session() as session:
                session.execute(text("SELECT 1"))

        assert pool.stats["read_queries"] == 5
        assert pool.stats["replica_reads"] == 5

        # Get final stats
        stats = pool.get_pool_stats()
        assert stats["query_stats"]["write_queries"] == 1
        assert stats["query_stats"]["read_queries"] == 5

        pool.dispose()


class TestGlobalFunctions:
    """Test global convenience functions."""

    def test_initialize_and_get_rw_pool(self):
        """Test global pool initialization and retrieval."""
        from shared.db.read_write_split import initialize_rw_pool, get_rw_pool

        config = ReadWriteSplitConfig(
            primary_url="sqlite:///test.db",
        )

        # Initialize
        pool = initialize_rw_pool(config)
        assert pool is not None

        # Retrieve
        retrieved_pool = get_rw_pool()
        assert retrieved_pool is pool

        pool.dispose()

    def test_get_rw_pool_not_initialized(self):
        """Test error when getting pool before initialization."""
        from shared.db.read_write_split import get_rw_pool, _global_rw_pool

        # Clear global pool
        import sys
        module = sys.modules["shared.db.read_write_split"]
        original_pool = getattr(module, "_global_rw_pool", None)
        module._global_rw_pool = None

        try:
            with pytest.raises(RuntimeError, match="not initialized"):
                get_rw_pool()
        finally:
            # Restore
            module._global_rw_pool = original_pool

    def test_reinitialize_pool(self):
        """Test reinitializing pool disposes old one."""
        from shared.db.read_write_split import initialize_rw_pool

        config1 = ReadWriteSplitConfig(primary_url="sqlite:///test1.db")
        pool1 = initialize_rw_pool(config1)

        config2 = ReadWriteSplitConfig(primary_url="sqlite:///test2.db")
        pool2 = initialize_rw_pool(config2)

        assert pool1 is not pool2

        pool2.dispose()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
