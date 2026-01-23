"""
Data models for technical debt tracking.

This module defines the core data structures for representing and tracking
technical debt items, snapshots, and related metrics.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import Field

from shared.models.base import GridBaseModel


class DebtSeverity(str, Enum):
    """Severity levels for technical debt items."""

    CRITICAL = "critical"  # Must fix immediately (security, data loss risk)
    HIGH = "high"  # Fix within sprint
    MEDIUM = "medium"  # Fix within month
    LOW = "low"  # Nice to have
    INFO = "info"  # For tracking only


class DebtCategory(str, Enum):
    """Categories of technical debt."""

    COMPLEXITY = "complexity"  # High cyclomatic complexity
    CODE_SMELL = "code_smell"  # Code smells detected by linters
    DEAD_CODE = "dead_code"  # Unused code (vulture)
    DEPRECATED_API = "deprecated_api"  # Deprecated patterns/APIs
    DEPENDENCY = "dependency"  # Outdated or vulnerable dependencies
    TODO_MARKER = "todo_marker"  # TODO/FIXME/HACK comments
    DUPLICATION = "duplication"  # Code duplication
    TYPE_SAFETY = "type_safety"  # Missing type hints
    TEST_COVERAGE = "test_coverage"  # Low test coverage areas
    SECURITY = "security"  # Security issues from bandit/trivy


class EffortEstimate(str, Enum):
    """Effort estimate for fixing debt items."""

    XS = "XS"  # < 1 hour
    S = "S"  # 1-4 hours
    M = "M"  # 4-8 hours (1 day)
    L = "L"  # 1-3 days
    XL = "XL"  # > 3 days


class DebtStatus(str, Enum):
    """Status of a debt item."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    WONTFIX = "wontfix"


class DebtItem(GridBaseModel):
    """
    Technical debt item representing a single issue in the codebase.

    Tracks location, severity, category, and optional LLM analysis.
    """

    # Location
    file_path: str = Field(
        ...,
        description="Path to the file containing the debt",
    )
    line_start: int = Field(
        ...,
        ge=1,
        description="Starting line number",
    )
    line_end: Optional[int] = Field(
        default=None,
        ge=1,
        description="Ending line number (optional)",
    )

    # Classification
    category: DebtCategory = Field(
        ...,
        description="Category of technical debt",
    )
    severity: DebtSeverity = Field(
        default=DebtSeverity.MEDIUM,
        description="Severity level",
    )
    title: str = Field(
        ...,
        max_length=255,
        description="Short title describing the debt",
    )
    description: str = Field(
        default="",
        description="Detailed description of the issue",
    )
    code_snippet: Optional[str] = Field(
        default=None,
        description="Relevant code snippet",
    )

    # Effort and priority
    effort_estimate: EffortEstimate = Field(
        default=EffortEstimate.M,
        description="Estimated effort to fix",
    )
    priority_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Computed priority score (0-100)",
    )

    # LLM Analysis fields
    llm_analysis: Optional[str] = Field(
        default=None,
        description="LLM-generated analysis of the debt",
    )
    llm_fix_suggestion: Optional[str] = Field(
        default=None,
        description="LLM-generated fix suggestion",
    )
    auto_fixable: bool = Field(
        default=False,
        description="Whether this can be safely auto-fixed",
    )

    # Tracking fields
    first_detected: datetime = Field(
        default_factory=datetime.now,
        description="When this debt was first detected",
    )
    last_detected: datetime = Field(
        default_factory=datetime.now,
        description="When this debt was last seen",
    )
    detection_count: int = Field(
        default=1,
        ge=1,
        description="Number of times this debt has been detected",
    )
    status: DebtStatus = Field(
        default=DebtStatus.OPEN,
        description="Current status",
    )
    resolved_at: Optional[datetime] = Field(
        default=None,
        description="When this debt was resolved",
    )
    resolved_by: Optional[str] = Field(
        default=None,
        description="Who resolved this debt",
    )
    resolution_pr: Optional[str] = Field(
        default=None,
        description="PR that resolved this debt",
    )

    # Tool metadata
    detector: str = Field(
        default="",
        description="Tool that detected this debt (e.g., radon, ruff)",
    )
    rule_id: Optional[str] = Field(
        default=None,
        description="Rule ID from the detection tool",
    )

    def get_location_key(self) -> str:
        """Get a unique key based on location for deduplication."""
        # Handle both enum and string values (due to use_enum_values=True)
        cat = self.category.value if hasattr(self.category, 'value') else self.category
        return f"{self.file_path}:{self.line_start}:{cat}"


