"""
Ticket templates for the ISDP Ticket Generation Service.

This module provides template classes for different types of power grid
operation tickets according to Chinese power system documentation standards.
"""

from .base import BaseTemplate, TemplateSection, TemplateField
from .operation_ticket import OperationTicketTemplate
from .work_ticket import WorkTicketTemplate
from .switching_order import SwitchingOrderTemplate

__all__ = [
    "BaseTemplate",
    "TemplateSection",
    "TemplateField",
    "OperationTicketTemplate",
    "WorkTicketTemplate",
    "SwitchingOrderTemplate",
]
