"""
Violation models for verification results.

Represents detected violations and aggregated reports.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field

from .rule import RuleSeverity


class Violation(BaseModel):
    """A single rule violation."""

    rule_id: str = Field(..., description="ID of violated rule")
    rule_name: str = Field(..., description="Name of violated rule")
    severity: RuleSeverity = Field(..., description="Violation severity")
    message: str = Field(..., description="Violation message")
    location: Optional[str] = Field(
        None, description="Location in document/sequence (e.g., 'step 3')"
    )
    context: dict[str, Any] = Field(default_factory=dict, description="Relevant context")
    suggestion: Optional[str] = Field(None, description="Suggested corrective action")
    regulation_ref: Optional[str] = Field(None, description="Reference to regulation")
    detected_at: datetime = Field(default_factory=datetime.utcnow)

    def to_display(self) -> str:
        """Format for display to user."""
        severity_icon = {
            RuleSeverity.CRITICAL: "[!]",
            RuleSeverity.WARNING: "[?]",
            RuleSeverity.INFO: "[i]",
        }.get(self.severity, "[-]")

        parts = [f"{severity_icon} {self.message}"]

        if self.location:
            parts.append(f"  Location: {self.location}")

        if self.suggestion:
            parts.append(f"  Suggestion: {self.suggestion}")

        if self.regulation_ref:
            parts.append(f"  Reference: {self.regulation_ref}")

        return "\n".join(parts)


class ViolationReport(BaseModel):
    """Aggregated report of all violations from a verification check."""

    ticket_id: Optional[str] = Field(None, description="ID of verified ticket/plan")
    verification_type: str = Field(..., description="Type of verification performed")
    passed: bool = Field(..., description="Whether overall verification passed")
    violations: list[Violation] = Field(default_factory=list, description="All detected violations")
    critical_count: int = Field(0, description="Number of critical violations")
    warning_count: int = Field(0, description="Number of warnings")
    info_count: int = Field(0, description="Number of informational items")
    checked_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def __init__(self, **data):
        super().__init__(**data)
        # Auto-calculate counts
        self.critical_count = sum(1 for v in self.violations if v.severity == RuleSeverity.CRITICAL)
        self.warning_count = sum(1 for v in self.violations if v.severity == RuleSeverity.WARNING)
        self.info_count = sum(1 for v in self.violations if v.severity == RuleSeverity.INFO)

        # Passed if no critical violations
        if "passed" not in data:
            self.passed = self.critical_count == 0

    def get_critical_violations(self) -> list[Violation]:
        """Get only critical violations."""
        return [v for v in self.violations if v.severity == RuleSeverity.CRITICAL]

    def get_warnings(self) -> list[Violation]:
        """Get only warning violations."""
        return [v for v in self.violations if v.severity == RuleSeverity.WARNING]

    def to_summary(self) -> str:
        """Generate summary string."""
        status = "PASSED" if self.passed else "FAILED"
        lines = [
            f"Verification Result: {status}",
            f"Critical: {self.critical_count}, Warnings: {self.warning_count}, Info: {self.info_count}",
        ]

        if self.critical_count > 0:
            lines.append("\nCritical Issues:")
            for v in self.get_critical_violations():
                lines.append(f"  - {v.message}")

        if self.warning_count > 0:
            lines.append("\nWarnings:")
            for v in self.get_warnings():
                lines.append(f"  - {v.message}")

        return "\n".join(lines)

    def to_dict_for_api(self) -> dict:
        """Convert to dictionary suitable for API response."""
        return {
            "ticket_id": self.ticket_id,
            "verification_type": self.verification_type,
            "passed": self.passed,
            "summary": {
                "critical": self.critical_count,
                "warnings": self.warning_count,
                "info": self.info_count,
            },
            "violations": [
                {
                    "severity": v.severity.value,
                    "message": v.message,
                    "location": v.location,
                    "suggestion": v.suggestion,
                    "regulation_ref": v.regulation_ref,
                }
                for v in self.violations
            ],
        }
