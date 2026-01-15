"""
Cyclomatic complexity analysis using Radon.

Detects functions and classes with high complexity that may need refactoring.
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


def get_severity_from_grade(grade: str) -> DebtSeverity:
    """Map Radon complexity grade to debt severity."""
    grade_map = {
        "A": DebtSeverity.INFO,  # 1-5: simple
        "B": DebtSeverity.LOW,  # 6-10: slightly complex
        "C": DebtSeverity.MEDIUM,  # 11-20: more complex
        "D": DebtSeverity.HIGH,  # 21-30: complex
        "E": DebtSeverity.HIGH,  # 31-40: high risk
        "F": DebtSeverity.CRITICAL,  # 41+: untestable
    }
    return grade_map.get(grade.upper(), DebtSeverity.MEDIUM)


def get_effort_from_complexity(complexity: int) -> EffortEstimate:
    """Estimate effort based on complexity score."""
    if complexity <= 10:
        return EffortEstimate.XS
    elif complexity <= 20:
        return EffortEstimate.S
    elif complexity <= 30:
        return EffortEstimate.M
    elif complexity <= 50:
        return EffortEstimate.L
    return EffortEstimate.XL


class ComplexityScanner:
    """Scanner for cyclomatic complexity analysis."""

    def __init__(
        self,
        cc_threshold: int = 10,
        mi_threshold: float = 20.0,
    ):
        """
        Initialize complexity scanner.

        Args:
            cc_threshold: Minimum cyclomatic complexity to report (default 10)
            mi_threshold: Maximum maintainability index to report (default 20)
        """
        self.cc_threshold = cc_threshold
        self.mi_threshold = mi_threshold

    def scan_cyclomatic_complexity(
        self,
        paths: list[str],
    ) -> list[DebtItem]:
        """
        Scan for cyclomatic complexity issues using Radon.

        Args:
            paths: List of paths to scan

        Returns:
            List of DebtItem objects for high complexity code
        """
        items = []

        try:
            # Run radon cc with JSON output
            cmd = ["radon", "cc", "-s", "-j", "--min", str(self.cc_threshold)]
            cmd.extend(paths)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0 and not result.stdout:
                return items

            # Parse JSON output
            data = json.loads(result.stdout) if result.stdout else {}

            for file_path, blocks in data.items():
                for block in blocks:
                    complexity = block.get("complexity", 0)
                    if complexity >= self.cc_threshold:
                        item = self._create_complexity_item(file_path, block)
                        items.append(item)

        except FileNotFoundError:
            # Radon not installed
            pass
        except json.JSONDecodeError:
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _create_complexity_item(
        self,
        file_path: str,
        block: dict,
    ) -> DebtItem:
        """Create a DebtItem from a Radon complexity block."""
        complexity = block.get("complexity", 0)
        name = block.get("name", "unknown")
        block_type = block.get("type", "function")
        lineno = block.get("lineno", 1)
        endline = block.get("endline", lineno)
        rank = block.get("rank", "C")

        return DebtItem(
            file_path=file_path,
            line_start=lineno,
            line_end=endline,
            category=DebtCategory.COMPLEXITY,
            severity=get_severity_from_grade(rank),
            title=f"High complexity {block_type}: {name}",
            description=(
                f"{block_type.title()} '{name}' has cyclomatic complexity {complexity} "
                f"(grade {rank}). Consider breaking it into smaller functions."
            ),
            effort_estimate=get_effort_from_complexity(complexity),
            detector="radon",
            rule_id=f"CC-{rank}",
        )

    def scan_maintainability_index(
        self,
        paths: list[str],
    ) -> list[DebtItem]:
        """
        Scan for low maintainability index using Radon.

        Args:
            paths: List of paths to scan

        Returns:
            List of DebtItem objects for low maintainability files
        """
        items = []

        try:
            # Run radon mi with JSON output
            cmd = ["radon", "mi", "-s", "-j"]
            cmd.extend(paths)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0 and not result.stdout:
                return items

            # Parse JSON output
            data = json.loads(result.stdout) if result.stdout else {}

            for file_path, info in data.items():
                mi_score = info.get("mi", 100.0)
                rank = info.get("rank", "A")

                if mi_score <= self.mi_threshold:
                    items.append(
                        self._create_maintainability_item(
                            file_path, mi_score, rank
                        )
                    )

        except FileNotFoundError:
            pass
        except json.JSONDecodeError:
            pass
        except subprocess.TimeoutExpired:
            pass

        return items

    def _create_maintainability_item(
        self,
        file_path: str,
        mi_score: float,
        rank: str,
    ) -> DebtItem:
        """Create a DebtItem for low maintainability."""
        return DebtItem(
            file_path=file_path,
            line_start=1,
            category=DebtCategory.COMPLEXITY,
            severity=get_severity_from_grade(rank),
            title=f"Low maintainability: {Path(file_path).name}",
            description=(
                f"File has maintainability index {mi_score:.1f} (grade {rank}). "
                f"Consider refactoring to improve readability and reduce complexity."
            ),
            effort_estimate=EffortEstimate.L,
            detector="radon",
            rule_id=f"MI-{rank}",
        )

    def scan(self, paths: list[str]) -> list[DebtItem]:
        """
        Run all complexity scans.

        Args:
            paths: List of paths to scan

        Returns:
            Combined list of all complexity-related debt items
        """
        items = []
        items.extend(self.scan_cyclomatic_complexity(paths))
        items.extend(self.scan_maintainability_index(paths))
        return items
