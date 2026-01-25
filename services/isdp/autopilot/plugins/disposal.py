"""Disposal Skill Plugin.

This skill handles ticket draft generation, linked notifications,
and parameter suggestions with risk alerts.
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


class DisposalSkill(SkillPlugin):
    """Skill for disposal actions and ticket management.

    Handles:
    - Ticket draft generation (connects to ticket-gen)
    - Linked notification push
    - Parameter suggestions and risk alerts
    """

    def __init__(self) -> None:
        super().__init__(
            name="disposal",
            description="Disposal actions, ticket generation, and notification management",
            version="1.0.0",
        )

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute disposal skill.

        Supported operations:
        - generate_ticket: Generate a work ticket draft
        - send_notification: Send notification to relevant parties
        - suggest_parameters: Suggest disposal parameters
        - assess_disposal_risk: Assess risk of disposal action
        - create_action_plan: Create comprehensive action plan

        Args:
            context: Execution context with operation and data.

        Returns:
            SkillResult with disposal outcome.
        """
        operation = context.input_data.get("operation", "generate_ticket")

        try:
            if operation == "generate_ticket":
                return await self._generate_ticket(context)
            elif operation == "send_notification":
                return await self._send_notification(context)
            elif operation == "suggest_parameters":
                return await self._suggest_parameters(context)
            elif operation == "assess_disposal_risk":
                return await self._assess_disposal_risk(context)
            elif operation == "create_action_plan":
                return await self._create_action_plan(context)
            else:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Unknown operation: {operation}",
                )
        except Exception as e:
            logger.error(f"Disposal error: {e}")
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
            )

    async def _generate_ticket(self, context: SkillContext) -> SkillResult:
        """Generate a work ticket draft."""
        # Extract diagnosis info if available
        diagnosis = context.input_data.get("diagnosis", {})
        equipment_ids = context.input_data.get("equipment_ids", [])
        title = context.input_data.get("title", "")
        description = context.input_data.get("description", "")
        priority = context.input_data.get("priority", "medium")

        # Auto-generate title if not provided
        if not title:
            if diagnosis:
                root_cause = diagnosis.get("root_cause", "")
                title = f"Maintenance: {root_cause}" if root_cause else "Work Order"
            else:
                title = "Work Order"

        # Auto-generate description from diagnosis
        if not description and diagnosis:
            desc_parts = []
            if diagnosis.get("root_cause"):
                desc_parts.append(f"Issue: {diagnosis['root_cause']}")
            if diagnosis.get("affected_equipment"):
                desc_parts.append(
                    f"Affected Equipment: {', '.join(diagnosis['affected_equipment'])}"
                )
            if diagnosis.get("recommendations"):
                desc_parts.append(
                    "Recommended Actions:\n- " + "\n- ".join(diagnosis["recommendations"][:3])
                )
            description = "\n\n".join(desc_parts) or "No details available"

        ticket_draft = {
            "ticket_id": f"TKT-{uuid4().hex[:8].upper()}",
            "status": "draft",
            "title": title,
            "description": description,
            "priority": priority,
            "equipment_ids": equipment_ids or diagnosis.get("affected_equipment", []),
            "created_at": datetime.utcnow().isoformat(),
            "source": "autopilot",
            "diagnosis_id": diagnosis.get("diagnosis_id"),
        }

        # Assess risk for the ticket
        risk_assessment = await self._assess_ticket_risk(ticket_draft, context)
        ticket_draft["risk_assessment"] = risk_assessment

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"ticket_draft": ticket_draft},
            message=f"Generated ticket draft: {ticket_draft['title']}",
            artifacts=[{"type": "ticket_draft", "id": ticket_draft["ticket_id"]}],
        )

    async def _send_notification(self, context: SkillContext) -> SkillResult:
        """Send notification to relevant parties."""
        notification_type = context.input_data.get("notification_type", "info")
        recipients = context.input_data.get("recipients", [])
        message = context.input_data.get("message", "")
        related_ticket = context.input_data.get("ticket_id")

        if not message:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="Notification message required",
            )

        notification = {
            "notification_id": f"NOTIF-{uuid4().hex[:8].upper()}",
            "type": notification_type,
            "recipients": recipients or ["default_operator"],
            "message": message,
            "related_ticket": related_ticket,
            "sent_at": datetime.utcnow().isoformat(),
            "status": "sent",  # In production, this would be actual send status
        }

        # In production, would integrate with actual notification service
        logger.info(f"Notification sent: {notification['notification_id']}")

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"notification": notification},
            message=f"Notification sent to {len(notification['recipients'])} recipients",
            artifacts=[{"type": "notification", "id": notification["notification_id"]}],
        )

    async def _suggest_parameters(self, context: SkillContext) -> SkillResult:
        """Suggest parameters for disposal actions."""
        disposal_type = context.input_data.get("disposal_type", "maintenance")
        context.input_data.get("equipment_type", "")
        diagnosis = context.input_data.get("diagnosis", {})

        # Default parameter suggestions based on disposal type
        suggestions = {
            "maintenance": {
                "duration_hours": 4,
                "personnel_required": 2,
                "safety_measures": ["isolation", "lockout_tagout", "grounding"],
                "tools_required": ["multimeter", "insulation_tester", "safety_equipment"],
                "optimal_time": "off_peak_hours",
            },
            "repair": {
                "duration_hours": 8,
                "personnel_required": 3,
                "safety_measures": [
                    "isolation",
                    "lockout_tagout",
                    "grounding",
                    "confined_space_permit",
                ],
                "tools_required": [
                    "repair_kit",
                    "spare_parts",
                    "lifting_equipment",
                    "safety_equipment",
                ],
                "optimal_time": "scheduled_outage",
            },
            "inspection": {
                "duration_hours": 2,
                "personnel_required": 1,
                "safety_measures": ["ppe", "area_clearance"],
                "tools_required": ["inspection_checklist", "camera", "multimeter"],
                "optimal_time": "any",
            },
            "replacement": {
                "duration_hours": 12,
                "personnel_required": 4,
                "safety_measures": [
                    "full_isolation",
                    "lockout_tagout",
                    "grounding",
                    "crane_safety",
                ],
                "tools_required": ["crane", "heavy_equipment", "new_component", "safety_equipment"],
                "optimal_time": "planned_outage",
            },
        }

        params = suggestions.get(disposal_type, suggestions["maintenance"])

        # Adjust based on diagnosis severity if available
        severity = diagnosis.get("severity", "low")
        if severity in ["critical", "high"]:
            params["priority"] = "high"
            params["expedited"] = True

        # Add risk-based recommendations
        params["risk_notes"] = []
        if severity == "critical":
            params["risk_notes"].append("Critical severity - expedite action")
        if diagnosis.get("affected_equipment"):
            affected_count = len(diagnosis["affected_equipment"])
            if affected_count > 3:
                params["risk_notes"].append(f"Multiple equipment affected ({affected_count})")

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "suggested_parameters": params,
                "disposal_type": disposal_type,
            },
            message=f"Generated parameter suggestions for {disposal_type}",
        )

    async def _assess_disposal_risk(self, context: SkillContext) -> SkillResult:
        """Assess risk of disposal action."""
        equipment_ids = context.input_data.get("equipment_ids", [])
        disposal_type = context.input_data.get("disposal_type", "maintenance")
        scheduled_time = context.input_data.get("scheduled_time")

        risk_factors = []
        risk_score = 0.2  # Base risk

        # Equipment count risk
        if len(equipment_ids) > 3:
            risk_factors.append("Multiple equipment involved")
            risk_score += 0.15

        # Disposal type risk
        high_risk_types = ["replacement", "repair", "hot_work"]
        if disposal_type in high_risk_types:
            risk_factors.append(f"High-risk operation type: {disposal_type}")
            risk_score += 0.25

        # Time-based risk
        if scheduled_time:
            # Check if during peak hours (simplified)
            risk_factors.append("Check scheduled time against peak hours")
            risk_score += 0.1

        # Determine risk level
        if risk_score >= 0.7:
            risk_level = "critical"
        elif risk_score >= 0.5:
            risk_level = "high"
        elif risk_score >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"

        risk_assessment = {
            "risk_level": risk_level,
            "risk_score": min(risk_score, 1.0),
            "risk_factors": risk_factors,
            "requires_approval": risk_level in ["critical", "high"],
            "mitigations": self._suggest_mitigations(risk_factors),
            "assessed_at": datetime.utcnow().isoformat(),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"risk_assessment": risk_assessment},
            message=f"Risk level: {risk_level} (score: {risk_score:.2f})",
        )

    async def _create_action_plan(self, context: SkillContext) -> SkillResult:
        """Create a comprehensive action plan."""
        diagnosis = context.input_data.get("diagnosis", {})
        disposal_type = context.input_data.get("disposal_type", "maintenance")

        # Get parameter suggestions
        params_result = await self._suggest_parameters(context)
        params = params_result.data.get("suggested_parameters", {})

        # Get risk assessment
        risk_result = await self._assess_disposal_risk(context)
        risk = risk_result.data.get("risk_assessment", {})

        action_plan = {
            "plan_id": f"ACTION-{uuid4().hex[:8].upper()}",
            "disposal_type": disposal_type,
            "affected_equipment": diagnosis.get("affected_equipment", []),
            "steps": [
                {
                    "step": 1,
                    "action": "Pre-work safety briefing",
                    "duration_minutes": 30,
                    "responsible": "team_lead",
                },
                {
                    "step": 2,
                    "action": "Equipment isolation and lockout",
                    "duration_minutes": 45,
                    "responsible": "operator",
                },
                {
                    "step": 3,
                    "action": f"Perform {disposal_type}",
                    "duration_minutes": params.get("duration_hours", 4) * 60,
                    "responsible": "technician",
                },
                {
                    "step": 4,
                    "action": "Testing and verification",
                    "duration_minutes": 60,
                    "responsible": "technician",
                },
                {
                    "step": 5,
                    "action": "Restoration and documentation",
                    "duration_minutes": 30,
                    "responsible": "team_lead",
                },
            ],
            "resource_requirements": {
                "personnel": params.get("personnel_required", 2),
                "tools": params.get("tools_required", []),
                "safety_measures": params.get("safety_measures", []),
            },
            "risk_assessment": risk,
            "created_at": datetime.utcnow().isoformat(),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"action_plan": action_plan},
            message=f"Created action plan with {len(action_plan['steps'])} steps",
            artifacts=[{"type": "action_plan", "id": action_plan["plan_id"]}],
        )

    async def _assess_ticket_risk(
        self,
        ticket: dict[str, Any],
        context: SkillContext,
    ) -> dict[str, Any]:
        """Assess risk for a ticket."""
        risk_factors = []
        risk_score = 0.1

        # Priority-based risk
        if ticket.get("priority") == "high":
            risk_factors.append("High priority ticket")
            risk_score += 0.2

        # Equipment count risk
        equipment = ticket.get("equipment_ids", [])
        if len(equipment) > 3:
            risk_factors.append(f"Multiple equipment ({len(equipment)})")
            risk_score += 0.15

        return {
            "risk_level": "high" if risk_score > 0.4 else "medium" if risk_score > 0.2 else "low",
            "risk_score": risk_score,
            "risk_factors": risk_factors,
        }

    def _suggest_mitigations(self, risk_factors: list[str]) -> list[str]:
        """Suggest mitigations for risk factors."""
        mitigations = []

        for factor in risk_factors:
            if "Multiple equipment" in factor:
                mitigations.append("Coordinate with dispatch center")
                mitigations.append("Ensure backup paths available")
            if "High-risk operation" in factor:
                mitigations.append("Ensure experienced personnel on-site")
                mitigations.append("Have emergency procedures ready")
            if "peak hours" in factor.lower():
                mitigations.append("Consider rescheduling to off-peak")
                mitigations.append("Notify affected customers in advance")

        return mitigations or ["Standard safety procedures apply"]
