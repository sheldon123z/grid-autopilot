"""Quality reporter for data ingestion.

Generates and publishes quality reports.
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class QualityReport(BaseModel):
    """Quality report for ingested data."""

    report_id: str = Field(description="Unique report ID")
    source_id: str = Field(description="Data source ID")
    period_start: datetime = Field(description="Report period start")
    period_end: datetime = Field(description="Report period end")
    total_points: int = Field(default=0, description="Total points processed")
    valid_points: int = Field(default=0, description="Valid points")
    invalid_points: int = Field(default=0, description="Invalid points")
    quality_score: float = Field(default=1.0, description="Overall quality score (0-1)")
    issues: list[dict[str, Any]] = Field(default_factory=list, description="Quality issues")
    created_at: datetime = Field(default_factory=datetime.now, description="Report creation time")


class QualityReporter:
    """Generates and manages quality reports."""

    def __init__(self):
        """Initialize the quality reporter."""
        self._reports: list[QualityReport] = []

    def create_report(
        self,
        source_id: str,
        period_start: datetime,
        period_end: datetime,
        total_points: int = 0,
        valid_points: int = 0,
        issues: list[dict[str, Any]] | None = None,
    ) -> QualityReport:
        """Create a quality report.

        Args:
            source_id: Data source ID
            period_start: Report period start
            period_end: Report period end
            total_points: Total points processed
            valid_points: Valid points count
            issues: List of quality issues

        Returns:
            Generated quality report
        """
        invalid_points = total_points - valid_points
        quality_score = valid_points / total_points if total_points > 0 else 1.0

        report = QualityReport(
            report_id=f"QR-{source_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            source_id=source_id,
            period_start=period_start,
            period_end=period_end,
            total_points=total_points,
            valid_points=valid_points,
            invalid_points=invalid_points,
            quality_score=quality_score,
            issues=issues or [],
        )

        self._reports.append(report)
        return report

    def get_reports(self, source_id: str | None = None) -> list[QualityReport]:
        """Get quality reports.

        Args:
            source_id: Optional filter by source ID

        Returns:
            List of quality reports
        """
        if source_id:
            return [r for r in self._reports if r.source_id == source_id]
        return self._reports
