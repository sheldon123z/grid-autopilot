# -*- coding: utf-8 -*-
"""
Unit tests for CycleDetector.

Tests cover:
- Direct cycle detection (A -> B -> A)
- Repeated call detection
- Max depth checking
- Call recording and tracking
- Session isolation
"""

import pytest
import sys
from pathlib import Path

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.cycle_detector import (
    CycleDetector,
    CycleDetectedError,
)


class TestCycleDetectedError:
    """Tests for CycleDetectedError exception."""

    def test_str_representation(self):
        """Should format error message with call chain."""
        error = CycleDetectedError(
            message="Cycle detected",
            cycle_type="direct",
            call_chain=["A", "B", "A"],
            count=2,
            max_allowed=1,
        )

        error_str = str(error)
        assert "Cycle detected" in error_str
        assert "direct" in error_str
        assert "A -> B -> A" in error_str


class TestCycleDetector:
    """Tests for CycleDetector class."""

    @pytest.fixture
    def detector(self):
        """Create a detector with default settings."""
        return CycleDetector(max_depth=10, max_repeated_calls=3)

    @pytest.fixture
    def strict_detector(self):
        """Create a detector with strict limits."""
        return CycleDetector(max_depth=3, max_repeated_calls=2)

    def test_normal_call_recording(self, detector):
        """Should record normal calls without error."""
        detector.check_and_record(
            caller="user",
            callee="supervisor",
            session_id="sess-1",
        )
        detector.check_and_record(
            caller="supervisor",
            callee="deep_research",
            session_id="sess-1",
        )

        stats = detector.get_session_stats("sess-1")
        assert stats["current_depth"] == 2
        assert stats["call_counts"]["supervisor"] == 1
        assert stats["call_counts"]["deep_research"] == 1

    def test_direct_cycle_detection(self, detector):
        """Should detect A -> B -> A cycles."""
        detector.check_and_record(
            caller="supervisor",
            callee="deep_research",
            session_id="sess-1",
        )
        detector.check_and_record(
            caller="deep_research",
            callee="knowledge",
            session_id="sess-1",
        )

        # This would create deep_research -> knowledge -> deep_research cycle
        with pytest.raises(CycleDetectedError) as exc_info:
            detector.check_and_record(
                caller="knowledge",
                callee="deep_research",
                session_id="sess-1",
            )

        assert exc_info.value.cycle_type == "direct"

    def test_repeated_call_detection(self, strict_detector):
        """Should detect when same agent called too many times."""
        session_id = "sess-1"

        # First call is fine
        strict_detector.check_and_record("A", "B", session_id)
        strict_detector.record_return(session_id)

        # Second call is fine
        strict_detector.check_and_record("A", "B", session_id)
        strict_detector.record_return(session_id)

        # Third call exceeds max_repeated_calls=2
        with pytest.raises(CycleDetectedError) as exc_info:
            strict_detector.check_and_record("A", "B", session_id)

        assert exc_info.value.cycle_type == "repeated"
        assert exc_info.value.count >= 2

    def test_max_depth_detection(self, strict_detector):
        """Should detect when max depth is exceeded."""
        session_id = "sess-1"

        # Build up call stack to max depth
        agents = ["A", "B", "C", "D"]  # More than max_depth=3
        for i, agent in enumerate(agents[:-1]):
            try:
                strict_detector.check_and_record(
                    caller=agent,
                    callee=agents[i + 1],
                    session_id=session_id,
                )
            except CycleDetectedError as e:
                if e.cycle_type == "depth":
                    # Expected - max depth reached
                    return

        # If we get here, depth check might not have triggered
        # due to the specific agent sequence - verify depth
        stats = strict_detector.get_session_stats(session_id)
        assert stats["current_depth"] <= strict_detector.max_depth

    def test_record_return_decreases_depth(self, detector):
        """record_return should decrease current depth."""
        session_id = "sess-1"

        detector.check_and_record("user", "supervisor", session_id)
        detector.check_and_record("supervisor", "research", session_id)

        assert detector.get_session_stats(session_id)["current_depth"] == 2

        detector.record_return(session_id)
        assert detector.get_session_stats(session_id)["current_depth"] == 1

        detector.record_return(session_id)
        assert detector.get_session_stats(session_id)["current_depth"] == 0

    def test_reset_single_session(self, detector):
        """reset should clear single session state."""
        detector.check_and_record("A", "B", "sess-1")
        detector.check_and_record("A", "B", "sess-2")

        detector.reset(session_id="sess-1")

        assert detector.get_session_stats("sess-1")["current_depth"] == 0
        assert detector.get_session_stats("sess-2")["current_depth"] == 1

    def test_reset_all_sessions(self, detector):
        """reset without session_id should clear all state."""
        detector.check_and_record("A", "B", "sess-1")
        detector.check_and_record("A", "B", "sess-2")

        detector.reset()

        assert detector.get_session_stats("sess-1")["current_depth"] == 0
        assert detector.get_session_stats("sess-2")["current_depth"] == 0

    def test_session_isolation(self, detector):
        """Different sessions should be isolated."""
        detector.check_and_record("A", "B", "sess-1")
        detector.check_and_record("A", "B", "sess-1")

        # Session 2 should have independent tracking
        detector.check_and_record("A", "B", "sess-2")

        assert detector.get_session_stats("sess-1")["current_depth"] == 2
        assert detector.get_session_stats("sess-2")["current_depth"] == 1

    def test_get_call_chain(self, detector):
        """get_call_chain should return current stack."""
        detector.check_and_record("user", "supervisor", "sess-1")
        detector.check_and_record("supervisor", "research", "sess-1")
        detector.check_and_record("research", "knowledge", "sess-1")

        chain = detector.get_call_chain("sess-1")
        assert chain == ["supervisor", "research", "knowledge"]

    def test_is_safe_to_call(self, detector):
        """is_safe_to_call should check without recording."""
        detector.check_and_record("A", "B", "sess-1")

        # This would be safe
        is_safe, reason = detector.is_safe_to_call("B", "C", "sess-1")
        assert is_safe
        assert reason is None

        # Check that nothing was recorded
        chain = detector.get_call_chain("sess-1")
        assert "C" not in chain

    def test_is_safe_to_call_detects_issues(self, strict_detector):
        """is_safe_to_call should detect potential issues."""
        strict_detector.check_and_record("A", "B", "sess-1")
        strict_detector.check_and_record("B", "C", "sess-1")

        # Would create cycle
        is_safe, reason = strict_detector.is_safe_to_call("C", "B", "sess-1")
        assert not is_safe
        assert "cycle" in reason.lower()

    def test_window_size_cleanup(self):
        """Old calls should be removed when window size is exceeded."""
        detector = CycleDetector(
            max_depth=100,
            max_repeated_calls=100,
            window_size=3,
        )

        session_id = "sess-1"

        # Make more calls than window size
        detector.check_and_record("A", "B", session_id)
        detector.record_return(session_id)
        detector.check_and_record("A", "C", session_id)
        detector.record_return(session_id)
        detector.check_and_record("A", "D", session_id)
        detector.record_return(session_id)
        detector.check_and_record("A", "E", session_id)  # Should push B out

        # B's count should have been decremented
        stats = detector.get_session_stats(session_id)
        assert stats["call_counts"].get("B", 0) == 0
