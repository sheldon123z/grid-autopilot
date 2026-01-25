"""Cruise Orchestration Skill Plugin.

This skill handles cruise template management, policy configuration,
and parameterized template execution.
"""

import logging
from datetime import datetime
from uuid import uuid4

from pydantic import Field

from .base import (
    SkillConfigSchema,
    SkillContext,
    SkillPlugin,
    SkillResult,
    SkillStatus,
)

logger = logging.getLogger(__name__)


class CruiseTemplate(dict):
    """Cruise template definition."""

    pass


class CruiseConfigSchema(SkillConfigSchema):
    """Configuration schema for CruiseOrchestrationSkill."""

    frequency: str = Field(
        default="daily",
        description="Cruise frequency (hourly, daily, weekly)",
    )
    scope_regions: list[str] = Field(
        default_factory=list,
        description="Default regions to cruise",
    )
    thresholds: dict[str, float] = Field(
        default_factory=lambda: {
            "alarm_severity_min": 2,
            "risk_score_threshold": 0.5,
        },
        description="Cruise thresholds",
    )
    whitelist: list[str] = Field(
        default_factory=list,
        description="Equipment IDs to always include",
    )
    blacklist: list[str] = Field(
        default_factory=list,
        description="Equipment IDs to always exclude",
    )


