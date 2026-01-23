"""
Code smell detection using extended Ruff analysis.

Detects code quality issues beyond basic linting.
"""

import json
import subprocess
from pathlib import Path
from typing import Optional

from shared.debt.models import (
    DebtCategory,
    DebtItem,
    DebtSeverity,
    EffortEstimate,
)


# Ruff rule categories and their mappings to debt severity
RUFF_SEVERITY_MAP = {
    # Error categories - Critical errors
    "E": DebtSeverity.MEDIUM,  # pycodestyle errors (mostly style)
    "W": DebtSeverity.LOW,  # pycodestyle warnings
    "F": DebtSeverity.HIGH,  # pyflakes (actual errors)
    # Quality categories
    "B": DebtSeverity.MEDIUM,  # flake8-bugbear
    "C4": DebtSeverity.LOW,  # flake8-comprehensions
    "C90": DebtSeverity.MEDIUM,  # mccabe complexity
    "UP": DebtSeverity.LOW,  # pyupgrade (style upgrades)
    # Code smell categories
    "SIM": DebtSeverity.LOW,  # flake8-simplify
    "RET": DebtSeverity.LOW,  # flake8-return
    "ARG": DebtSeverity.LOW,  # flake8-unused-arguments
    "PTH": DebtSeverity.LOW,  # flake8-use-pathlib
    "ERA": DebtSeverity.INFO,  # eradicate (commented code)
    # Security categories - only critical security issues are HIGH
    "S1": DebtSeverity.HIGH,  # S1xx: serious security (exec, eval, etc.)
    "S3": DebtSeverity.HIGH,  # S3xx: injection risks
    "S5": DebtSeverity.HIGH,  # S5xx: cryptography issues
    "S6": DebtSeverity.HIGH,  # S6xx: unsafe YAML
    "S": DebtSeverity.MEDIUM,  # other bandit rules
    # Type annotation categories
    "ANN": DebtSeverity.INFO,  # flake8-annotations
    # Style/formatting - low priority
    "COM": DebtSeverity.INFO,  # flake8-commas
    "TID": DebtSeverity.LOW,  # flake8-tidy-imports
    "G": DebtSeverity.LOW,  # flake8-logging-format
    "RUF": DebtSeverity.LOW,  # ruff-specific rules
    "DTZ": DebtSeverity.LOW,  # flake8-datetimez
    "BLE": DebtSeverity.MEDIUM,  # flake8-blind-except
    "PLR": DebtSeverity.LOW,  # pylint refactor
    "PLW": DebtSeverity.MEDIUM,  # pylint warning
    "TRY": DebtSeverity.LOW,  # tryceratops
    "T20": DebtSeverity.LOW,  # flake8-print (debug prints)
    "FBT": DebtSeverity.LOW,  # flake8-boolean-trap
    "FAST": DebtSeverity.LOW,  # FastAPI specific rules
    # Default
    "DEFAULT": DebtSeverity.MEDIUM,
}

# Rules that are safe to auto-fix
AUTO_FIXABLE_PREFIXES = [
    "UP",  # pyupgrade
    "I",  # isort
    "C4",  # comprehensions
    "SIM",  # simplify
    "RET",  # return
    "PTH",  # pathlib
]


def get_severity_for_rule(rule_id: str) -> DebtSeverity:
    """Get severity based on Ruff rule ID."""
    for prefix, severity in RUFF_SEVERITY_MAP.items():
        if rule_id.startswith(prefix):
            return severity
    return RUFF_SEVERITY_MAP["DEFAULT"]


def get_effort_for_rule(rule_id: str) -> EffortEstimate:
    """Estimate effort based on rule type."""
    # Simple formatting/style fixes
    if rule_id.startswith(("UP", "I", "W", "C4")):
        return EffortEstimate.XS
    # More involved refactoring
    if rule_id.startswith(("SIM", "RET", "PTH", "ARG")):
        return EffortEstimate.S
    # Bug fixes and security
    if rule_id.startswith(("B", "S", "F")):
        return EffortEstimate.M
    # Complexity issues
    if rule_id.startswith("C90"):
        return EffortEstimate.L
    return EffortEstimate.S


def is_auto_fixable(rule_id: str) -> bool:
    """Check if a rule violation can be auto-fixed."""
    return any(rule_id.startswith(prefix) for prefix in AUTO_FIXABLE_PREFIXES)


