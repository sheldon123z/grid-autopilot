"""
Chat Agent Prompt System

Manages prompt templates for the chat-driven agent system.
"""

from services.isdp.chat.prompts.manager import PromptManager, get_prompt_manager
from services.isdp.chat.prompts.templates import (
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
