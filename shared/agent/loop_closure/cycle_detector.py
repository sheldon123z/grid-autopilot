# -*- coding: utf-8 -*-
"""
Cycle Detection for Agent Execution.

Prevents infinite loops and runaway agent execution by tracking call patterns
and detecting cycles in agent delegation chains.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class CycleDetectedError(Exception):
    """
    Exception raised when a cycle is detected in agent execution.

    Attributes:
        message: Human-readable error description
        cycle_type: Type of cycle detected (direct, repeated, depth)
        call_chain: The sequence of agent calls that formed the cycle
        count: Number of times the pattern was repeated
        max_allowed: Maximum allowed before triggering
    """

    message: str
    cycle_type: str = "unknown"
    call_chain: list[str] = field(default_factory=list)
    count: int = 0
    max_allowed: int = 0

    def __str__(self) -> str:
        chain_str = " -> ".join(self.call_chain) if self.call_chain else "N/A"
        return f"{self.message} | Type: {self.cycle_type} | Chain: {chain_str}"


@dataclass
class CallRecord:
    """Record of a single agent call."""

    caller: str
    callee: str
    timestamp: datetime
    session_id: str
    metadata: dict[str, Any] = field(default_factory=dict)


class CycleDetector:
    """
    Detects cycles and repeated patterns in agent execution.

    Implements three detection strategies:
    1. Direct cycles: A -> B -> A
    2. Repeated calls: Same agent called too many times
    3. Max depth: Call stack exceeds limit

    Example:
        detector = CycleDetector(max_depth=10, max_repeated_calls=3)

        # Check before making a call
        detector.check_and_record(
            caller="supervisor",
            callee="deep_research",
            session_id="session-123"
        )

        # This will raise CycleDetectedError if cycle detected
        detector.check_and_record(
            caller="deep_research",
            callee="supervisor",  # A -> B -> A cycle!
            session_id="session-123"
        )
    """

    def __init__(
        self,
        max_depth: int = 15,
        max_repeated_calls: int = 5,
        window_size: int = 50,
    ):
        """
        Initialize the cycle detector.

        Args:
            max_depth: Maximum call depth before raising error
            max_repeated_calls: Max times same agent can be called consecutively
            window_size: Number of recent calls to track per session
        """
        self.max_depth = max_depth
        self.max_repeated_calls = max_repeated_calls
        self.window_size = window_size

        # Session-specific tracking
        self._call_history: dict[str, list[CallRecord]] = defaultdict(list)
        self._call_counts: dict[str, dict[str, int]] = defaultdict(
            lambda: defaultdict(int)
        )
        self._current_depth: dict[str, int] = defaultdict(int)
        self._call_stack: dict[str, list[str]] = defaultdict(list)

    def check_and_record(
        self,
        caller: str,
        callee: str,
        session_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """
        Check for cycles and record the call if safe.

        Args:
            caller: The agent making the call
            callee: The agent being called
            session_id: Session identifier for isolation
            metadata: Optional call metadata

        Raises:
            CycleDetectedError: If a cycle is detected
        """
        # Check for direct cycle (A -> B -> A)
        if self._has_direct_cycle(caller, callee, session_id):
            raise CycleDetectedError(
                message=f"Direct cycle detected: {caller} -> {callee} -> {caller}",
                cycle_type="direct",
                call_chain=self._call_stack[session_id] + [callee],
                count=2,
                max_allowed=1,
            )

        # Check for repeated calls
        if self._has_repeated_call(callee, session_id):
            count = self._call_counts[session_id][callee]
            raise CycleDetectedError(
                message=f"Agent '{callee}' called too many times ({count})",
                cycle_type="repeated",
                call_chain=[callee] * count,
                count=count,
                max_allowed=self.max_repeated_calls,
            )

        # Check max depth
        if self._check_max_depth(session_id):
            raise CycleDetectedError(
                message=f"Maximum call depth exceeded ({self.max_depth})",
                cycle_type="depth",
                call_chain=self._call_stack[session_id],
                count=self._current_depth[session_id],
                max_allowed=self.max_depth,
            )

        # All checks passed, record the call
        self._record_call(caller, callee, session_id, metadata)

    def _has_direct_cycle(
        self,
        caller: str,
        callee: str,
        session_id: str,
    ) -> bool:
        """
        Check for direct A -> B -> A cycle.

        Returns True if the callee recently called the caller.
        """
        stack = self._call_stack.get(session_id, [])
        if len(stack) < 2:
            return False

        # Check if callee is in recent call stack leading back to caller
        # Pattern: ... -> callee -> ... -> caller -> callee (cycle!)
        if callee in stack:
            callee_idx = len(stack) - 1 - stack[::-1].index(callee)
            # If caller appears after callee in the stack, it's a cycle
            if caller in stack[callee_idx:]:
                return True

        return False

    def _has_repeated_call(
        self,
        callee: str,
        session_id: str,
    ) -> bool:
        """
        Check if the same agent has been called too many times.

        Uses a sliding window to avoid counting very old calls.
        """
        count = self._call_counts[session_id][callee]
        return count >= self.max_repeated_calls

    def _check_max_depth(self, session_id: str) -> bool:
        """Check if current call depth exceeds maximum."""
        return self._current_depth[session_id] >= self.max_depth

    def _record_call(
        self,
        caller: str,
        callee: str,
        session_id: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """Record a successful call."""
        record = CallRecord(
            caller=caller,
            callee=callee,
            timestamp=datetime.utcnow(),
            session_id=session_id,
            metadata=metadata or {},
        )

        # Add to history
        history = self._call_history[session_id]
        history.append(record)

        # Trim to window size
        if len(history) > self.window_size:
            # Remove oldest and decrement its count
            removed = history.pop(0)
            self._call_counts[session_id][removed.callee] -= 1

        # Update counts
        self._call_counts[session_id][callee] += 1

        # Update call stack
        self._call_stack[session_id].append(callee)

        # Update depth
        self._current_depth[session_id] += 1

    def record_return(self, session_id: str) -> None:
        """
        Record that an agent call has returned.

        Should be called when an agent completes its work.

        Args:
            session_id: Session identifier
        """
        if self._current_depth[session_id] > 0:
            self._current_depth[session_id] -= 1

        stack = self._call_stack.get(session_id, [])
        if stack:
            stack.pop()

    def reset(self, session_id: Optional[str] = None) -> None:
        """
        Reset tracking counters.

        Args:
            session_id: If provided, reset only that session; otherwise reset all
        """
        if session_id:
            self._call_history[session_id] = []
            self._call_counts[session_id] = defaultdict(int)
            self._current_depth[session_id] = 0
            self._call_stack[session_id] = []
        else:
            self._call_history.clear()
            self._call_counts.clear()
            self._current_depth.clear()
            self._call_stack.clear()

    def get_session_stats(self, session_id: str) -> dict[str, Any]:
        """
        Get statistics for a session.

        Args:
            session_id: Session identifier

        Returns:
            Dictionary with call statistics
        """
        return {
            "session_id": session_id,
            "current_depth": self._current_depth[session_id],
            "total_calls": len(self._call_history.get(session_id, [])),
            "call_counts": dict(self._call_counts.get(session_id, {})),
            "current_stack": list(self._call_stack.get(session_id, [])),
            "max_depth": self.max_depth,
            "max_repeated_calls": self.max_repeated_calls,
        }

    def get_call_chain(self, session_id: str) -> list[str]:
        """
        Get the current call chain for a session.

        Args:
            session_id: Session identifier

        Returns:
            List of agent names in call order
        """
        return list(self._call_stack.get(session_id, []))

    def is_safe_to_call(
        self,
        caller: str,
        callee: str,
        session_id: str,
    ) -> tuple[bool, Optional[str]]:
        """
        Check if a call would be safe without recording it.

        Args:
            caller: The agent making the call
            callee: The agent being called
            session_id: Session identifier

        Returns:
            Tuple of (is_safe, reason_if_not_safe)
        """
        if self._has_direct_cycle(caller, callee, session_id):
            return False, f"Would create direct cycle: {caller} -> {callee} -> {caller}"

        if self._call_counts[session_id][callee] >= self.max_repeated_calls:
            return False, f"Agent '{callee}' has been called maximum times"

        if self._current_depth[session_id] >= self.max_depth:
            return False, f"Maximum call depth ({self.max_depth}) would be exceeded"

        return True, None
