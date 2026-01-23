"""
Prompt Templates for ISDP LLM Engine.

This module provides specialized prompt templates for power grid operations:
- Scheduling prompts for generating dispatch plans
- Ticket prompts for operation ticket generation
- Diagnosis prompts for fault analysis
"""

from .base import PromptCategory, PromptTemplate, PromptVariable
from .diagnosis_prompt import (
    DIAGNOSIS_TEMPLATES,
    get_diagnosis_template,
)
from .scheduling_prompt import (
    SCHEDULING_TEMPLATES,
    get_scheduling_template,
)
from .ticket_prompt import (
    TICKET_TEMPLATES,
    get_ticket_template,
)

__all__ = [
    "PromptTemplate",
    "PromptCategory",
    "PromptVariable",
    "SCHEDULING_TEMPLATES",
    "TICKET_TEMPLATES",
    "DIAGNOSIS_TEMPLATES",
    "get_scheduling_template",
    "get_ticket_template",
    "get_diagnosis_template",
]
