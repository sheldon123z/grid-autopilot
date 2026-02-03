"""
Complex Event Processing Engine for FCDS Alarm Fusion Service.

Provides a mock CEP engine that simulates Flink-like pattern matching:
- Pattern definition DSL
- Event window management
- Pattern matching with temporal constraints
- Event emission on pattern match
"""

import asyncio
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

# Fix: Ensure local config.py is found before shared/config package
sys.path.insert(0, str(Path(__file__).parent.resolve()))

from alarm_processor import AlarmEvent
from config import PatternCondition, PatternOperator, PatternRule
from pydantic import BaseModel, Field

from shared.models import generate_uuid


class PatternMatchStatus(str, Enum):
    """Status of pattern matching."""

    PENDING = "pending"
    PARTIAL = "partial"
    MATCHED = "matched"
    EXPIRED = "expired"
    FAILED = "failed"


class PatternMatch(BaseModel):
    """Represents a matched pattern."""

    match_id: str = Field(default_factory=generate_uuid, description="Unique match identifier")
    rule_id: str = Field(..., description="ID of the rule that matched")
    rule_name: str = Field(default="", description="Name of the rule")

    # Timing
    started_at: datetime = Field(
        default_factory=datetime.now, description="When pattern matching started"
    )
    completed_at: Optional[datetime] = Field(default=None, description="When pattern fully matched")

    # Matched events
    event_ids: list[str] = Field(default_factory=list, description="IDs of events in the match")
    events: list[dict[str, Any]] = Field(default_factory=list, description="Matched event data")

    # Status
    status: PatternMatchStatus = Field(
        default=PatternMatchStatus.PENDING, description="Current match status"
    )
    match_progress: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Progress toward full match"
    )

    # Output
    output_event_type: str = Field(default="pattern_match", description="Type of output event")
    output_properties: dict[str, Any] = Field(
        default_factory=dict, description="Properties for output event"
    )


class PartialMatch(BaseModel):
    """Tracks partial pattern match state."""

    partial_id: str = Field(default_factory=generate_uuid)
    rule_id: str
    started_at: datetime = Field(default_factory=datetime.now)
    expires_at: datetime
    matched_conditions: list[int] = Field(default_factory=list)
    matched_events: list[str] = Field(default_factory=list)
    event_data: list[dict[str, Any]] = Field(default_factory=list)


class EventWindow(BaseModel):
    """Sliding window of events."""

    window_id: str = Field(default_factory=generate_uuid)
    window_start: datetime = Field(default_factory=datetime.now)
    window_end: datetime
    events: list[dict[str, Any]] = Field(default_factory=list)
    event_count: int = 0


class CEPOutput(BaseModel):
    """Output from CEP engine."""

    match: PatternMatch
    output_event: dict[str, Any] = Field(default_factory=dict)
    triggered_actions: list[str] = Field(default_factory=list)


