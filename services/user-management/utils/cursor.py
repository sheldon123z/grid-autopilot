"""
Cursor-based pagination utilities.

Provides functions for encoding/decoding cursors for efficient pagination
that performs in constant time regardless of page depth.
"""

import base64
import json
from datetime import datetime
from typing import Any
from uuid import UUID


def encode_cursor(timestamp: datetime, record_id: UUID) -> str:
    """
    Encode cursor as base64 string.

    Args:
        timestamp: Timestamp value (e.g., created_at, updated_at)
        record_id: Record UUID for tie-breaking

    Returns:
        Base64-encoded cursor string

    Example:
        >>> from datetime import datetime
        >>> from uuid import uuid4
        >>> cursor = encode_cursor(datetime.utcnow(), uuid4())
        >>> print(cursor)  # e.g., "eyJ0IjogIjIwMjYtMDEtMjBUMTI6MzQ6NTYuNzg5MDEyIiwgImlkIjogIjEyMzQ1Njc4LTEyMzQtMTIzNC0xMjM0LTEyMzQ1Njc4OTAxMiJ9"
    """
    cursor_data = {
        "t": timestamp.isoformat(),  # ISO format timestamp
        "id": str(record_id),        # UUID as string
    }

    # Serialize to JSON and encode as base64
    cursor_json = json.dumps(cursor_data, separators=(",", ":"))  # Compact JSON
    cursor_bytes = cursor_json.encode("utf-8")
    cursor_base64 = base64.urlsafe_b64encode(cursor_bytes).decode("utf-8")

    return cursor_base64


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    """
    Decode base64 cursor string.

    Args:
        cursor: Base64-encoded cursor string

    Returns:
        Tuple of (timestamp, record_id)

    Raises:
        ValueError: If cursor is invalid or malformed

    Example:
        >>> cursor = "eyJ0IjogIjIwMjYtMDEtMjBUMTI6MzQ6NTYuNzg5MDEyIiwgImlkIjogIjEyMzQ1Njc4LTEyMzQtMTIzNC0xMjM0LTEyMzQ1Njc4OTAxMiJ9"
        >>> timestamp, record_id = decode_cursor(cursor)
        >>> print(timestamp, record_id)
    """
    try:
        # Decode from base64
        cursor_bytes = base64.urlsafe_b64decode(cursor.encode("utf-8"))
        cursor_json = cursor_bytes.decode("utf-8")

        # Parse JSON
        cursor_data = json.loads(cursor_json)

        # Extract timestamp and ID
        timestamp = datetime.fromisoformat(cursor_data["t"])
        record_id = UUID(cursor_data["id"])

        return timestamp, record_id

    except (KeyError, ValueError, json.JSONDecodeError) as e:
        raise ValueError(f"Invalid cursor format: {e}") from e


def encode_cursor_generic(order_value: Any, record_id: UUID) -> str:
    """
    Encode cursor for any order_by value (not just datetime).

    Args:
        order_value: Value to order by (string, int, float, datetime, etc.)
        record_id: Record UUID for tie-breaking

    Returns:
        Base64-encoded cursor string

    Example:
        >>> cursor = encode_cursor_generic("john_doe", uuid4())
        >>> cursor = encode_cursor_generic(42, uuid4())
    """
    # Serialize order_value
    if isinstance(order_value, datetime):
        order_value_str = order_value.isoformat()
        value_type = "datetime"
    elif isinstance(order_value, (int, float)):
        order_value_str = str(order_value)
        value_type = "number"
    elif isinstance(order_value, str):
        order_value_str = order_value
        value_type = "string"
    else:
        order_value_str = str(order_value)
        value_type = "string"

    cursor_data = {
        "v": order_value_str,        # Order value
        "t": value_type,              # Value type
        "id": str(record_id),         # UUID as string
    }

    cursor_json = json.dumps(cursor_data, separators=(",", ":"))
    cursor_bytes = cursor_json.encode("utf-8")
    cursor_base64 = base64.urlsafe_b64encode(cursor_bytes).decode("utf-8")

    return cursor_base64


def decode_cursor_generic(cursor: str) -> tuple[Any, UUID]:
    """
    Decode cursor for any order_by value.

    Args:
        cursor: Base64-encoded cursor string

    Returns:
        Tuple of (order_value, record_id)

    Raises:
        ValueError: If cursor is invalid or malformed
    """
    try:
        # Decode from base64
        cursor_bytes = base64.urlsafe_b64decode(cursor.encode("utf-8"))
        cursor_json = cursor_bytes.decode("utf-8")

        # Parse JSON
        cursor_data = json.loads(cursor_json)

        # Extract and convert value based on type
        order_value_str = cursor_data["v"]
        value_type = cursor_data["t"]
        record_id = UUID(cursor_data["id"])

        # Convert value to appropriate type
        if value_type == "datetime":
            order_value = datetime.fromisoformat(order_value_str)
        elif value_type == "number":
            # Try int first, then float
            try:
                order_value = int(order_value_str)
            except ValueError:
                order_value = float(order_value_str)
        else:  # string or unknown
            order_value = order_value_str

        return order_value, record_id

    except (KeyError, ValueError, json.JSONDecodeError) as e:
        raise ValueError(f"Invalid cursor format: {e}") from e
