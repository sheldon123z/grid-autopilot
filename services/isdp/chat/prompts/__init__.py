"""
Chat Agent Prompt System

Manages prompt templates for the chat-driven agent system.
"""

from .manager import PromptManager, PromptTemplate, get_prompt_manager
from .templates import (
    EXECUTOR_PROMPT,
    FORMATTER_PROMPT,
    OBSERVER_PROMPT,
    PLANNER_PROMPT,
    PROMPT_META,
    ROUTER_PROMPT,
)

__all__ = [
    "PromptManager",
    "PromptTemplate",
    "get_prompt_manager",
    "PROMPT_META",
    "ROUTER_PROMPT",
    "PLANNER_PROMPT",
    "EXECUTOR_PROMPT",
    "OBSERVER_PROMPT",
    "FORMATTER_PROMPT",
]
