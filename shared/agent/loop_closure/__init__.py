# -*- coding: utf-8 -*-
"""
Loop Closure Mechanisms for Multi-Agent System.

This module provides essential loop closure mechanisms to ensure agent execution
reliability, including:

- TodoList: Task tracking with dependency management
- ResultValidator: Output validation with schema checks
- CycleDetector: Infinite loop prevention
- AgentExecutor: Timeout and retry handling
- AuditLogger: Comprehensive audit trail
- StateCheckpointer: State persistence and recovery

These components work together to prevent runaway agent execution and ensure
task completion with proper validation.
"""

from .todo_list import TodoItem, TodoItemStatus, AgentTodoList
from .validator import ResultValidator, ValidationError
from .cycle_detector import CycleDetector, CycleDetectedError
from .executor import AgentExecutor, CircuitBreaker
from .audit_logger import AuditLogger
from .checkpointer import StateCheckpointer

__all__ = [
    # TodoList
    "TodoItem",
    "TodoItemStatus",
    "AgentTodoList",
    # Validator
    "ResultValidator",
    "ValidationError",
    # Cycle Detection
    "CycleDetector",
    "CycleDetectedError",
    # Executor
    "AgentExecutor",
    "CircuitBreaker",
    # Audit
    "AuditLogger",
    # Checkpointing
    "StateCheckpointer",
]
