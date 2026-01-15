"""Tests for debt models."""

import pytest
from datetime import datetime

from shared.debt.models import (
    DebtCategory,
    DebtItem,
    DebtSeverity,
    DebtSnapshot,
    DebtStatus,
    EffortEstimate,
)


class TestDebtItem:
    """Tests for DebtItem model."""

    def test_create_debt_item(self):
        """Test creating a basic debt item."""
        item = DebtItem(
            file_path="test.py",
            line_start=10,
            category=DebtCategory.COMPLEXITY,
            severity=DebtSeverity.MEDIUM,
            title="High complexity function",
            description="Function has cyclomatic complexity of 15",
        )

        assert item.file_path == "test.py"
        assert item.line_start == 10
        assert item.category == DebtCategory.COMPLEXITY
        assert item.severity == DebtSeverity.MEDIUM
        assert item.status == DebtStatus.OPEN
        assert item.auto_fixable is False

    def test_debt_item_location_key(self):
        """Test location key generation for deduplication."""
        item = DebtItem(
            file_path="services/isdp/main.py",
            line_start=42,
            category=DebtCategory.TODO_MARKER,
            title="TODO marker",
        )

        key = item.get_location_key()
        assert key == "services/isdp/main.py:42:todo_marker"

    def test_debt_item_defaults(self):
        """Test default values are set correctly."""
        item = DebtItem(
            file_path="test.py",
            line_start=1,
            category=DebtCategory.CODE_SMELL,
            title="Test item",
        )

        assert item.severity == DebtSeverity.MEDIUM
        assert item.effort_estimate == EffortEstimate.M
        assert item.priority_score == 0.0
        assert item.detection_count == 1
        assert item.llm_analysis is None

    def test_debt_item_with_llm_fields(self):
        """Test debt item with LLM analysis fields."""
        item = DebtItem(
            file_path="test.py",
            line_start=1,
            category=DebtCategory.COMPLEXITY,
            title="Complex function",
            llm_analysis="This function should be split",
            llm_fix_suggestion="Extract helper functions",
            auto_fixable=False,
        )

        assert item.llm_analysis == "This function should be split"
        assert item.llm_fix_suggestion == "Extract helper functions"


class TestDebtSnapshot:
    """Tests for DebtSnapshot model."""

    def test_create_empty_snapshot(self):
        """Test creating an empty snapshot."""
        snapshot = DebtSnapshot(
            commit_sha="abc123",
            branch="main",
        )

        assert snapshot.commit_sha == "abc123"
        assert snapshot.branch == "main"
        assert snapshot.total_items == 0
        assert snapshot.health_score == 100.0
        assert snapshot.trend == "stable"

    def test_snapshot_calculate_statistics(self):
        """Test statistics calculation."""
        items = [
            DebtItem(
                file_path="a.py",
                line_start=1,
                category=DebtCategory.COMPLEXITY,
                severity=DebtSeverity.HIGH,
                title="Item 1",
            ),
            DebtItem(
                file_path="b.py",
                line_start=1,
                category=DebtCategory.TODO_MARKER,
                severity=DebtSeverity.LOW,
                title="Item 2",
            ),
            DebtItem(
                file_path="c.py",
                line_start=1,
                category=DebtCategory.COMPLEXITY,
                severity=DebtSeverity.MEDIUM,
                title="Item 3",
            ),
        ]

        snapshot = DebtSnapshot(
            commit_sha="abc123",
            branch="main",
            items=items,
        )
        snapshot.calculate_statistics()

        assert snapshot.total_items == 3
        assert snapshot.items_by_severity["high"] == 1
        assert snapshot.items_by_severity["low"] == 1
        assert snapshot.items_by_severity["medium"] == 1
        assert snapshot.items_by_category["complexity"] == 2
        assert snapshot.items_by_category["todo_marker"] == 1

    def test_snapshot_health_score_calculation(self):
        """Test health score decreases with debt."""
        # Empty snapshot = 100 health
        empty = DebtSnapshot(commit_sha="abc", branch="main")
        empty.calculate_statistics()
        assert empty.health_score == 100.0

        # Snapshot with critical items = lower health
        critical_items = [
            DebtItem(
                file_path="a.py",
                line_start=1,
                category=DebtCategory.SECURITY,
                severity=DebtSeverity.CRITICAL,
                title="Security issue",
            )
            for _ in range(5)
        ]

        critical_snapshot = DebtSnapshot(
            commit_sha="abc",
            branch="main",
            items=critical_items,
        )
        critical_snapshot.calculate_statistics()
        assert critical_snapshot.health_score < 100.0


class TestEnumerations:
    """Tests for debt enumerations."""

    def test_severity_values(self):
        """Test severity enum values."""
        assert DebtSeverity.CRITICAL.value == "critical"
        assert DebtSeverity.HIGH.value == "high"
        assert DebtSeverity.MEDIUM.value == "medium"
        assert DebtSeverity.LOW.value == "low"
        assert DebtSeverity.INFO.value == "info"

    def test_category_values(self):
        """Test category enum values."""
        assert DebtCategory.COMPLEXITY.value == "complexity"
        assert DebtCategory.CODE_SMELL.value == "code_smell"
        assert DebtCategory.DEAD_CODE.value == "dead_code"
        assert DebtCategory.DEPENDENCY.value == "dependency"
        assert DebtCategory.TODO_MARKER.value == "todo_marker"
        assert DebtCategory.SECURITY.value == "security"

    def test_effort_values(self):
        """Test effort estimate enum values."""
        assert EffortEstimate.XS.value == "XS"
        assert EffortEstimate.S.value == "S"
        assert EffortEstimate.M.value == "M"
        assert EffortEstimate.L.value == "L"
        assert EffortEstimate.XL.value == "XL"
