"""
Unit tests for cursor-based pagination utilities.
"""

import pytest
from datetime import datetime
from uuid import UUID, uuid4

from utils.cursor import (
    encode_cursor,
    decode_cursor,
    encode_cursor_generic,
    decode_cursor_generic,
)


class TestCursorEncoding:
    """Test cursor encoding/decoding functions."""

    def test_encode_decode_cursor_roundtrip(self):
        """Test that encoding and decoding are reversible."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45)
        record_id = uuid4()

        cursor = encode_cursor(timestamp, record_id)
        decoded_timestamp, decoded_id = decode_cursor(cursor)

        assert decoded_timestamp == timestamp
        assert decoded_id == record_id

    def test_encode_cursor_format(self):
        """Test that encoded cursor is valid base64."""
        timestamp = datetime.utcnow()
        record_id = uuid4()

        cursor = encode_cursor(timestamp, record_id)

        # Should be a string
        assert isinstance(cursor, str)
        # Should be base64 (no invalid characters)
        assert all(c.isalnum() or c in "-_=" for c in cursor)

    def test_decode_cursor_invalid_base64(self):
        """Test that invalid base64 raises ValueError."""
        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor("not-valid-base64!!!")

    def test_decode_cursor_invalid_json(self):
        """Test that invalid JSON raises ValueError."""
        import base64

        invalid_json = "not json".encode("utf-8")
        cursor = base64.urlsafe_b64encode(invalid_json).decode("utf-8")

        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor(cursor)

    def test_decode_cursor_missing_fields(self):
        """Test that missing required fields raises ValueError."""
        import base64
        import json

        # Missing 'id' field
        incomplete_data = {"t": "2026-01-20T12:30:45"}
        cursor_json = json.dumps(incomplete_data)
        cursor = base64.urlsafe_b64encode(cursor_json.encode("utf-8")).decode("utf-8")

        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor(cursor)

    def test_decode_cursor_invalid_uuid(self):
        """Test that invalid UUID raises ValueError."""
        import base64
        import json

        data = {"t": "2026-01-20T12:30:45", "id": "not-a-uuid"}
        cursor_json = json.dumps(data)
        cursor = base64.urlsafe_b64encode(cursor_json.encode("utf-8")).decode("utf-8")

        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor(cursor)

    def test_encode_cursor_with_microseconds(self):
        """Test encoding cursor with microsecond precision."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45, 123456)
        record_id = uuid4()

        cursor = encode_cursor(timestamp, record_id)
        decoded_timestamp, decoded_id = decode_cursor(cursor)

        # Microseconds should be preserved
        assert decoded_timestamp.microsecond == 123456
        assert decoded_timestamp == timestamp


class TestGenericCursorEncoding:
    """Test generic cursor encoding for different data types."""

    def test_encode_decode_datetime(self):
        """Test encoding/decoding datetime values."""
        timestamp = datetime(2026, 1, 20, 12, 30, 45)
        record_id = uuid4()

        cursor = encode_cursor_generic(timestamp, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert isinstance(decoded_value, datetime)
        assert decoded_value == timestamp
        assert decoded_id == record_id

    def test_encode_decode_integer(self):
        """Test encoding/decoding integer values."""
        order_value = 42
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert isinstance(decoded_value, int)
        assert decoded_value == order_value
        assert decoded_id == record_id

    def test_encode_decode_float(self):
        """Test encoding/decoding float values."""
        order_value = 3.14159
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert isinstance(decoded_value, float)
        assert abs(decoded_value - order_value) < 0.0001
        assert decoded_id == record_id

    def test_encode_decode_string(self):
        """Test encoding/decoding string values."""
        order_value = "john_doe"
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert isinstance(decoded_value, str)
        assert decoded_value == order_value
        assert decoded_id == record_id

    def test_encode_decode_special_strings(self):
        """Test encoding/decoding strings with special characters."""
        order_value = "test@example.com"
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == order_value
        assert decoded_id == record_id

    def test_encode_cursor_generic_unknown_type(self):
        """Test encoding unknown types (should convert to string)."""

        class CustomObject:
            def __str__(self):
                return "custom_value"

        order_value = CustomObject()
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        # Unknown types become strings
        assert decoded_value == "custom_value"
        assert decoded_id == record_id

    def test_decode_cursor_generic_invalid(self):
        """Test that invalid generic cursor raises ValueError."""
        with pytest.raises(ValueError, match="Invalid cursor format"):
            decode_cursor_generic("invalid-cursor")

    def test_cursor_consistency(self):
        """Test that multiple encodings of the same values produce the same cursor."""
        timestamp = datetime(2026, 1, 20, 12, 0, 0)
        record_id = UUID("12345678-1234-1234-1234-123456789012")

        cursor1 = encode_cursor(timestamp, record_id)
        cursor2 = encode_cursor(timestamp, record_id)

        assert cursor1 == cursor2

    def test_cursor_uniqueness(self):
        """Test that different values produce different cursors."""
        timestamp1 = datetime(2026, 1, 20, 12, 0, 0)
        timestamp2 = datetime(2026, 1, 20, 12, 0, 1)
        record_id = uuid4()

        cursor1 = encode_cursor(timestamp1, record_id)
        cursor2 = encode_cursor(timestamp2, record_id)

        assert cursor1 != cursor2

    def test_large_integer_encoding(self):
        """Test encoding very large integers."""
        order_value = 9999999999999
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == order_value
        assert decoded_id == record_id

    def test_negative_number_encoding(self):
        """Test encoding negative numbers."""
        order_value = -42
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == order_value
        assert decoded_id == record_id

    def test_empty_string_encoding(self):
        """Test encoding empty string."""
        order_value = ""
        record_id = uuid4()

        cursor = encode_cursor_generic(order_value, record_id)
        decoded_value, decoded_id = decode_cursor_generic(cursor)

        assert decoded_value == ""
        assert decoded_id == record_id
