"""
Technical Debt Detection and Management Module.

This module provides automated detection, tracking, and analysis of technical debt
across the Grid AutoPilot codebase.

Components:
- models: Data models for debt items and snapshots
- detection: Scanners for complexity, code smells, dependencies, TODOs
- registry: Storage and retrieval of debt data
- metrics: Prometheus metrics for debt tracking
- reporter: Report generation in various formats
- llm_analyzer: LLM-powered analysis and fix suggestions
"""

from shared.debt.models import (DebtCategory, DebtItem, DebtSeverity,
                                DebtSnapshot, EffortEstimate)

__all__ = [
    "DebtCategory",
    "DebtSeverity",
    "EffortEstimate",
    "DebtItem",
    "DebtSnapshot",
]
