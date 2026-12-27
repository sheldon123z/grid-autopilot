"""
Prompt Manager for ISDP LLM Engine.

Provides centralized management of prompt templates including:
- Template loading and caching
- Template rendering with variable substitution
- Template versioning and validation
- Custom template registration
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from prompt_templates import (DIAGNOSIS_TEMPLATES, SCHEDULING_TEMPLATES,
                              TICKET_TEMPLATES)
from prompt_templates.base import (POWER_GRID_SYSTEM_PROMPT, PromptCategory,
                                   PromptTemplate)

logger = logging.getLogger(__name__)


class PromptManagerError(Exception):
    """Base exception for prompt manager errors."""

    pass


class TemplateNotFoundError(PromptManagerError):
    """Raised when a template is not found."""

    pass


class TemplateValidationError(PromptManagerError):
    """Raised when template validation fails."""

    pass


class PromptManager:
    """
    Centralized prompt template management.

    Handles loading, caching, and rendering of prompt templates
    for various power grid operations.
    """

    def __init__(
        self,
        template_dir: str | None = None,
        enable_caching: bool = True,
        default_system_prompt: str | None = None,
    ):
        """
        Initialize the prompt manager.

        Args:
            template_dir: Optional directory for custom templates
            enable_caching: Whether to enable template caching
            default_system_prompt: Default system prompt for templates without one
        """
        self._templates: dict[str, PromptTemplate] = {}
        self._custom_templates: dict[str, PromptTemplate] = {}
        self._template_dir = Path(template_dir) if template_dir else None
        self._enable_caching = enable_caching
        self._default_system_prompt = default_system_prompt or POWER_GRID_SYSTEM_PROMPT
        self._render_cache: dict[str, str] = {}

        # Load built-in templates
        self._load_builtin_templates()

        # Load custom templates if directory specified
        if self._template_dir and self._template_dir.exists():
            self._load_custom_templates()

    def _load_builtin_templates(self) -> None:
        """Load all built-in templates."""
        # Load scheduling templates
        for name, template in SCHEDULING_TEMPLATES.items():
            self._templates[f"scheduling.{name}"] = template
            self._templates[name] = template  # Also register without prefix

        # Load ticket templates
        for name, template in TICKET_TEMPLATES.items():
            self._templates[f"ticket.{name}"] = template
            self._templates[name] = template

        # Load diagnosis templates
        for name, template in DIAGNOSIS_TEMPLATES.items():
            self._templates[f"diagnosis.{name}"] = template
            self._templates[name] = template

        logger.info(f"Loaded {len(self._templates)} built-in templates")

    def _load_custom_templates(self) -> None:
        """Load custom templates from the template directory."""
        if not self._template_dir or not self._template_dir.exists():
            return

        json_files = list(self._template_dir.glob("**/*.json"))
        loaded_count = 0

        for json_file in json_files:
            try:
                with open(json_file, encoding="utf-8") as f:
                    data = json.load(f)

                template = PromptTemplate.from_dict(data)
                self._custom_templates[template.name] = template
                loaded_count += 1
                logger.debug(f"Loaded custom template: {template.name}")

            except Exception as e:
                logger.warning(f"Failed to load template from {json_file}: {e}")

        logger.info(f"Loaded {loaded_count} custom templates from {self._template_dir}")

    def get_template(self, name: str) -> PromptTemplate:
        """
        Get a template by name.

        Args:
            name: Template name (can include category prefix like "scheduling.daily_schedule")

        Returns:
            PromptTemplate instance

        Raises:
            TemplateNotFoundError: If template is not found
        """
        # Check custom templates first (allows overriding built-in)
        if name in self._custom_templates:
            return self._custom_templates[name]

        # Check built-in templates
        if name in self._templates:
            return self._templates[name]

        raise TemplateNotFoundError(f"Template '{name}' not found")

    def has_template(self, name: str) -> bool:
        """Check if a template exists."""
        return name in self._templates or name in self._custom_templates

    def list_templates(
        self,
        category: PromptCategory | None = None,
        include_custom: bool = True,
    ) -> list[dict[str, Any]]:
        """
        List available templates.

        Args:
            category: Optional category to filter by
            include_custom: Whether to include custom templates

        Returns:
            List of template information dictionaries
        """
        templates = []
        seen_names = set()

        # Include custom templates first (they take precedence)
        if include_custom:
            for name, template in self._custom_templates.items():
                if category is None or template.category == category:
                    templates.append(
                        {
                            "name": name,
                            "category": template.category.value,
                            "description": template.description,
                            "version": template.version,
                            "is_custom": True,
                        }
                    )
                    seen_names.add(name)

        # Include built-in templates
        for name, template in self._templates.items():
            # Skip duplicates and prefixed versions
            if name in seen_names or "." in name:
                continue

            if category is None or template.category == category:
                templates.append(
                    {
                        "name": name,
                        "category": template.category.value,
                        "description": template.description,
                        "version": template.version,
                        "is_custom": False,
                    }
                )
                seen_names.add(name)

        return templates

    def render(
        self,
        template_name: str,
        use_cache: bool = True,
        **variables,
    ) -> str:
        """
        Render a template with provided variables.

        Args:
            template_name: Name of the template
            use_cache: Whether to use cached rendering
            **variables: Variable values for the template

        Returns:
            Rendered template string

        Raises:
            TemplateNotFoundError: If template is not found
            TemplateValidationError: If variable validation fails
        """
        template = self.get_template(template_name)

        # Create cache key
        if use_cache and self._enable_caching:
            cache_key = self._create_cache_key(template_name, variables)
            if cache_key in self._render_cache:
                logger.debug(f"Cache hit for template: {template_name}")
                return self._render_cache[cache_key]

        try:
            rendered = template.render(**variables)

            # Cache the result
            if use_cache and self._enable_caching:
                self._render_cache[cache_key] = rendered

            return rendered

        except ValueError as e:
            raise TemplateValidationError(str(e))

    def render_chat(
        self,
        template_name: str,
        include_system: bool = True,
        **variables,
    ) -> list[dict[str, str]]:
        """
        Render a template in chat message format.

        Args:
            template_name: Name of the template
            include_system: Whether to include system prompt
            **variables: Variable values for the template

        Returns:
            List of chat messages with 'role' and 'content'
        """
        template = self.get_template(template_name)
        messages = []

        # Add system prompt
        if include_system:
            system_prompt = template.system_prompt or self._default_system_prompt
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        # Add user message with rendered template
        try:
            rendered = template.render(**variables)
            messages.append(
                {
                    "role": "user",
                    "content": rendered,
                }
            )
        except ValueError as e:
            raise TemplateValidationError(str(e))

        return messages

    def validate_variables(
        self,
        template_name: str,
        variables: dict[str, Any],
    ) -> tuple[bool, list[str]]:
        """
        Validate variables against a template.

        Args:
            template_name: Name of the template
            variables: Variable values to validate

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        template = self.get_template(template_name)
        return template.validate_variables(variables)

    def get_required_variables(self, template_name: str) -> list[str]:
        """Get list of required variables for a template."""
        template = self.get_template(template_name)
        return template.get_required_variables()

    def get_optional_variables(self, template_name: str) -> list[str]:
        """Get list of optional variables for a template."""
        template = self.get_template(template_name)
        return template.get_optional_variables()

    def get_template_info(self, template_name: str) -> dict[str, Any]:
        """
        Get detailed information about a template.

        Args:
            template_name: Name of the template

        Returns:
            Dictionary with template information
        """
        template = self.get_template(template_name)
        info = template.to_dict()
        info["is_custom"] = template_name in self._custom_templates
        return info

    def register_template(
        self,
        template: PromptTemplate,
        override: bool = False,
    ) -> None:
        """
        Register a custom template.

        Args:
            template: PromptTemplate to register
            override: Whether to override existing template

        Raises:
            ValueError: If template already exists and override is False
        """
        if template.name in self._custom_templates and not override:
            raise ValueError(f"Template '{template.name}' already exists")

        self._custom_templates[template.name] = template
        logger.info(f"Registered custom template: {template.name}")

    def unregister_template(self, name: str) -> bool:
        """
        Unregister a custom template.

        Args:
            name: Template name to unregister

        Returns:
            True if template was unregistered, False if not found
        """
        if name in self._custom_templates:
            del self._custom_templates[name]
            logger.info(f"Unregistered custom template: {name}")
            return True
        return False

    def clear_cache(self) -> int:
        """
        Clear the render cache.

        Returns:
            Number of cached entries cleared
        """
        count = len(self._render_cache)
        self._render_cache.clear()
        logger.info(f"Cleared {count} cached template renders")
        return count

    def export_template(
        self,
        template_name: str,
        output_path: str | None = None,
    ) -> dict[str, Any]:
        """
        Export a template to JSON.

        Args:
            template_name: Name of the template
            output_path: Optional path to save the JSON file

        Returns:
            Template as dictionary
        """
        template = self.get_template(template_name)
        data = template.to_dict()

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Exported template to {output_path}")

        return data

    def import_template(
        self,
        data: dict[str, Any],
        override: bool = False,
    ) -> PromptTemplate:
        """
        Import a template from dictionary.

        Args:
            data: Template data dictionary
            override: Whether to override existing template

        Returns:
            Imported PromptTemplate
        """
        template = PromptTemplate.from_dict(data)
        self.register_template(template, override=override)
        return template

    def _create_cache_key(self, template_name: str, variables: dict) -> str:
        """Create a cache key from template name and variables."""
        # Simple hash-based cache key
        var_str = json.dumps(variables, sort_keys=True, default=str)
        return f"{template_name}:{hash(var_str)}"


# Global prompt manager instance
_prompt_manager: PromptManager | None = None


def get_prompt_manager() -> PromptManager:
    """Get the global prompt manager instance."""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager


def create_prompt_manager(
    template_dir: str | None = None,
    enable_caching: bool = True,
    default_system_prompt: str | None = None,
) -> PromptManager:
    """
    Create and set the global prompt manager.

    Args:
        template_dir: Optional directory for custom templates
        enable_caching: Whether to enable template caching
        default_system_prompt: Default system prompt

    Returns:
        New PromptManager instance
    """
    global _prompt_manager
    _prompt_manager = PromptManager(
        template_dir=template_dir,
        enable_caching=enable_caching,
        default_system_prompt=default_system_prompt,
    )
    return _prompt_manager