class DebtSnapshot(GridBaseModel):
    """
    Snapshot of technical debt state at a point in time.

    Used for tracking trends and generating reports.
    """

    # Identification
    commit_sha: str = Field(
        ...,
        max_length=40,
        description="Git commit SHA for this snapshot",
    )
    branch: str = Field(
        default="main",
        description="Git branch name",
    )

    # Summary statistics
    total_items: int = Field(
        default=0,
        ge=0,
        description="Total number of debt items",
    )
    items_by_severity: dict[str, int] = Field(
        default_factory=dict,
        description="Count of items by severity level",
    )
    items_by_category: dict[str, int] = Field(
        default_factory=dict,
        description="Count of items by category",
    )

    # Health metrics
    health_score: float = Field(
        default=100.0,
        ge=0.0,
        le=100.0,
        description="Overall codebase health score (0-100)",
    )
    trend: str = Field(
        default="stable",
        description="Trend direction: improving, stable, degrading",
    )

    # Debt items
    items: list[DebtItem] = Field(
        default_factory=list,
        description="List of all debt items in this snapshot",
    )

    # Comparison with previous
    new_items: int = Field(
        default=0,
        description="Number of new items since last snapshot",
    )
    resolved_items: int = Field(
        default=0,
        description="Number of items resolved since last snapshot",
    )

    def calculate_statistics(self) -> None:
        """Calculate summary statistics from items list."""
        self.total_items = len(self.items)

        # Count by severity (handle both enum and string values)
        self.items_by_severity = {}
        for item in self.items:
            sev = item.severity.value if hasattr(item.severity, 'value') else item.severity
            self.items_by_severity[sev] = self.items_by_severity.get(sev, 0) + 1

        # Count by category (handle both enum and string values)
        self.items_by_category = {}
        for item in self.items:
            cat = item.category.value if hasattr(item.category, 'value') else item.category
            self.items_by_category[cat] = self.items_by_category.get(cat, 0) + 1

        # Calculate health score
        self.health_score = self._calculate_health_score()

    def _calculate_health_score(self) -> float:
        """
        Calculate overall health score based on debt items.

        Higher score = healthier codebase (less debt).
        Score is normalized relative to total items count.
        """
        if not self.items:
            return 100.0

        # Severity weights (use string keys since use_enum_values=True)
        severity_weights = {
            "critical": 10,
            "high": 5,
            "medium": 2,
            "low": 1,
            "info": 0.5,
        }

        def get_sev(item):
            return item.severity.value if hasattr(item.severity, 'value') else item.severity

        total_weight = sum(
            severity_weights.get(get_sev(item), 1) for item in self.items
        )

        # Calculate average weight per item
        avg_weight = total_weight / len(self.items)

        # Maximum average weight is 10 (all critical), minimum is 0.5 (all info)
        # Normalize: avg_weight of 3 (mostly medium) maps to ~50% health
        # Scale factor: 100 / (max_avg_weight * 2) where max_avg_weight ~ 5 for mixed severity
        # Health = 100 - (avg_weight / 5 * 100) = 100 - avg_weight * 20
        # But also consider critical/high counts separately for safety factor

        # Get critical and high counts
        critical_count = self.items_by_severity.get("critical", 0)
        high_count = self.items_by_severity.get("high", 0)

        # Base score from average severity (0-60 points)
        # avg_weight of 0.5 (all info) = 60, avg_weight of 5 (all high) = 0
        base_score = max(0.0, 60.0 - (avg_weight - 0.5) * 13.33)

        # Bonus for low critical/high issues (0-40 points)
        # 0 critical & 0 high = +40, each critical = -5, each high = -1
        safety_penalty = min(40.0, critical_count * 5 + high_count * 0.5)
        safety_score = max(0.0, 40.0 - safety_penalty)

        score = base_score + safety_score
        return round(min(100.0, max(0.0, score)), 2)
