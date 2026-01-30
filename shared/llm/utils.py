"""
LLM Utility Functions.

This module provides common utilities for working with LLM responses,
including JSON extraction from various formats.
"""

import json
import logging
import re
from typing import Any, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def extract_json_from_response(content: str) -> Optional[dict[str, Any]]:
    """Extract JSON from an LLM response that may contain markdown code blocks.

    This function handles various formats:
    - Pure JSON
    - JSON wrapped in ```json ... ``` blocks
    - JSON wrapped in ``` ... ``` blocks
    - JSON embedded in natural language

    Args:
        content: The raw LLM response content.

    Returns:
        Parsed JSON as a dictionary, or None if parsing fails.

    Example:
        >>> response = '''Here is the result:
        ... ```json
        ... {"name": "test", "value": 42}
        ... ```'''
        >>> extract_json_from_response(response)
        {'name': 'test', 'value': 42}
    """
    if not content:
        return None

    # Try extracting from markdown code blocks first
    json_str = _extract_from_code_block(content)

    # If no code block, try the whole content
    if json_str is None:
        json_str = content.strip()

    # Try to parse
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object/array in the content
    json_str = _find_json_in_text(content)
    if json_str:
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

    logger.warning("Failed to extract JSON from response")
    return None


def _extract_from_code_block(content: str) -> Optional[str]:
    """Extract content from markdown code blocks.

    Args:
        content: Text potentially containing code blocks.

    Returns:
        Extracted content or None if no code block found.
    """
    # Try ```json first
    if "```json" in content:
        json_start = content.find("```json") + 7
        json_end = content.find("```", json_start)
        if json_end > json_start:
            return content[json_start:json_end].strip()

    # Try generic ``` blocks
    if "```" in content:
        json_start = content.find("```") + 3
        # Skip language identifier if present (e.g., ```python)
        newline_pos = content.find("\n", json_start)
        if newline_pos != -1 and newline_pos < json_start + 20:
            json_start = newline_pos + 1
        json_end = content.find("```", json_start)
        if json_end > json_start:
            return content[json_start:json_end].strip()

    return None


def _find_json_in_text(content: str) -> Optional[str]:
    """Find JSON object or array embedded in text.

    Args:
        content: Text potentially containing JSON.

    Returns:
        Found JSON string or None.
    """
    # Find opening brace/bracket
    obj_start = content.find("{")
    arr_start = content.find("[")

    if obj_start == -1 and arr_start == -1:
        return None

    # Determine which starts first
    if obj_start == -1:
        start = arr_start
        open_char, close_char = "[", "]"
    elif arr_start == -1:
        start = obj_start
        open_char, close_char = "{", "}"
    else:
        if obj_start < arr_start:
            start = obj_start
            open_char, close_char = "{", "}"
        else:
            start = arr_start
            open_char, close_char = "[", "]"

    # Find matching closing bracket
    depth = 0
    in_string = False
    escape_next = False

    for i, char in enumerate(content[start:], start):
        if escape_next:
            escape_next = False
            continue

        if char == "\\":
            escape_next = True
            continue

        if char == '"':
            in_string = not in_string
            continue

        if in_string:
            continue

        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return content[start : i + 1]

    return None


def safe_json_loads(content: str, default: T = None) -> T | dict[str, Any]:
    """Safely parse JSON with a default value on failure.

    Args:
        content: JSON string to parse.
        default: Default value to return on parse failure.

    Returns:
        Parsed JSON or default value.
    """
    try:
        return json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return default


def truncate_for_llm(text: str, max_chars: int = 4000, suffix: str = "...") -> str:
    """Truncate text for LLM input while preserving meaning.

    Args:
        text: Text to truncate.
        max_chars: Maximum characters to keep.
        suffix: Suffix to add when truncated.

    Returns:
        Truncated text.
    """
    if len(text) <= max_chars:
        return text

    return text[: max_chars - len(suffix)] + suffix


def format_context_for_llm(context: dict[str, Any], max_chars: int = 4000) -> str:
    """Format a context dictionary for LLM consumption.

    Args:
        context: Context dictionary to format.
        max_chars: Maximum characters for the output.

    Returns:
        Formatted JSON string, truncated if necessary.
    """
    try:
        formatted = json.dumps(context, indent=2, default=str)
        return truncate_for_llm(formatted, max_chars)
    except (TypeError, ValueError):
        return str(context)[:max_chars]
