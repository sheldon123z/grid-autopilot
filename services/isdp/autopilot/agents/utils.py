"""Shared utilities for autopilot agents.

This module provides common utilities used across all autopilot agents:
- LLM response parsing
- State initialization helpers
- Common node patterns
- Prompt building helpers
"""

import json
import logging
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from shared.agent.core import AgentStatus
from shared.llm import (
    GenerationConfig,
    LLMProvider,
    Message,
    MessageRole,
)

logger = logging.getLogger(__name__)


def extract_json_from_response(content: str) -> Optional[dict[str, Any]]:
    """Extract JSON from LLM response, handling markdown code blocks.

    Args:
        content: Raw LLM response content.

    Returns:
        Parsed JSON dictionary, or None if parsing fails.
    """
    try:
        # Handle markdown code blocks
        if "```json" in content:
            json_start = content.find("```json") + 7
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()
        elif "```" in content:
            json_start = content.find("```") + 3
            json_end = content.find("```", json_start)
            content = content[json_start:json_end].strip()

        return json.loads(content)
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning(f"Failed to parse JSON from LLM response: {e}")
        return None


async def call_llm_for_analysis(
    llm_provider: LLMProvider,
    system_prompt: str,
    user_message: str,
    temperature: float = 0.3,
    max_tokens: int = 2000,
) -> tuple[str, Optional[dict[str, Any]]]:
    """Call LLM and parse JSON response.

    Args:
        llm_provider: The LLM provider instance.
        system_prompt: System prompt for the LLM.
        user_message: User message/query.
        temperature: Generation temperature.
        max_tokens: Maximum tokens to generate.

    Returns:
        Tuple of (raw_content, parsed_json). parsed_json may be None.
    """
    messages = [
        Message(role=MessageRole.SYSTEM, content=system_prompt),
        Message(role=MessageRole.USER, content=user_message),
    ]

    config = GenerationConfig(
        temperature=temperature,
        max_tokens=max_tokens,
    )

    response = await llm_provider.achat(messages, config)
    parsed = extract_json_from_response(response.content)

    return response.content, parsed


def create_base_state(
    max_iterations: int = 20,
    context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Create common base state fields for all agents.

    Args:
        max_iterations: Maximum graph iterations.
        context: Optional additional context.

    Returns:
        Dictionary with base state fields.
    """
    now = datetime.now().isoformat()

    return {
        "id": str(uuid4()),
        "messages": [],
        "status": AgentStatus.IDLE,
        "iteration": 0,
        "max_iterations": max_iterations,
        "errors": [],
        "context": context or {},
        "created_at": now,
        "updated_at": now,
    }


def format_context_for_prompt(
    context: dict[str, Any],
    max_chars: int = 2000,
) -> str:
    """Format context dictionary for inclusion in LLM prompt.

    Args:
        context: Context dictionary to format.
        max_chars: Maximum characters to include.

    Returns:
        Formatted JSON string, truncated if needed.
    """
    formatted = json.dumps(context, indent=2, default=str)
    if len(formatted) > max_chars:
        formatted = formatted[:max_chars] + "\n... (truncated)"
    return formatted


def build_completion_node():
    """Create a standard completion node handler.

    Returns:
        Async function for handling graph completion.
    """

    async def completed_node(state: dict[str, Any]) -> dict[str, Any]:
        """Handle completion of the process."""
        logger.info(f"Process completed for {state.get('id', 'unknown')}")
        return {
            "status": AgentStatus.COMPLETED,
            "updated_at": datetime.now().isoformat(),
        }

    return completed_node


def build_failure_node():
    """Create a standard failure node handler.

    Returns:
        Async function for handling graph failure.
    """

    async def failed_node(state: dict[str, Any]) -> dict[str, Any]:
        """Handle failure of the process."""
        errors = state.get("errors", [])
        logger.error(f"Process failed: {errors}")
        return {
            "status": AgentStatus.FAILED,
            "updated_at": datetime.now().isoformat(),
        }

    return failed_node


def increment_iteration(state: dict[str, Any]) -> dict[str, Any]:
    """Return state update to increment iteration counter.

    Args:
        state: Current state.

    Returns:
        Dictionary with incremented iteration.
    """
    return {"iteration": state.get("iteration", 0) + 1}


__all__ = [
    "extract_json_from_response",
    "call_llm_for_analysis",
    "create_base_state",
    "format_context_for_prompt",
    "build_completion_node",
    "build_failure_node",
    "increment_iteration",
]
