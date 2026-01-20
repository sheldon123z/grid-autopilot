"""
Tests for query limit enforcement in BaseRepository.

These tests verify that query limits are properly enforced to prevent
resource exhaustion from unbounded queries.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

from repositories.base_repository import BaseRepository


class Base(DeclarativeBase):
    """Base class for test models."""
    pass


class _TestModel(Base):
    """Test model for repository testing (prefixed with _ to avoid pytest collection)."""
    __tablename__ = "test_models"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    organization_id = Column(Integer)


class TestQueryLimitEnforcement:
    """Test query limit enforcement in BaseRepository."""

    def test_enforce_query_limit_negative(self):
        """Test _enforce_query_limit with negative limit raises ValueError."""
        repo = BaseRepository(_TestModel, Mock())

        with pytest.raises(ValueError, match="must be positive"):
            repo._enforce_query_limit(-10)

    def test_enforce_query_limit_zero(self):
        """Test _enforce_query_limit with zero limit raises ValueError."""
        repo = BaseRepository(_TestModel, Mock())

        with pytest.raises(ValueError, match="must be positive"):
            repo._enforce_query_limit(0)

    def test_enforce_query_limit_valid_small(self):
        """Test _enforce_query_limit with valid small limit."""
        repo = BaseRepository(_TestModel, Mock())

        # Small limits should pass through (assuming fallback MAX of 1000)
        result = repo._enforce_query_limit(100)
        assert result == 100

    def test_enforce_query_limit_caps_at_fallback(self):
        """Test _enforce_query_limit caps at fallback value when config unavailable."""
        repo = BaseRepository(_TestModel, Mock())

        # Very large limit should be capped at fallback (1000)
        result = repo._enforce_query_limit(99999)
        assert result == 1000


@pytest.mark.asyncio
class TestQueryLimitInMethods:
    """Test query limits in repository methods."""

    async def test_paginate_invalid_page_number_zero(self):
        """Test paginate() with page number 0 raises ValueError."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        with pytest.raises(ValueError, match="Page number must be >= 1"):
            await repo.paginate(page=0, size=20)

    async def test_paginate_invalid_page_number_negative(self):
        """Test paginate() with negative page number raises ValueError."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        with pytest.raises(ValueError, match="Page number must be >= 1"):
            await repo.paginate(page=-1, size=20)

    async def test_paginate_invalid_page_size_zero(self):
        """Test paginate() with page size 0 raises ValueError."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        with pytest.raises(ValueError, match="Page size must be positive"):
            await repo.paginate(page=1, size=0)

    async def test_paginate_invalid_page_size_negative(self):
        """Test paginate() with negative page size raises ValueError."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        with pytest.raises(ValueError, match="Page size must be positive"):
            await repo.paginate(page=1, size=-10)

    async def test_get_by_ids_too_many_ids(self):
        """Test get_by_ids() raises error when too many IDs provided."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        # Generate more IDs than fallback limit (1000)
        too_many_ids = list(range(1500))

        with pytest.raises(ValueError, match="exceeds MAX_ROWS_PER_QUERY"):
            await repo.get_by_ids(too_many_ids)

    async def test_get_by_ids_empty_list(self):
        """Test get_by_ids() with empty list doesn't fail validation."""
        mock_session = Mock(spec=AsyncSession)
        repo = BaseRepository(_TestModel, mock_session)

        # Empty list should pass validation (no ValueError about exceeding limits)
        # The actual execution will fail due to mock session, but validation should pass
        try:
            await repo.get_by_ids([])
        except ValueError as e:
            # Should not raise ValueError about exceeding MAX_ROWS_PER_QUERY
            if "exceeds MAX_ROWS_PER_QUERY" in str(e):
                pytest.fail(f"Empty list should not exceed MAX_ROWS_PER_QUERY: {e}")
        except Exception:
            # Other exceptions are expected due to mock session
            pass


class TestQueryLimitEdgeCases:
    """Test edge cases for query limit enforcement."""

    def test_enforce_query_limit_at_fallback_boundary(self):
        """Test _enforce_query_limit at exact fallback boundary (1000)."""
        repo = BaseRepository(_TestModel, Mock())

        # Exactly at fallback max should pass through
        assert repo._enforce_query_limit(1000) == 1000

        # One over fallback max should be capped
        assert repo._enforce_query_limit(1001) == 1000

    def test_enforce_query_limit_context_included(self):
        """Test _enforce_query_limit context parameter is used."""
        repo = BaseRepository(_TestModel, Mock())

        # Context parameter should not raise errors
        result = repo._enforce_query_limit(100, context="test_method")
        assert result == 100


class TestQueryLimitDocumentation:
    """Test that query limit methods have proper documentation."""

    def test_enforce_query_limit_has_docstring(self):
        """Test _enforce_query_limit has docstring."""
        repo = BaseRepository(_TestModel, Mock())

        assert repo._enforce_query_limit.__doc__ is not None
        assert "resource exhaustion" in repo._enforce_query_limit.__doc__.lower()

    def test_get_all_docstring_mentions_limit(self):
        """Test get_all docstring mentions limit cap."""
        assert "MAX_ROWS_PER_QUERY" in BaseRepository.get_all.__doc__

    def test_paginate_docstring_mentions_limit(self):
        """Test paginate docstring mentions page size cap."""
        assert "MAX_PAGE_SIZE" in BaseRepository.paginate.__doc__

    def test_get_by_ids_docstring_mentions_limit(self):
        """Test get_by_ids docstring mentions ID count limit."""
        assert "MAX_ROWS_PER_QUERY" in BaseRepository.get_by_ids.__doc__


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
