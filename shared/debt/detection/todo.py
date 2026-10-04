"""
TODO/FIXME/HACK marker scanner.

Detects code markers that indicate incomplete or problematic code.
"""

import re
from pathlib import Path
from typing import Optional

from shared.debt.models import (DebtCategory, DebtItem, DebtSeverity,
                                EffortEstimate)

# Patterns for TODO markers with optional attribution
# Matches: TODO, FIXME, HACK, XXX, BUG, NOTE (with optional author/date)
TODO_PATTERN = re.compile(
    r"#\s*(TODO|FIXME|HACK|XXX|BUG|NOTE)\s*(?:\(([^)]+)\))?:?\s*(.+)?$",
    re.IGNORECASE,
)

# Mapping of marker types to severity
MARKER_SEVERITY = {
    "TODO": DebtSeverity.LOW,
    "FIXME": DebtSeverity.MEDIUM,
    "HACK": DebtSeverity.MEDIUM,
    "XXX": DebtSeverity.MEDIUM,
    "BUG": DebtSeverity.HIGH,
    "NOTE": DebtSeverity.INFO,
}

# Mapping of marker types to effort
MARKER_EFFORT = {
    "TODO": EffortEstimate.S,
    "FIXME": EffortEstimate.M,
    "HACK": EffortEstimate.M,
    "XXX": EffortEstimate.S,
    "BUG": EffortEstimate.M,
    "NOTE": EffortEstimate.XS,
}


class TodoScanner:
    """Scanner for TODO/FIXME/HACK markers in code."""

    def __init__(
        self,
        markers: list[str] | None = None,
        include_notes: bool = False,
    ):
        """
        Initialize TODO scanner.

        Args:
            markers: List of markers to scan for (default: TODO, FIXME, HACK, XXX, BUG)
            include_notes: Whether to include NOTE markers (default: False)
        """
        default_markers = ["TODO", "FIXME", "HACK", "XXX", "BUG"]
        if include_notes:
            default_markers.append("NOTE")
        self.markers = [m.upper() for m in (markers or default_markers)]

    def scan_file(self, file_path: Path) -> list[DebtItem]:
        """
        Scan a single file for TODO markers.

        Args:
            file_path: Path to the file to scan

        Returns:
            List of DebtItem objects for found markers
        """
        items = []

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()

            for line_num, line in enumerate(lines, start=1):
                match = TODO_PATTERN.search(line)
                if match:
                    marker_type = match.group(1).upper()
                    if marker_type in self.markers:
                        items.append(
                            self._create_todo_item(
                                str(file_path),
                                line_num,
                                marker_type,
                                match.group(2),  # attribution
                                match.group(3),  # message
                                line.strip(),
                            )
                        )
        except (OSError, UnicodeDecodeError):
            pass

        return items

    def _create_todo_item(
        self,
        file_path: str,
        line_num: int,
        marker_type: str,
        attribution: str | None,
        message: str | None,
        full_line: str,
    ) -> DebtItem:
        """Create a DebtItem from a TODO marker."""
        message = message or "No description provided"
        title = f"{marker_type}: {message[:50]}{'...' if len(message) > 50 else ''}"

        description = f"Found {marker_type} marker"
        if attribution:
            description += f" (by {attribution})"
        description += f": {message}"

        return DebtItem(
            file_path=file_path,
            line_start=line_num,
            category=DebtCategory.TODO_MARKER,
            severity=MARKER_SEVERITY.get(marker_type, DebtSeverity.LOW),
            title=title,
            description=description,
            code_snippet=full_line,
            effort_estimate=MARKER_EFFORT.get(marker_type, EffortEstimate.S),
            detector="todo_scanner",
            rule_id=marker_type,
            # TODO markers are often safe to auto-fix by removing the marker
            # after the work is done
            auto_fixable=marker_type == "NOTE",
        )

    def scan(self, paths: list[str]) -> list[DebtItem]:
        """
        Scan multiple paths for TODO markers.

        Args:
            paths: List of paths (files or directories) to scan

        Returns:
            List of all found TODO marker items
        """
        items = []

        for path_str in paths:
            path = Path(path_str)
            if path.is_file() and path.suffix == ".py":
                items.extend(self.scan_file(path))
            elif path.is_dir():
                for py_file in path.rglob("*.py"):
                    # Skip __pycache__ and hidden directories
                    if "__pycache__" in str(py_file) or any(
                        part.startswith(".") for part in py_file.parts
                    ):
                        continue
                    items.extend(self.scan_file(py_file))

        return items
