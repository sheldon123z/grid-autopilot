"""
Chat Agent Prompt System

Manages prompt templates for the chat-driven agent system.
"""

from .prompts.manager import PromptManager, get_prompt_manager
from .prompts.templates import (
    ROUTER_PROMPT,
    PLANNER_PROMPT,
    EXECUTOR_PROMPT,
    OBSERVER_PROMPT,
    FORMATTER_PROMPT,
)

__all__ = [
    "PromptManager",
    "get_prompt_manager",
    "ROUTER_PROMPT",
    "PLANNER_PROMPT",
    "EXECUTOR_PROMPT",
    "OBSERVER_PROMPT",
    "FORMATTER_PROMPT",
]