class MockCEPEngine:
    """
    Mock Complex Event Processing engine.

    Simulates Flink-like CEP functionality for pattern matching
    on streaming events.
    """

    def __init__(
        self,
        window_size_seconds: int = 60,
        slide_interval_seconds: int = 5,
        max_events_per_window: int = 10000,
        pattern_timeout_seconds: float = 30.0,
    ):
        """
        Initialize the CEP engine.

        Args:
            window_size_seconds: Size of the event window
            slide_interval_seconds: Window slide interval
            max_events_per_window: Maximum events to retain per window
            pattern_timeout_seconds: Timeout for partial matches
        """
        self.window_size_seconds = window_size_seconds
        self.slide_interval_seconds = slide_interval_seconds
        self.max_events_per_window = max_events_per_window
        self.pattern_timeout_seconds = pattern_timeout_seconds

        # Pattern rules
        self._rules: dict[str, PatternRule] = {}

        # Metrics (must be initialized before _create_window())
        self._metrics = {
            "events_processed": 0,
            "patterns_matched": 0,
            "patterns_expired": 0,
            "windows_created": 0,
        }

        # Event windows
        self._current_window: EventWindow = self._create_window()
        self._windows: list[EventWindow] = [self._current_window]

        # Partial matches (in progress)
        self._partial_matches: dict[str, list[PartialMatch]] = defaultdict(list)

        # Completed matches
        self._completed_matches: list[PatternMatch] = []

        # Callbacks
        self._match_handlers: list[Callable[[CEPOutput], None]] = []

        # Lock for thread safety
        self._lock = asyncio.Lock()

        # Background task for window sliding
        self._sliding_task: Optional[asyncio.Task] = None

    def _create_window(self) -> EventWindow:
        """Create a new event window."""
        now = datetime.now()
        self._metrics["windows_created"] += 1
        return EventWindow(
            window_start=now,
            window_end=now + timedelta(seconds=self.window_size_seconds),
        )

    def add_rule(self, rule: PatternRule) -> None:
        """Add a pattern rule to the engine."""
        self._rules[rule.rule_id] = rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a pattern rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def add_match_handler(self, handler: Callable[[CEPOutput], None]) -> None:
        """Add a callback for pattern matches."""
        self._match_handlers.append(handler)

    async def start(self) -> None:
        """Start the CEP engine background tasks."""
        self._sliding_task = asyncio.create_task(self._window_sliding_loop())

    async def stop(self) -> None:
        """Stop the CEP engine."""
        if self._sliding_task:
            self._sliding_task.cancel()
            try:
                await self._sliding_task
            except asyncio.CancelledError:
                pass

    async def process_event(self, event: AlarmEvent) -> list[CEPOutput]:
        """
        Process an event through the CEP engine.

        Args:
            event: The alarm event to process

        Returns:
            List of CEP outputs if patterns matched
        """
        self._metrics["events_processed"] += 1
        outputs: list[CEPOutput] = []

        async with self._lock:
            # Add event to current window
            event_dict = event.to_dict()
            self._current_window.events.append(event_dict)
            self._current_window.event_count += 1

            # Trim window if too large
            if self._current_window.event_count > self.max_events_per_window:
                self._current_window.events = self._current_window.events[
                    -self.max_events_per_window :
                ]

            # Process against each rule
            for rule in self._rules.values():
                if not rule.enabled:
                    continue

                # Check if event matches rule criteria
                if self._event_matches_rule(event, rule):
                    # Check for complete match
                    match_result = await self._try_complete_match(event, rule)
                    if match_result:
                        outputs.append(match_result)

        # Notify handlers
        for output in outputs:
            for handler in self._match_handlers:
                try:
                    handler(output)
                except Exception:
                    pass

        return outputs

    async def process_batch(self, events: list[AlarmEvent]) -> list[CEPOutput]:
        """Process a batch of events."""
        all_outputs: list[CEPOutput] = []
        for event in events:
            outputs = await self.process_event(event)
            all_outputs.extend(outputs)
        return all_outputs

    def _event_matches_rule(self, event: AlarmEvent, rule: PatternRule) -> bool:
        """Check if an event matches a rule's criteria."""
        # Check event type
        if rule.event_types:
            event_type = event.alarm_type.value if event.alarm_type else ""
            if event_type not in rule.event_types:
                return False

        # Check conditions
        event_dict = event.to_dict()
        for condition in rule.conditions:
            if not self._check_condition(event_dict, condition):
                return False

        return True

    def _check_condition(self, event: dict[str, Any], condition: PatternCondition) -> bool:
        """Check if an event matches a condition."""
        value = event.get(condition.field)
        if value is None:
            return False

        op = condition.operator.lower()
        target = condition.value

        if op == "equals" or op == "eq":
            return str(value) == str(target)
        elif op == "not_equals" or op == "ne":
            return str(value) != str(target)
        elif op == "contains":
            return str(target) in str(value)
        elif op == "regex":
            return bool(re.match(str(target), str(value)))
        elif op == "gt":
            return float(value) > float(target)
        elif op == "gte":
            return float(value) >= float(target)
        elif op == "lt":
            return float(value) < float(target)
        elif op == "lte":
            return float(value) <= float(target)
        elif op == "in":
            return value in target if isinstance(target, list) else False
        else:
            return str(value) == str(target)

    async def _try_complete_match(
        self, event: AlarmEvent, rule: PatternRule
    ) -> Optional[CEPOutput]:
        """
        Try to complete a pattern match with the new event.

        Returns CEPOutput if pattern completed, None otherwise.
        """
        rule_id = rule.rule_id
        event.to_dict()
        now = datetime.now()

        # Clean expired partial matches
        await self._clean_partial_matches(rule_id)

        # Get events in current window that match the rule
        matching_events = [
            e for e in self._current_window.events if self._event_matches_rule_dict(e, rule)
        ]

        # Check if we have enough occurrences
        if len(matching_events) >= rule.min_occurrences:
            # Pattern matched!
            self._metrics["patterns_matched"] += 1

            match = PatternMatch(
                rule_id=rule_id,
                rule_name=rule.name,
                started_at=self._current_window.window_start,
                completed_at=now,
                event_ids=[e.get("alarm_id", "") for e in matching_events],
                events=matching_events,
                status=PatternMatchStatus.MATCHED,
                match_progress=1.0,
                output_event_type=rule.output_event_type,
                output_properties=rule.properties,
            )

            self._completed_matches.append(match)

            # Prevent memory leak: limit completed matches history
            max_completed_matches = 1000
            if len(self._completed_matches) > max_completed_matches:
                self._completed_matches = self._completed_matches[-max_completed_matches:]

            # Build output event
            output_event = {
                "event_type": rule.output_event_type,
                "match_id": match.match_id,
                "rule_id": rule_id,
                "rule_name": rule.name,
                "event_count": len(matching_events),
                "first_event_at": matching_events[0].get("timestamp"),
                "last_event_at": matching_events[-1].get("timestamp"),
                "timestamp": now.isoformat(),
                **rule.properties,
            }

            # Determine action
            actions = [rule.action]

            return CEPOutput(
                match=match,
                output_event=output_event,
                triggered_actions=actions,
            )

        # Track partial match if this is a multi-occurrence pattern
        if rule.min_occurrences > 1 and len(matching_events) > 0:
            expires_at = now + timedelta(seconds=self.pattern_timeout_seconds)
            partial = PartialMatch(
                rule_id=rule_id,
                expires_at=expires_at,
                matched_conditions=list(range(len(matching_events))),
                matched_events=[e.get("alarm_id", "") for e in matching_events],
                event_data=matching_events,
            )
            self._partial_matches[rule_id].append(partial)

            # Prevent memory leak: limit partial matches per rule
            max_partial_per_rule = 100
            if len(self._partial_matches[rule_id]) > max_partial_per_rule:
                # Keep only the most recent partial matches
                self._partial_matches[rule_id] = self._partial_matches[rule_id][
                    -max_partial_per_rule:
                ]

        return None

    def _event_matches_rule_dict(self, event: dict[str, Any], rule: PatternRule) -> bool:
        """Check if event dict matches rule criteria."""
        # Check event type
        if rule.event_types:
            event_type = event.get("alarm_type", "")
            if event_type not in rule.event_types:
                return False

        # Check conditions
        for condition in rule.conditions:
            if not self._check_condition(event, condition):
                return False

        return True

    async def _clean_partial_matches(self, rule_id: str) -> None:
        """Remove expired partial matches."""
        now = datetime.now()
        if rule_id in self._partial_matches:
            valid = [pm for pm in self._partial_matches[rule_id] if pm.expires_at > now]
            expired_count = len(self._partial_matches[rule_id]) - len(valid)
            self._metrics["patterns_expired"] += expired_count
            self._partial_matches[rule_id] = valid

    async def _window_sliding_loop(self) -> None:
        """Background task to slide event windows."""
        while True:
            try:
                await asyncio.sleep(self.slide_interval_seconds)
                await self._slide_window()
            except asyncio.CancelledError:
                break
            except Exception:
                # Log error but continue
                pass

    async def _slide_window(self) -> None:
        """Slide the event window."""
        async with self._lock:
            now = datetime.now()

            # Check if current window has expired
            if now > self._current_window.window_end:
                # Create new window
                self._current_window = self._create_window()
                self._windows.append(self._current_window)

                # Keep only recent windows
                max_windows = max(1, self.window_size_seconds // self.slide_interval_seconds)
                if len(self._windows) > max_windows * 2:
                    self._windows = self._windows[-max_windows:]

    def get_active_patterns(self) -> list[PatternRule]:
        """Get all active pattern rules."""
        return [r for r in self._rules.values() if r.enabled]

    def get_recent_matches(self, limit: int = 100) -> list[PatternMatch]:
        """Get recent pattern matches."""
        return self._completed_matches[-limit:]

    def get_partial_matches(self) -> dict[str, list[PartialMatch]]:
        """Get current partial matches."""
        return dict(self._partial_matches)

    def get_window_stats(self) -> dict[str, Any]:
        """Get event window statistics."""
        return {
            "current_window_events": self._current_window.event_count,
            "window_count": len(self._windows),
            "window_size_seconds": self.window_size_seconds,
            "slide_interval_seconds": self.slide_interval_seconds,
            "current_window_start": self._current_window.window_start.isoformat(),
            "current_window_end": self._current_window.window_end.isoformat(),
        }

    def get_metrics(self) -> dict[str, Any]:
        """Get CEP engine metrics."""
        return {
            **self._metrics,
            "active_rules": len([r for r in self._rules.values() if r.enabled]),
            "total_rules": len(self._rules),
            "partial_match_groups": len(self._partial_matches),
            "completed_matches": len(self._completed_matches),
            **self.get_window_stats(),
        }

    async def reset(self) -> None:
        """Reset the CEP engine state."""
        async with self._lock:
            self._current_window = self._create_window()
            self._windows = [self._current_window]
            self._partial_matches.clear()
            self._completed_matches.clear()


# Pattern DSL Builder
class PatternBuilder:
    """
    Fluent builder for creating CEP patterns.

    Usage:
        pattern = (
            PatternBuilder("my-pattern")
            .named("My Pattern")
            .matching_event("overload")
            .where("severity", "equals", "critical")
            .followed_by_event("protection_trip")
            .within_seconds(30)
            .min_occurrences(2)
            .emit_as("cascading_failure")
            .build()
        )
    """

    def __init__(self, rule_id: str):
        """Initialize the pattern builder."""
        self._rule_id = rule_id
        self._name = ""
        self._description = ""
        self._enabled = True
        self._priority = 5
        self._event_types: list[str] = []
        self._conditions: list[PatternCondition] = []
        self._sequence_operator = PatternOperator.AND
        self._min_occurrences = 1
        self._action = "emit"
        self._output_event_type = "pattern_match"
        self._properties: dict[str, Any] = {}

    def named(self, name: str) -> "PatternBuilder":
        """Set the pattern name."""
        self._name = name
        return self

    def described_as(self, description: str) -> "PatternBuilder":
        """Set the pattern description."""
        self._description = description
        return self

    def with_priority(self, priority: int) -> "PatternBuilder":
        """Set the pattern priority."""
        self._priority = priority
        return self

    def matching_event(self, event_type: str) -> "PatternBuilder":
        """Add an event type to match."""
        self._event_types.append(event_type)
        return self

    def where(self, field: str, operator: str, value: Any) -> "PatternBuilder":
        """Add a condition."""
        self._conditions.append(PatternCondition(field=field, operator=operator, value=value))
        return self

    def followed_by_event(self, event_type: str) -> "PatternBuilder":
        """Add a followed-by event."""
        self._event_types.append(event_type)
        self._sequence_operator = PatternOperator.FOLLOWED_BY
        return self

    def or_event(self, event_type: str) -> "PatternBuilder":
        """Add an OR event."""
        self._event_types.append(event_type)
        self._sequence_operator = PatternOperator.OR
        return self

    def min_occurrences(self, count: int) -> "PatternBuilder":
        """Set minimum occurrences for the pattern."""
        self._min_occurrences = count
        return self

    def within_seconds(self, seconds: int) -> "PatternBuilder":
        """Set time constraint (note: handled by CEP window)."""
        self._properties["time_constraint_seconds"] = seconds
        return self

    def emit_as(self, event_type: str) -> "PatternBuilder":
        """Set output event type."""
        self._output_event_type = event_type
        self._action = "emit"
        return self

    def suppress(self) -> "PatternBuilder":
        """Set action to suppress matching events."""
        self._action = "suppress"
        return self

    def escalate(self) -> "PatternBuilder":
        """Set action to escalate matching events."""
        self._action = "escalate"
        return self

    def with_property(self, key: str, value: Any) -> "PatternBuilder":
        """Add an output property."""
        self._properties[key] = value
        return self

    def disabled(self) -> "PatternBuilder":
        """Create the pattern as disabled."""
        self._enabled = False
        return self

    def build(self) -> PatternRule:
        """Build the pattern rule."""
        return PatternRule(
            rule_id=self._rule_id,
            name=self._name or self._rule_id,
            description=self._description,
            enabled=self._enabled,
            priority=self._priority,
            event_types=self._event_types,
            conditions=self._conditions,
            sequence_operator=self._sequence_operator,
            min_occurrences=self._min_occurrences,
            action=self._action,
            output_event_type=self._output_event_type,
            properties=self._properties,
        )