class SmellScanner:
    """Scanner for code smells using extended Ruff rules."""

    def __init__(
        self,
        select_rules: Optional[list[str]] = None,
        ignore_rules: Optional[list[str]] = None,
        per_file_ignores: Optional[dict[str, list[str]]] = None,
    ):
        """
        Initialize code smell scanner.

        Args:
            select_rules: Specific rules to enable (default: ALL)
            ignore_rules: Rules to ignore (default: E501, D)
            per_file_ignores: Rules to ignore for specific file patterns
        """
        self.select_rules = select_rules or ["ALL"]
        self.ignore_rules = ignore_rules or ["E501", "D"]
        # Default per-file ignores: S101 (assert) in tests is expected
        self.per_file_ignores = per_file_ignores or {
            "**/test_*.py": ["S101"],
            "**/tests/**/*.py": ["S101"],
            "tests/**/*.py": ["S101"],
        }

    def scan(self, paths: list[str]) -> list[DebtItem]:
        """
        Scan for code smells using Ruff.

        Args:
            paths: List of paths to scan

        Returns:
            List of DebtItem objects for found code smells
        """
        items = []

        try:
            # Build ruff command
            cmd = ["ruff", "check", "--output-format=json"]

            # Add rule selection
            if self.select_rules:
                cmd.extend(["--select", ",".join(self.select_rules)])
            if self.ignore_rules:
                cmd.extend(["--ignore", ",".join(self.ignore_rules)])

            # Add per-file ignores (e.g., S101 in test files)
            for pattern, rules in self.per_file_ignores.items():
                cmd.extend(["--per-file-ignores", f"{pattern}:{','.join(rules)}"])

            cmd.extend(paths)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )

            # Ruff returns non-zero if issues found
            if result.stdout:
                violations = json.loads(result.stdout)
                for violation in violations:
                    items.append(self._create_smell_item(violation))

        except FileNotFoundError:
            # Ruff not installed
            pass
        except json.JSONDecodeError:
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _create_smell_item(self, violation: dict) -> DebtItem:
        """Create a DebtItem from a Ruff violation."""
        code = violation.get("code", "")
        message = violation.get("message", "")
        filename = violation.get("filename", "")
        location = violation.get("location", {})
        end_location = violation.get("end_location", {})

        line_start = location.get("row", 1)
        line_end = end_location.get("row", line_start)

        # Determine category based on rule type
        if code.startswith("S"):
            category = DebtCategory.SECURITY
        elif code.startswith(("ANN", "TCH")):
            category = DebtCategory.TYPE_SAFETY
        elif code.startswith("ERA"):
            category = DebtCategory.DEAD_CODE
        else:
            category = DebtCategory.CODE_SMELL

        return DebtItem(
            file_path=filename,
            line_start=line_start,
            line_end=line_end if line_end != line_start else None,
            category=category,
            severity=get_severity_for_rule(code),
            title=f"{code}: {message[:50]}{'...' if len(message) > 50 else ''}",
            description=message,
            effort_estimate=get_effort_for_rule(code),
            detector="ruff",
            rule_id=code,
            auto_fixable=is_auto_fixable(code),
        )


class DeadCodeScanner:
    """Scanner for dead/unused code using Vulture."""

    def __init__(self, min_confidence: int = 80):
        """
        Initialize dead code scanner.

        Args:
            min_confidence: Minimum confidence percentage (default: 80)
        """
        self.min_confidence = min_confidence

    def scan(self, paths: list[str]) -> list[DebtItem]:
        """
        Scan for dead code using Vulture.

        Args:
            paths: List of paths to scan

        Returns:
            List of DebtItem objects for found dead code
        """
        items = []

        try:
            cmd = [
                "vulture",
                "--min-confidence",
                str(self.min_confidence),
            ]
            cmd.extend(paths)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )

            # Parse text output (vulture doesn't have JSON output)
            for line in result.stdout.splitlines():
                item = self._parse_vulture_line(line)
                if item:
                    items.append(item)

        except FileNotFoundError:
            # Vulture not installed
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _parse_vulture_line(self, line: str) -> Optional[DebtItem]:
        """Parse a single vulture output line."""
        # Format: filename:line: unused function 'name' (confidence%)
        import re

        pattern = r"^(.+):(\d+): (unused \w+) '([^']+)' \((\d+)% confidence\)$"
        match = re.match(pattern, line.strip())

        if not match:
            return None

        file_path = match.group(1)
        line_num = int(match.group(2))
        issue_type = match.group(3)
        name = match.group(4)
        confidence = int(match.group(5))

        return DebtItem(
            file_path=file_path,
            line_start=line_num,
            category=DebtCategory.DEAD_CODE,
            severity=DebtSeverity.LOW if confidence < 90 else DebtSeverity.MEDIUM,
            title=f"Dead code: {issue_type} '{name}'",
            description=(
                f"Found {issue_type} '{name}' that appears to be unused "
                f"({confidence}% confidence). Consider removing if not needed."
            ),
            effort_estimate=EffortEstimate.XS,
            detector="vulture",
            rule_id=f"DEAD-{confidence}",
            auto_fixable=confidence >= 95,
        )
