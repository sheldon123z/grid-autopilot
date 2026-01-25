"""Review Skill Plugin.

This skill handles cruise report generation, event timelines,
and experience documentation.
"""

import logging
from datetime import datetime
from typing import Any
from uuid import uuid4

from .base import (
    SkillContext,
    SkillPlugin,
    SkillResult,
    SkillStatus,
)

logger = logging.getLogger(__name__)


class ReviewSkill(SkillPlugin):
    """Skill for review and documentation.

    Handles:
    - Cruise report generation
    - Key event timeline creation
    - Experience documentation to knowledge base
    """

    def __init__(self) -> None:
        super().__init__(
            name="review",
            description="Cruise report generation, timeline creation, and experience documentation",
            version="1.0.0",
        )

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute review skill.

        Supported operations:
        - generate_report: Generate cruise report
        - create_timeline: Create event timeline
        - document_experience: Document experience to knowledge base
        - generate_summary: Generate executive summary
        - export_report: Export report to various formats

        Args:
            context: Execution context with operation and data.

        Returns:
            SkillResult with review outcome.
        """
        operation = context.input_data.get("operation", "generate_report")

        try:
            if operation == "generate_report":
                return await self._generate_report(context)
            elif operation == "create_timeline":
                return await self._create_timeline(context)
            elif operation == "document_experience":
                return await self._document_experience(context)
            elif operation == "generate_summary":
                return await self._generate_summary(context)
            elif operation == "export_report":
                return await self._export_report(context)
            else:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Unknown operation: {operation}",
                )
        except Exception as e:
            logger.error(f"Review error: {e}")
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
            )

    async def _generate_report(self, context: SkillContext) -> SkillResult:
        """Generate cruise report."""
        # Gather data from context
        diagnosis = context.input_data.get("diagnosis", {})
        action_plan = context.input_data.get("action_plan", {})
        execution_traces = context.input_data.get("execution_traces", [])
        metrics = context.input_data.get("metrics", {})
        task = context.input_data.get("task", {})

        report_id = f"RPT-{uuid4().hex[:8].upper()}"
        now = datetime.utcnow()

        # Build report sections
        report = {
            "report_id": report_id,
            "title": f"Cruise Report - {now.strftime('%Y-%m-%d %H:%M')}",
            "generated_at": now.isoformat(),
            "task_info": {
                "task_id": task.get("id", "N/A"),
                "task_type": task.get("task_type", "N/A"),
                "title": task.get("title", "Autonomous Cruise"),
            },
            "sections": [],
        }

        # Executive Summary
        report["sections"].append(
            {
                "title": "Executive Summary",
                "content": self._generate_executive_summary(diagnosis, metrics),
            }
        )

        # Findings
        if diagnosis:
            findings_section = {
                "title": "Findings",
                "content": "",
                "subsections": [],
            }

            if diagnosis.get("root_cause"):
                findings_section["subsections"].append(
                    {
                        "title": "Root Cause",
                        "content": diagnosis["root_cause"],
                    }
                )

            if diagnosis.get("fault_hypotheses"):
                hypotheses_content = "\n".join(
                    [
                        f"- {h.get('hypothesis', 'N/A')} (confidence: {h.get('confidence', 0):.0%})"
                        for h in diagnosis["fault_hypotheses"]
                    ]
                )
                findings_section["subsections"].append(
                    {
                        "title": "Hypotheses",
                        "content": hypotheses_content,
                    }
                )

            if diagnosis.get("affected_equipment"):
                findings_section["subsections"].append(
                    {
                        "title": "Affected Equipment",
                        "content": ", ".join(diagnosis["affected_equipment"]),
                    }
                )

            report["sections"].append(findings_section)

        # Recommendations
        recommendations = diagnosis.get("recommendations", [])
        if action_plan:
            recommendations.extend(
                [
                    f"Action Step: {step.get('action', 'N/A')}"
                    for step in action_plan.get("steps", [])[:3]
                ]
            )

        if recommendations:
            report["sections"].append(
                {
                    "title": "Recommendations",
                    "content": "\n".join([f"- {r}" for r in recommendations]),
                }
            )

        # Execution Summary
        if execution_traces:
            execution_section = {
                "title": "Execution Summary",
                "content": "",
                "subsections": [],
            }

            tool_stats = self._calculate_tool_stats(execution_traces)
            execution_section["subsections"].append(
                {
                    "title": "Tool Execution Statistics",
                    "content": f"Total tools executed: {tool_stats['total']}\n"
                    f"Successful: {tool_stats['successful']}\n"
                    f"Failed: {tool_stats['failed']}\n"
                    f"Average duration: {tool_stats['avg_duration_ms']:.0f}ms",
                }
            )

            report["sections"].append(execution_section)

        # Metrics
        if metrics:
            report["sections"].append(
                {
                    "title": "Metrics",
                    "content": self._format_metrics(metrics),
                }
            )

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"report": report},
            message=f"Generated report: {report['title']}",
            artifacts=[{"type": "report", "id": report_id}],
        )

    async def _create_timeline(self, context: SkillContext) -> SkillResult:
        """Create event timeline."""
        events = context.input_data.get("events", [])
        execution_traces = context.input_data.get("execution_traces", [])
        start_time = context.input_data.get("start_time")
        end_time = context.input_data.get("end_time")

        timeline_events = []

        # Add execution traces as events
        for trace in execution_traces:
            if isinstance(trace, dict) and trace.get("started_at"):
                timeline_events.append(
                    {
                        "timestamp": trace["started_at"],
                        "event_type": "tool_execution",
                        "title": f"Executed: {trace.get('tool_name', 'unknown')}",
                        "details": {
                            "status": trace.get("status", "unknown"),
                            "duration_ms": trace.get("duration_ms", 0),
                        },
                    }
                )

        # Add custom events
        for event in events:
            if isinstance(event, dict):
                timeline_events.append(
                    {
                        "timestamp": event.get("timestamp", datetime.utcnow().isoformat()),
                        "event_type": event.get("type", "custom"),
                        "title": event.get("title", "Event"),
                        "details": event.get("details", {}),
                    }
                )

        # Sort by timestamp
        timeline_events.sort(key=lambda x: x.get("timestamp", ""))

        timeline = {
            "timeline_id": f"TL-{uuid4().hex[:8].upper()}",
            "start_time": start_time
            or (timeline_events[0]["timestamp"] if timeline_events else None),
            "end_time": end_time or (timeline_events[-1]["timestamp"] if timeline_events else None),
            "events": timeline_events,
            "event_count": len(timeline_events),
            "created_at": datetime.utcnow().isoformat(),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"timeline": timeline},
            message=f"Created timeline with {len(timeline_events)} events",
            artifacts=[{"type": "timeline", "id": timeline["timeline_id"]}],
        )

    async def _document_experience(self, context: SkillContext) -> SkillResult:
        """Document experience to knowledge base."""
        diagnosis = context.input_data.get("diagnosis", {})
        report = context.input_data.get("report", {})
        lessons_learned = context.input_data.get("lessons_learned", [])
        tags = context.input_data.get("tags", [])

        # Build experience document
        experience_id = f"EXP-{uuid4().hex[:8].upper()}"

        # Auto-generate content from diagnosis and report
        content_parts = []

        if diagnosis.get("root_cause"):
            content_parts.append(f"## Issue\n{diagnosis['root_cause']}")

        if diagnosis.get("recommendations"):
            content_parts.append(
                "## Resolution\n" + "\n".join([f"- {r}" for r in diagnosis["recommendations"]])
            )

        if lessons_learned:
            content_parts.append(
                "## Lessons Learned\n" + "\n".join([f"- {lesson}" for lesson in lessons_learned])
            )

        content = "\n\n".join(content_parts) or "Experience documented without details."

        # Auto-generate tags
        auto_tags = list(tags)
        if diagnosis.get("severity"):
            auto_tags.append(f"severity:{diagnosis['severity']}")
        if diagnosis.get("affected_equipment"):
            for eq in diagnosis["affected_equipment"][:3]:
                auto_tags.append(f"equipment:{eq}")

        experience = {
            "experience_id": experience_id,
            "title": f"Experience: {diagnosis.get('root_cause', 'Cruise Event')}",
            "content": content,
            "tags": auto_tags,
            "related_diagnosis": diagnosis.get("diagnosis_id"),
            "related_report": report.get("report_id"),
            "documented_at": datetime.utcnow().isoformat(),
            "status": "pending_review",  # Needs human review before adding to KB
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"experience": experience},
            message=f"Documented experience: {experience['title']}",
            artifacts=[{"type": "experience", "id": experience_id}],
        )

    async def _generate_summary(self, context: SkillContext) -> SkillResult:
        """Generate executive summary."""
        diagnosis = context.input_data.get("diagnosis", {})
        metrics = context.input_data.get("metrics", {})
        context.input_data.get("task", {})

        summary = self._generate_executive_summary(diagnosis, metrics)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "summary": summary,
                "word_count": len(summary.split()),
            },
            message="Generated executive summary",
        )

    async def _export_report(self, context: SkillContext) -> SkillResult:
        """Export report to various formats."""
        report = context.input_data.get("report", {})
        format_type = context.input_data.get("format", "markdown")

        if not report:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="report required for export",
            )

        export_id = f"EXPORT-{uuid4().hex[:8].upper()}"

        if format_type == "markdown":
            content = self._export_to_markdown(report)
        elif format_type == "json":
            content = report
        elif format_type == "text":
            content = self._export_to_text(report)
        else:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Unsupported format: {format_type}",
            )

        export = {
            "export_id": export_id,
            "format": format_type,
            "report_id": report.get("report_id"),
            "content": content,
            "exported_at": datetime.utcnow().isoformat(),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"export": export},
            message=f"Exported report to {format_type}",
            artifacts=[{"type": "export", "id": export_id, "format": format_type}],
        )

    def _generate_executive_summary(
        self,
        diagnosis: dict[str, Any],
        metrics: dict[str, Any],
    ) -> str:
        """Generate executive summary text."""
        parts = []

        # Status overview
        severity = diagnosis.get("severity", "unknown")
        parts.append(f"Cruise completed with overall severity: {severity.upper()}.")

        # Key findings
        if diagnosis.get("root_cause"):
            parts.append(f"Primary finding: {diagnosis['root_cause']}.")

        affected = diagnosis.get("affected_equipment", [])
        if affected:
            parts.append(f"Affected equipment: {len(affected)} items identified.")

        # Metrics highlights
        if metrics:
            if "alarm_count" in metrics:
                parts.append(f"Alarms processed: {metrics['alarm_count']}.")
            if "noise_rate" in metrics:
                parts.append(f"Alarm noise rate: {metrics['noise_rate']:.1%}.")

        # Recommendations count
        recommendations = diagnosis.get("recommendations", [])
        if recommendations:
            parts.append(f"{len(recommendations)} recommendations generated.")

        return " ".join(parts)

    def _calculate_tool_stats(self, traces: list) -> dict[str, Any]:
        """Calculate tool execution statistics."""
        if not traces:
            return {
                "total": 0,
                "successful": 0,
                "failed": 0,
                "avg_duration_ms": 0,
            }

        total = len(traces)
        successful = sum(1 for t in traces if isinstance(t, dict) and t.get("status") == "success")
        failed = sum(1 for t in traces if isinstance(t, dict) and t.get("status") == "failure")
        durations = [t.get("duration_ms", 0) for t in traces if isinstance(t, dict)]
        avg_duration = sum(durations) / len(durations) if durations else 0

        return {
            "total": total,
            "successful": successful,
            "failed": failed,
            "avg_duration_ms": avg_duration,
        }

    def _format_metrics(self, metrics: dict[str, Any]) -> str:
        """Format metrics for display."""
        lines = []
        for key, value in metrics.items():
            if isinstance(value, float):
                lines.append(f"- {key}: {value:.2f}")
            else:
                lines.append(f"- {key}: {value}")
        return "\n".join(lines) or "No metrics available."

    def _export_to_markdown(self, report: dict[str, Any]) -> str:
        """Export report to markdown format."""
        lines = [f"# {report.get('title', 'Report')}", ""]

        if report.get("generated_at"):
            lines.extend([f"*Generated: {report['generated_at']}*", ""])

        task_info = report.get("task_info", {})
        if task_info:
            lines.extend(
                [
                    "## Task Information",
                    f"- **Task ID:** {task_info.get('task_id', 'N/A')}",
                    f"- **Type:** {task_info.get('task_type', 'N/A')}",
                    f"- **Title:** {task_info.get('title', 'N/A')}",
                    "",
                ]
            )

        for section in report.get("sections", []):
            lines.extend([f"## {section.get('title', 'Section')}", ""])

            if section.get("content"):
                lines.extend([section["content"], ""])

            for subsection in section.get("subsections", []):
                lines.extend(
                    [
                        f"### {subsection.get('title', 'Subsection')}",
                        "",
                        subsection.get("content", ""),
                        "",
                    ]
                )

        return "\n".join(lines)

    def _export_to_text(self, report: dict[str, Any]) -> str:
        """Export report to plain text format."""
        lines = [report.get("title", "Report").upper(), "=" * 50, ""]

        if report.get("generated_at"):
            lines.extend([f"Generated: {report['generated_at']}", ""])

        for section in report.get("sections", []):
            lines.extend(
                [
                    section.get("title", "Section").upper(),
                    "-" * 30,
                    "",
                ]
            )

            if section.get("content"):
                lines.extend([section["content"], ""])

            for subsection in section.get("subsections", []):
                lines.extend(
                    [
                        f"  {subsection.get('title', 'Subsection')}:",
                        f"  {subsection.get('content', '')}",
                        "",
                    ]
                )

        return "\n".join(lines)
