"""
Debt registry for artifact-based storage.

Stores and retrieves debt snapshots as JSON files (GitHub artifacts).
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from shared.debt.models import DebtSnapshot


class DebtRegistry:
    """
    Registry for storing and retrieving debt snapshots.

    Uses JSON files for storage, suitable for GitHub Actions artifacts.
    """

    def __init__(self, storage_dir: Optional[Path] = None):
        """
        Initialize the debt registry.

        Args:
            storage_dir: Directory for storing debt data (default: .debt/)
        """
        self.storage_dir = storage_dir or Path(".debt")
        self.snapshots_dir = self.storage_dir / "snapshots"
        self.history_dir = self.storage_dir / "history"

    def ensure_dirs(self) -> None:
        """Create storage directories if they don't exist."""
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, snapshot: DebtSnapshot, name: Optional[str] = None) -> Path:
        """
        Save a debt snapshot to storage.

        Args:
            snapshot: The snapshot to save
            name: Optional name for the snapshot file

        Returns:
            Path to the saved file
        """
        self.ensure_dirs()

        # Generate filename
        if name:
            filename = f"{name}.json"
        else:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            filename = f"debt-snapshot-{timestamp}.json"

        # Save to snapshots directory
        filepath = self.snapshots_dir / filename
        filepath.write_text(
            snapshot.model_dump_json(indent=2),
            encoding="utf-8",
        )

        # Also save to history with commit SHA
        history_file = self.history_dir / f"{snapshot.commit_sha[:8]}.json"
        history_file.write_text(
            snapshot.model_dump_json(indent=2),
            encoding="utf-8",
        )

        # Update latest symlink (or file)
        latest_file = self.snapshots_dir / "latest.json"
        latest_file.write_text(
            snapshot.model_dump_json(indent=2),
            encoding="utf-8",
        )

        return filepath

    def load_snapshot(self, name: str = "latest") -> Optional[DebtSnapshot]:
        """
        Load a debt snapshot from storage.

        Args:
            name: Name of the snapshot to load (without .json extension)

        Returns:
            DebtSnapshot if found, None otherwise
        """
        filepath = self.snapshots_dir / f"{name}.json"
        if not filepath.exists():
            return None

        try:
            data = json.loads(filepath.read_text(encoding="utf-8"))
            return DebtSnapshot.model_validate(data)
        except (json.JSONDecodeError, ValueError):
            return None

    def load_history(self, limit: int = 10) -> list[DebtSnapshot]:
        """
        Load historical snapshots.

        Args:
            limit: Maximum number of snapshots to load

        Returns:
            List of snapshots, most recent first
        """
        snapshots = []

        if not self.history_dir.exists():
            return snapshots

        # Get all history files, sorted by modification time
        history_files = sorted(
            self.history_dir.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for filepath in history_files[:limit]:
            try:
                data = json.loads(filepath.read_text(encoding="utf-8"))
                snapshot = DebtSnapshot.model_validate(data)
                snapshots.append(snapshot)
            except (json.JSONDecodeError, ValueError):
                continue

        return snapshots

    def get_trend_data(self, limit: int = 30) -> list[dict]:
        """
        Get trend data for charting.

        Args:
            limit: Number of data points to return

        Returns:
            List of dicts with date, total_items, health_score, etc.
        """
        snapshots = self.load_history(limit=limit)
        trend_data = []

        for snapshot in snapshots:
            trend_data.append(
                {
                    "date": snapshot.created_at.isoformat(),
                    "commit": snapshot.commit_sha[:8],
                    "total_items": snapshot.total_items,
                    "health_score": snapshot.health_score,
                    "by_severity": snapshot.items_by_severity,
                    "by_category": snapshot.items_by_category,
                    "new_items": snapshot.new_items,
                    "resolved_items": snapshot.resolved_items,
                    "trend": snapshot.trend,
                }
            )

        return trend_data

    def merge_snapshots(
        self,
        current: DebtSnapshot,
        previous: Optional[DebtSnapshot],
    ) -> DebtSnapshot:
        """
        Merge current scan with previous snapshot to track history.

        Updates detection counts and tracks item persistence.

        Args:
            current: Current scan results
            previous: Previous snapshot to merge with

        Returns:
            Merged snapshot with updated tracking fields
        """
        if not previous:
            return current

        # Create lookup by location key
        previous_items = {item.get_location_key(): item for item in previous.items}

        # Update current items with historical data
        for item in current.items:
            key = item.get_location_key()
            if key in previous_items:
                prev_item = previous_items[key]
                item.first_detected = prev_item.first_detected
                item.detection_count = prev_item.detection_count + 1

        return current

    def export_for_github_summary(self, snapshot: DebtSnapshot) -> str:
        """
        Export snapshot as GitHub Actions summary markdown.

        Args:
            snapshot: Snapshot to export

        Returns:
            Markdown string for GITHUB_STEP_SUMMARY
        """
        lines = [
            "## Technical Debt Summary",
            "",
            f"**Commit:** `{snapshot.commit_sha[:8]}`",
            f"**Branch:** `{snapshot.branch}`",
            f"**Health Score:** {snapshot.health_score:.1f}/100",
            f"**Total Items:** {snapshot.total_items}",
            f"**Trend:** {snapshot.trend}",
            "",
            "### By Severity",
            "",
            "| Severity | Count |",
            "|----------|-------|",
        ]

        for severity, count in sorted(snapshot.items_by_severity.items()):
            lines.append(f"| {severity} | {count} |")

        lines.extend(
            [
                "",
                "### By Category",
                "",
                "| Category | Count |",
                "|----------|-------|",
            ]
        )

        for category, count in sorted(snapshot.items_by_category.items()):
            lines.append(f"| {category} | {count} |")

        if snapshot.new_items or snapshot.resolved_items:
            lines.extend(
                [
                    "",
                    "### Changes",
                    "",
                    f"- **New Items:** {snapshot.new_items}",
                    f"- **Resolved Items:** {snapshot.resolved_items}",
                ]
            )

        return "\n".join(lines)
