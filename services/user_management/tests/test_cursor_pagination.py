"""
Tests for cursor-based pagination.
"""

from datetime import datetime
from uuid import uuid4

import pytest
from utils.cursor import (decode_cursor, decode_cursor_generic, encode_cursor,
                          encode_cursor_generic)


class TestCursorUtilities:
    """Test cursor encoding/decoding functions."""

    def test_encode_decode_cursor(self):
        """Test encoding and decoding datetime cursor."""
        # Create test data
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        # Encode
        cursor = encode_cursor(timestamp, record_id)
        assert isinstance(cursor, str)
        assert len(cursor) > 0

        # Decode
        decoded_timestamp, decoded_id = decode_cursor(cursor)
        assert decoded_timestamp == timestamp
        assert decoded_id == record_id

    def test_encode_decode_cursor_generic_datetime(self):
        """Test generic cursor with datetime value."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        cursor = encode_cursor_generic(timestamp, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == timestamp
        assert decoded_id == record_id

    def test_encode_decode_cursor_generic_string(self):
        """Test generic cursor with string value."""
        value = "test_user_123"
        record_id = uuid4()

        cursor = encode_cursor_generic(value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == value
        assert decoded_id == record_id

    def test_encode_decode_cursor_generic_int(self):
        """Test generic cursor with integer value."""
        value = 42
        record_id = uuid4()

        cursor = encode_cursor_generic(value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == value
        assert decoded_id == record_id

    def test_encode_decode_cursor_generic_float(self):
        """Test generic cursor with float value."""
        value = 3.14159
        record_id = uuid4()

        cursor = encode_cursor_generic(value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert abs(decoded_value - value) < 0.00001
        assert decoded_id == record_id

    def test_decode_invalid_cursor(self):
        """Test decoding invalid cursor raises ValueError."""
        invalid_cursors = [
            "invalid",
            "not-base64-!@#$",
            "dGVzdA==",  # valid base64 but invalid JSON
            "",
        ]

        for invalid_cursor in invalid_cursors:
            with pytest.raises(ValueError, match="Invalid cursor format"):
                decode_cursor(invalid_cursor)

    def test_decode_invalid_cursor_generic(self):
        """Test decoding invalid generic cursor raises ValueError."""
        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor_generic("invalid-cursor")

    def test_cursor_is_url_safe(self):
        """Test that encoded cursors are URL-safe."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        cursor = encode_cursor(timestamp, record_id)

        # URL-safe base64 should not contain +, /, or =
        # (or they should be replaced with -, _, and removed)
        # Actually, urlsafe_b64encode uses - and _ instead of + and /
        # and may still have = padding, which is fine for query params
        assert "+" not in cursor
        assert "/" not in cursor

    def test_cursor_roundtrip_consistency(self):
        """Test that multiple encode/decode cycles are consistent."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        # Encode -> Decode -> Encode -> Decode
        cursor1 = encode_cursor(timestamp, record_id)
        decoded_ts1, decoded_id1 = decode_cursor(cursor1)
        cursor2 = encode_cursor(decoded_ts1, decoded_id1)
        decoded_ts2, decoded_id2 = decode_cursor(cursor2)

        assert cursor1 == cursor2
        assert decoded_ts1 == decoded_ts2
        assert decoded_id1 == decoded_id2


class TestCursorPaginationPerformance:
    """Test cursor pagination performance characteristics."""

    def test_cursor_size_is_reasonable(self):
        """Test that cursor size is reasonable for query params."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        cursor = encode_cursor(timestamp, record_id)

        # Cursor should be compact (< 200 chars for URLs)
        assert len(cursor) < 200
        # Should be > 10 chars to ensure proper encoding
        assert len(cursor) > 10

    def test_cursor_different_for_different_timestamps(self):
        """Test that different timestamps produce different cursors."""
        record_id = uuid4()
        timestamp1 = datetime(2026, 1, 20, 12, 30, 45)
        timestamp2 = datetime(2026, 1, 20, 12, 30, 46)

        cursor1 = encode_cursor(timestamp1, record_id)
        cursor2 = encode_cursor(timestamp2, record_id)

        assert cursor1 != cursor2

    def test_cursor_different_for_different_ids(self):
        """Test that different IDs produce different cursors."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45)
        record_id1 = uuid4()
        record_id2 = uuid4()

        cursor1 = encode_cursor(timestamp, record_id1)
        cursor2 = encode_cursor(timestamp, record_id2)

        assert cursor1 != cursor2


@pytest.mark.asyncio
class TestCursorPaginationIntegration:
    """Integration tests for cursor pagination (require database)."""

    # These tests require database setup and are marked for integration testing
    # They can be run with: pytest -m integration

    pytestmark = pytest.mark.integration

    async def test_cursor_pagination_basic_flow(self, async_session):
        """Test basic cursor pagination flow."""
        # This would test the actual repository method with a real database
        # Skipping implementation as it requires full test setup
        pytest.skip("Integration test - requires database")

    async def test_cursor_pagination_filters(self, async_session):
        """Test cursor pagination with filters."""
        pytest.skip("Integration test - requires database")

    async def test_cursor_pagination_ordering(self, async_session):
        """Test cursor pagination with different ordering."""
        pytest.skip("Integration test - requires database")


class TestCursorPaginationEdgeCases:
    """Test edge cases for cursor pagination."""

    def test_encode_cursor_with_none_values(self):
        """Test encoding with None timestamp raises appropriate error."""
        record_id = uuid4()

        # Should handle None gracefully or raise appropriate error
        with pytest.raises((AttributeError, TypeError)):
            encode_cursor(None, record_id)

    def test_decode_cursor_with_missing_fields(self):
        """Test decoding cursor with missing fields."""
        import base64
        import json

        # Create invalid cursor (missing 'id' field)
        invalid_data = {"t": "2026-01-20T12:30:45"}
        invalid_json = json.dumps(invalid_data)
        invalid_cursor = base64.urlsafe_b64encode(invalid_json.encode()).decode()

        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor(invalid_cursor)

    def test_encode_cursor_with_future_timestamp(self):
        """Test encoding cursor with future timestamp."""
        future_timestamp = datetime(2099, 12, 31, 23, 59, 59)
        record_id = uuid4()

        cursor = encode_cursor(future_timestamp, record_id)
        decoded_ts, decoded_id = decode_cursor(cursor)

        assert decoded_ts == future_timestamp
        assert decoded_id == record_id

    def test_encode_cursor_with_ancient_timestamp(self):
        """Test encoding cursor with very old timestamp."""
        ancient_timestamp = datetime(1970, 1, 1, 0, 0, 0)
        record_id = uuid4()

        cursor = encode_cursor(ancient_timestamp, record_id)
        decoded_ts, decoded_id = decode_cursor(cursor)

        assert decoded_ts == ancient_timestamp
        assert decoded_id == record_id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
