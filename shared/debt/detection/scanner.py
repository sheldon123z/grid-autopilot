"""
Unified technical debt scanner.

Orchestrates all detection modules to produce a comprehensive debt snapshot.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional
import subprocess

from shared.debt.models import DebtItem, DebtSnapshot
from shared.debt.detection.complexity import ComplexityScanner
from shared.debt.detection.dependency import DependencyScanner
from shared.debt.detection.smell import DeadCodeScanner, SmellScanner
from shared.debt.detection.todo import TodoScanner


def get_git_commit_sha() -> str:
    """Get current git commit SHA."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()[:40]
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return "unknown"


def get_git_branch() -> str:
    """Get current git branch name."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return "unknown"


class DebtScanner:
    """
    Unified scanner that orchestrates all debt detection modules.

    Example usage:
        scanner = DebtScanner()
        snapshot = scanner.scan(["services/", "shared/"])
        print(f"Found {snapshot.total_items} debt items")
    """

    def __init__(
        self,
        # Complexity settings
        cc_threshold: int = 10,
        mi_threshold: float = 20.0,
        # Smell settings
        select_rules: Optional[list[str]] = None,
        ignore_rules: Optional[list[str]] = None,
        # Dependency settings
        check_outdated: bool = True,
        # TODO settings
        include_notes: bool = False,
        # Dead code settings
        min_confidence: int = 80,
        # Scanner selection
        enable_complexity: bool = True,
        enable_smells: bool = True,
        enable_dependencies: bool = True,
        enable_todos: bool = True,
        enable_dead_code: bool = True,
    ):
        """
        Initialize the unified debt scanner.

        Args:
            cc_threshold: Cyclomatic complexity threshold
            mi_threshold: Maintainability index threshold
            select_rules: Ruff rules to select
            ignore_rules: Ruff rules to ignore
            check_outdated: Whether to check for outdated dependencies
            include_notes: Whether to include NOTE markers in TODO scan
            min_confidence: Vulture minimum confidence for dead code
            enable_*: Flags to enable/disable specific scanners
        """
        self.scanners = {}

        if enable_complexity:
            self.scanners["complexity"] = ComplexityScanner(
                cc_threshold=cc_threshold,
                mi_threshold=mi_threshold,
            )

        if enable_smells:
            self.scanners["smells"] = SmellScanner(
                select_rules=select_rules,
                ignore_rules=ignore_rules,
            )

        if enable_dependencies:
            self.scanners["dependencies"] = DependencyScanner(
                check_outdated=check_outdated,
            )

        if enable_todos:
            self.scanners["todos"] = TodoScanner(
                include_notes=include_notes,
            )

        if enable_dead_code:
            self.scanners["dead_code"] = DeadCodeScanner(
                min_confidence=min_confidence,
            )

    def scan(
        self,
        paths: list[str],
        previous_snapshot: Optional[DebtSnapshot] = None,
    ) -> DebtSnapshot:
        """
        Run all enabled scanners and produce a debt snapshot.

        Args:
            paths: List of paths to scan
            previous_snapshot: Optional previous snapshot for trend calculation

        Returns:
            DebtSnapshot containing all found debt items
        """
        all_items: list[DebtItem] = []

        # Run each scanner
        for name, scanner in self.scanners.items():
            try:
                items = scanner.scan(paths)
                all_items.extend(items)
            except Exception as e:
                # Log but don't fail the entire scan
                print(f"Warning: Scanner '{name}' failed: {e}")

        # Calculate priority scores
        for item in all_items:
            item.priority_score = self._calculate_priority(item)

        # Sort by priority (highest first)
        all_items.sort(key=lambda x: x.priority_score, reverse=True)

        # Create snapshot
        snapshot = DebtSnapshot(
            commit_sha=get_git_commit_sha(),
            branch=get_git_branch(),
            items=all_items,
        )

        # Calculate statistics
        snapshot.calculate_statistics()

        # Calculate trend if previous snapshot provided
        if previous_snapshot:
            self._calculate_trend(snapshot, previous_snapshot)

        return snapshot

    def _calculate_priority(self, item: DebtItem) -> float:
        """
        Calculate priority score for a debt item.

        Score ranges from 0-100, with higher scores indicating higher priority.
        """
        from shared.debt.models import DebtCategory, DebtSeverity

        # Severity weight (40%)
        severity_scores = {
            DebtSeverity.CRITICAL: 40,
            DebtSeverity.HIGH: 30,
            DebtSeverity.MEDIUM: 20,
            DebtSeverity.LOW: 10,
            DebtSeverity.INFO: 5,
        }
        severity_score = severity_scores.get(item.severity, 15)

        # Age weight (20%) - older = higher priority
        days_old = (datetime.now() - item.first_detected).days
        age_score = min(20, days_old / 30 * 20)

        # Frequency weight (15%) - detected more = higher priority
        frequency_score = min(15, item.detection_count * 3)

        # Category weight (15%)
        category_weights = {
            DebtCategory.DEPENDENCY: 15,  # Security risk
            DebtCategory.SECURITY: 15,
            DebtCategory.DEPRECATED_API: 12,
            DebtCategory.COMPLEXITY: 10,
            DebtCategory.CODE_SMELL: 8,
            DebtCategory.DEAD_CODE: 6,
            DebtCategory.TYPE_SAFETY: 6,
            DebtCategory.TODO_MARKER: 4,
            DebtCategory.DUPLICATION: 8,
            DebtCategory.TEST_COVERAGE: 5,
        }
        category_score = category_weights.get(item.category, 5)

        # File importance (10%) - core paths = higher priority
        core_paths = ["shared/", "services/isdp/", "services/fcds/", "services/gmcp/"]
        file_score = (
            10 if any(item.file_path.startswith(p) for p in core_paths) else 5
        )

        total = severity_score + age_score + frequency_score + category_score + file_score
        return round(min(100, total), 2)

    def _calculate_trend(
        self,
        current: DebtSnapshot,
        previous: DebtSnapshot,
    ) -> None:
        """Calculate trend between current and previous snapshot."""
        # Count new items (in current but not in previous)
        previous_keys = {item.get_location_key() for item in previous.items}
        current_keys = {item.get_location_key() for item in current.items}

        new_keys = current_keys - previous_keys
        resolved_keys = previous_keys - current_keys

        current.new_items = len(new_keys)
        current.resolved_items = len(resolved_keys)

        # Determine trend
        if current.resolved_items > current.new_items * 2:
            current.trend = "improving"
        elif current.new_items > current.resolved_items * 2:
            current.trend = "degrading"
        else:
            current.trend = "stable"

    def scan_quick(self, paths: list[str]) -> DebtSnapshot:
        """
        Run a quick scan with only fast scanners (TODO, smells).

        Args:
            paths: List of paths to scan

        Returns:
            DebtSnapshot with results from quick scanners only
        """
        # Temporarily disable slow scanners
        original_scanners = self.scanners.copy()
        self.scanners = {
            k: v for k, v in self.scanners.items()
            if k in ("todos", "smells")
        }

        try:
            return self.scan(paths)
        finally:
            self.scanners = original_scanners
