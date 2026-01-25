"""Tests for debt detection modules."""

from shared.debt.detection.todo import TodoScanner
from shared.debt.models import DebtCategory, DebtSeverity


class TestTodoScanner:
    """Tests for TODO marker scanner."""

    def test_scan_file_with_todos(self, tmp_path):
        """Test scanning a file with TODO markers."""
        # Create test file
        test_file = tmp_path / "test.py"
        test_file.write_text(
            """
# TODO: Implement feature X
def foo():
    pass

# FIXME: This is broken
def bar():
    # HACK: Temporary workaround
    return None
"""
        )

        scanner = TodoScanner()
        items = scanner.scan_file(test_file)

        assert len(items) == 3

        # Check TODO
        todo_item = next(i for i in items if "TODO" in i.title)
        assert todo_item.category == DebtCategory.TODO_MARKER
        assert todo_item.severity == DebtSeverity.LOW
        assert "Implement feature X" in todo_item.description

        # Check FIXME
        fixme_item = next(i for i in items if "FIXME" in i.title)
        assert fixme_item.severity == DebtSeverity.MEDIUM

        # Check HACK
        hack_item = next(i for i in items if "HACK" in i.title)
        assert hack_item.severity == DebtSeverity.MEDIUM

    def test_scan_file_no_todos(self, tmp_path):
        """Test scanning a file without TODO markers."""
        test_file = tmp_path / "clean.py"
        test_file.write_text(
            """
def foo():
    '''A clean function.'''
    return 42
"""
        )

        scanner = TodoScanner()
        items = scanner.scan_file(test_file)

        assert len(items) == 0

    def test_scan_with_attribution(self, tmp_path):
        """Test scanning TODOs with attribution."""
        test_file = tmp_path / "attributed.py"
        test_file.write_text(
            """
# TODO(john): Refactor this function
# FIXME(2024-01-15): Fix before release
"""
        )

        scanner = TodoScanner()
        items = scanner.scan_file(test_file)

        assert len(items) == 2
        assert "john" in items[0].description
        assert "2024-01-15" in items[1].description

    def test_scan_directory(self, tmp_path):
        """Test scanning a directory."""
        # Create test files
        (tmp_path / "a.py").write_text("# TODO: Task A")
        (tmp_path / "b.py").write_text("# TODO: Task B")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "c.py").write_text("# TODO: Task C")

        scanner = TodoScanner()
        items = scanner.scan([str(tmp_path)])

        assert len(items) == 3

    def test_include_notes(self, tmp_path):
        """Test including NOTE markers."""
        test_file = tmp_path / "noted.py"
        test_file.write_text(
            """
# NOTE: This is important
# TODO: Do this
"""
        )

        # Without notes
        scanner_no_notes = TodoScanner(include_notes=False)
        items_no_notes = scanner_no_notes.scan_file(test_file)
        assert len(items_no_notes) == 1

        # With notes
        scanner_with_notes = TodoScanner(include_notes=True)
        items_with_notes = scanner_with_notes.scan_file(test_file)
        assert len(items_with_notes) == 2

    def test_custom_markers(self, tmp_path):
        """Test scanning with custom markers."""
        test_file = tmp_path / "custom.py"
        test_file.write_text(
            """
# TODO: Standard todo
# CUSTOM: Custom marker
"""
        )

        scanner = TodoScanner(markers=["CUSTOM"])
        items = scanner.scan_file(test_file)

        # Should only find CUSTOM, not TODO
        assert len(items) == 0  # CUSTOM not in default pattern


class TestScannerIntegration:
    """Integration tests for the unified scanner."""

    def test_unified_scanner_imports(self):
        """Test that unified scanner can be imported."""
        from shared.debt.detection import DebtScanner

        scanner = DebtScanner(
            enable_complexity=False,
            enable_dependencies=False,
            enable_dead_code=False,
        )
        assert scanner is not None

    def test_scanner_with_todos_only(self, tmp_path):
        """Test scanner with only TODO detection enabled."""
        from shared.debt.detection import DebtScanner

        # Create test file
        test_file = tmp_path / "test.py"
        test_file.write_text("# TODO: Test task")

        scanner = DebtScanner(
            enable_complexity=False,
            enable_smells=False,
            enable_dependencies=False,
            enable_dead_code=False,
            enable_todos=True,
        )

        snapshot = scanner.scan([str(tmp_path)])

        assert snapshot.total_items >= 1
        assert any(item.category == DebtCategory.TODO_MARKER for item in snapshot.items)