class CruiseOrchestrationSkill(SkillPlugin):
    """Skill for cruise orchestration and template management.

    Handles:
    - Cruise template CRUD operations
    - Policy configuration (frequency, scope, thresholds)
    - Parameterized template execution
    """

    config_schema = CruiseConfigSchema

    def __init__(self) -> None:
        super().__init__(
            name="cruise_orchestration",
            description="Cruise orchestration, template management, and policy configuration",
            version="1.0.0",
        )
        self._templates: dict[str, CruiseTemplate] = {}
        self._init_default_templates()

    def _init_default_templates(self) -> None:
        """Initialize default cruise templates."""
        self._templates = {
            "full_cruise": CruiseTemplate(
                {
                    "id": "full_cruise",
                    "name": "Full System Cruise",
                    "description": "Comprehensive cruise of all systems",
                    "phases": ["data_fetch", "diagnosis", "hypothesis", "disposal", "review"],
                    "focus_areas": ["alarms", "tickets", "equipment_health", "energy_management"],
                    "parameters": {
                        "time_range": "-24h",
                        "alarm_severity_min": 1,
                    },
                }
            ),
            "alarm_check": CruiseTemplate(
                {
                    "id": "alarm_check",
                    "name": "Alarm Check",
                    "description": "Quick alarm status check",
                    "phases": ["data_fetch", "diagnosis"],
                    "focus_areas": ["alarms"],
                    "parameters": {
                        "time_range": "-4h",
                        "alarm_severity_min": 2,
                    },
                }
            ),
            "equipment_health": CruiseTemplate(
                {
                    "id": "equipment_health",
                    "name": "Equipment Health Check",
                    "description": "Equipment health assessment",
                    "phases": ["data_fetch", "diagnosis", "disposal"],
                    "focus_areas": ["equipment_health", "time_series"],
                    "parameters": {
                        "time_range": "-7d",
                    },
                }
            ),
        }

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute cruise orchestration skill.

        Supported operations:
        - list_templates: List available templates
        - get_template: Get a specific template
        - create_template: Create a new template
        - update_template: Update an existing template
        - delete_template: Delete a template
        - execute_template: Execute a template with parameters
        - get_policy: Get current cruise policy
        - update_policy: Update cruise policy

        Args:
            context: Execution context with operation and parameters.

        Returns:
            SkillResult with operation outcome.
        """
        operation = context.input_data.get("operation", "list_templates")

        try:
            if operation == "list_templates":
                return await self._list_templates(context)
            elif operation == "get_template":
                return await self._get_template(context)
            elif operation == "create_template":
                return await self._create_template(context)
            elif operation == "update_template":
                return await self._update_template(context)
            elif operation == "delete_template":
                return await self._delete_template(context)
            elif operation == "execute_template":
                return await self._execute_template(context)
            elif operation == "get_policy":
                return await self._get_policy(context)
            elif operation == "update_policy":
                return await self._update_policy(context)
            else:
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    error=f"Unknown operation: {operation}",
                )
        except Exception as e:
            logger.error(f"Cruise orchestration error: {e}")
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
            )

    async def _list_templates(self, context: SkillContext) -> SkillResult:
        """List available templates."""
        templates = [
            {
                "id": t["id"],
                "name": t["name"],
                "description": t["description"],
            }
            for t in self._templates.values()
        ]
        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"templates": templates},
            message=f"Found {len(templates)} templates",
        )

    async def _get_template(self, context: SkillContext) -> SkillResult:
        """Get a specific template."""
        template_id = context.input_data.get("template_id")
        if not template_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="template_id required",
            )

        template = self._templates.get(template_id)
        if not template:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Template not found: {template_id}",
            )

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"template": dict(template)},
            message=f"Retrieved template: {template['name']}",
        )

    async def _create_template(self, context: SkillContext) -> SkillResult:
        """Create a new template."""
        template_data = context.input_data.get("template", {})
        template_id = template_data.get("id") or f"template_{uuid4().hex[:8]}"

        if template_id in self._templates:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Template already exists: {template_id}",
            )

        template = CruiseTemplate(
            {
                "id": template_id,
                "name": template_data.get("name", "Untitled Template"),
                "description": template_data.get("description", ""),
                "phases": template_data.get("phases", ["data_fetch", "diagnosis"]),
                "focus_areas": template_data.get("focus_areas", []),
                "parameters": template_data.get("parameters", {}),
                "created_at": datetime.utcnow().isoformat(),
            }
        )

        self._templates[template_id] = template

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"template": dict(template)},
            message=f"Created template: {template['name']}",
            artifacts=[{"type": "template", "id": template_id}],
        )

    async def _update_template(self, context: SkillContext) -> SkillResult:
        """Update an existing template."""
        template_id = context.input_data.get("template_id")
        updates = context.input_data.get("updates", {})

        if not template_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="template_id required",
            )

        template = self._templates.get(template_id)
        if not template:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Template not found: {template_id}",
            )

        for key, value in updates.items():
            if key != "id":  # Don't allow ID changes
                template[key] = value

        template["updated_at"] = datetime.utcnow().isoformat()

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"template": dict(template)},
            message=f"Updated template: {template['name']}",
        )

    async def _delete_template(self, context: SkillContext) -> SkillResult:
        """Delete a template."""
        template_id = context.input_data.get("template_id")

        if not template_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="template_id required",
            )

        if template_id not in self._templates:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Template not found: {template_id}",
            )

        del self._templates[template_id]

        return SkillResult(
            status=SkillStatus.SUCCESS,
            message=f"Deleted template: {template_id}",
        )

    async def _execute_template(self, context: SkillContext) -> SkillResult:
        """Execute a template with parameters."""
        template_id = context.input_data.get("template_id")
        params = context.input_data.get("parameters", {})

        if not template_id:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error="template_id required",
            )

        template = self._templates.get(template_id)
        if not template:
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=f"Template not found: {template_id}",
            )

        # Merge template parameters with provided parameters
        execution_params = dict(template.get("parameters", {}))
        execution_params.update(params)

        # Apply policy filters
        config = self.get_config()
        if isinstance(config, CruiseConfigSchema):
            if config.whitelist:
                execution_params["equipment_whitelist"] = config.whitelist
            if config.blacklist:
                execution_params["equipment_blacklist"] = config.blacklist
            if config.scope_regions and "regions" not in execution_params:
                execution_params["regions"] = config.scope_regions

        # Generate execution plan
        execution_plan = {
            "execution_id": f"EXEC-{uuid4().hex[:8].upper()}",
            "template_id": template_id,
            "template_name": template["name"],
            "phases": template.get("phases", []),
            "focus_areas": template.get("focus_areas", []),
            "parameters": execution_params,
            "started_at": datetime.utcnow().isoformat(),
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={
                "execution_plan": execution_plan,
                "template": dict(template),
            },
            message=f"Prepared execution plan for: {template['name']}",
            artifacts=[{"type": "execution_plan", "id": execution_plan["execution_id"]}],
        )

    async def _get_policy(self, context: SkillContext) -> SkillResult:
        """Get current cruise policy."""
        config = self.get_config()
        policy = {
            "enabled": config.enabled,
            "frequency": config.frequency if isinstance(config, CruiseConfigSchema) else "daily",
            "scope_regions": config.scope_regions if isinstance(config, CruiseConfigSchema) else [],
            "thresholds": config.thresholds if isinstance(config, CruiseConfigSchema) else {},
            "whitelist": config.whitelist if isinstance(config, CruiseConfigSchema) else [],
            "blacklist": config.blacklist if isinstance(config, CruiseConfigSchema) else [],
        }

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"policy": policy},
            message="Retrieved cruise policy",
        )

    async def _update_policy(self, context: SkillContext) -> SkillResult:
        """Update cruise policy."""
        policy_updates = context.input_data.get("policy", {})

        # Get current config and update
        current_config = self.get_config()
        config_dict = current_config.model_dump()
        config_dict.update(policy_updates)

        self.configure(config_dict)

        return SkillResult(
            status=SkillStatus.SUCCESS,
            data={"policy": config_dict},
            message="Updated cruise policy",
        )
