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

from .audit_logger import AuditLogger
from .checkpointer import StateCheckpointer
from .cycle_detector import CycleDetectedError, CycleDetector
from .executor import AgentExecutor, CircuitBreaker
from .todo_list import AgentTodoList, TodoItem, TodoItemStatus
from .validator import ResultValidator, ValidationError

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
