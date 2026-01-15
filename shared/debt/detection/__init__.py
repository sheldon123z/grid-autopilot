"""
Technical debt detection modules.

This package provides scanners for detecting various types of technical debt:
- Complexity analysis (cyclomatic complexity, maintainability index)
- Code smell detection (via extended Ruff rules)
- Dependency health (vulnerabilities, outdated packages)
- TODO/FIXME marker scanning
"""

from shared.debt.detection.scanner import DebtScanner

__all__ = ["DebtScanner"]
