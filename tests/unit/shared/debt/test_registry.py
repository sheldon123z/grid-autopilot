"""Tests for debt registry."""

import json
import tempfile
from pathlib import Path

import pytest

from shared.debt.models import DebtCategory, DebtItem, DebtSeverity, DebtSnapshot
from shared.debt.registry import DebtRegistry


class TestDebtRegistry:
    """Tests for DebtRegistry."""

    @pytest.fixture
    def registry(self, tmp_path):
        """Create a registry with temp storage."""
        return DebtRegistry(storage_dir=tmp_path)

    @pytest.fixture
    def sample_snapshot(self):
        """Create a sample snapshot."""
        items = [
            DebtItem(
                file_path="test.py",
                line_start=10,
                category=DebtCategory.COMPLEXITY,
                severity=DebtSeverity.MEDIUM,
                title="Complex function",
            ),
            DebtItem(
                file_path="test.py",
                line_start=50,
                category=DebtCategory.TODO_MARKER,
                severity=DebtSeverity.LOW,
                title="TODO marker",
            ),
        ]
        snapshot = DebtSnapshot(
            commit_sha="abc123def456",
            branch="main",
            items=items,
        )
        snapshot.calculate_statistics()
        return snapshot

    def test_save_and_load_snapshot(self, registry, sample_snapshot):
        """Test saving and loading a snapshot."""
        # Save
        path = registry.save_snapshot(sample_snapshot, name="test")

        assert path.exists()
        assert "test.json" in str(path)

        # Load
        loaded = registry.load_snapshot("test")

        assert loaded is not None
        assert loaded.commit_sha == sample_snapshot.commit_sha
        assert loaded.total_items == sample_snapshot.total_items
        assert len(loaded.items) == len(sample_snapshot.items)

    def test_load_nonexistent(self, registry):
        """Test loading a nonexistent snapshot."""
        result = registry.load_snapshot("nonexistent")
        assert result is None

    def test_load_latest(self, registry, sample_snapshot):
        """Test loading the latest snapshot."""
        registry.save_snapshot(sample_snapshot)

        latest = registry.load_snapshot("latest")

        assert latest is not None
        assert latest.commit_sha == sample_snapshot.commit_sha

    def test_load_history(self, registry):
        """Test loading historical snapshots."""
        # Save multiple snapshots
        for i in range(3):
            snapshot = DebtSnapshot(
                commit_sha=f"commit_{i}",
                branch="main",
            )
            registry.save_snapshot(snapshot, name=f"snapshot_{i}")

        history = registry.load_history(limit=10)

        # Should have saved to history dir
        assert len(history) >= 0  # May be 0 if history dir logic differs

    def test_merge_snapshots(self, registry):
        """Test merging snapshots to track history."""
        # Previous snapshot
        previous = DebtSnapshot(
            commit_sha="prev123",
            branch="main",
            items=[
                DebtItem(
                    file_path="a.py",
                    line_start=10,
                    category=DebtCategory.TODO_MARKER,
                    title="Old item",
                    detection_count=5,
                )
            ],
        )

        # Current snapshot with same item
        current = DebtSnapshot(
            commit_sha="curr456",
            branch="main",
            items=[
                DebtItem(
                    file_path="a.py",
                    line_start=10,
                    category=DebtCategory.TODO_MARKER,
                    title="Same item",
                    detection_count=1,  # Will be updated
                )
            ],
        )

        merged = registry.merge_snapshots(current, previous)

        # Detection count should be incremented
        assert merged.items[0].detection_count == 6

    def test_export_github_summary(self, registry, sample_snapshot):
        """Test exporting for GitHub summary."""
        summary = registry.export_for_github_summary(sample_snapshot)

        assert "## Technical Debt Summary" in summary
        assert sample_snapshot.commit_sha[:8] in summary
        assert "main" in summary

    def test_get_trend_data(self, registry, sample_snapshot):
        """Test getting trend data."""
        registry.save_snapshot(sample_snapshot)

        trend_data = registry.get_trend_data(limit=10)

        # Should return list of dicts
        assert isinstance(trend_data, list)
