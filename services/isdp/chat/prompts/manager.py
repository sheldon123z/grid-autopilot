"""
Prompt Manager

Manages loading, caching, and formatting of agent prompts.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class PromptTemplate:
    """A prompt template with metadata and version tracking."""

    name: str
    content: str
    description: str = ""
    variables: list[str] = field(default_factory=list)
    version: str = "1.0.0"
    author: str = "system"
    changelog: list[dict[str, str]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def format(self, **kwargs: Any) -> str:
        """Format the template with provided variables"""
        result = self.content
        for key, value in kwargs.items():
            placeholder = "{" + key + "}"
            if placeholder in result:
                result = result.replace(placeholder, str(value))
        return result

    def validate(self, **kwargs: Any) -> list[str]:
        """Validate that all required variables are provided"""
        missing = []
        for var in self.variables:
            if var not in kwargs:
                missing.append(var)
        return missing


class PromptManager:
    """
    Manages prompt templates for the agent system.

    Features:
    - Load prompts from files or code
    - Template variable substitution
    - Prompt versioning and caching
    - Context injection
    """

    _instance: Optional["PromptManager"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._templates: dict[str, PromptTemplate] = {}
        self._prompt_dir: Optional[Path] = None
        self._initialized = True
        self._load_default_templates()

    def set_prompt_directory(self, path: str) -> None:
        """Set the directory to load prompts from"""
        self._prompt_dir = Path(path)

    def _load_default_templates(self) -> None:
        """Load default prompt templates from code.

        Version metadata is pulled from ``PROMPT_META`` in templates.py
        so that every registered template carries its version, author,
        and changelog from a single source of truth.
        """
        from .templates import (
            EXECUTOR_PROMPT,
            FORMATTER_PROMPT,
            OBSERVER_PROMPT,
            PLANNER_PROMPT,
            PROMPT_META,
            ROUTER_PROMPT,
        )

        def _meta(key: str) -> dict:
            return PROMPT_META.get(key, {})

        self.register(
            "router",
            PromptTemplate(
                name="router",
                content=ROUTER_PROMPT,
                description="Intent classification and module routing",
                variables=["user_message", "context", "available_modules"],
                **_meta("router"),
            ),
        )

        self.register(
            "planner",
            PromptTemplate(
                name="planner",
                content=PLANNER_PROMPT,
                description="Execution plan generation",
                variables=["task", "available_tools", "context", "constraints"],
                **_meta("planner"),
            ),
        )

        self.register(
            "executor",
            PromptTemplate(
                name="executor",
                content=EXECUTOR_PROMPT,
                description="Tool execution guidance",
                variables=["step", "tools", "context"],
                **_meta("executor"),
            ),
        )

        self.register(
            "observer",
            PromptTemplate(
                name="observer",
                content=OBSERVER_PROMPT,
                description="Execution result observation",
                variables=["step", "result", "expected_outcome"],
                **_meta("observer"),
            ),
        )

        self.register(
            "formatter",
            PromptTemplate(
                name="formatter",
                content=FORMATTER_PROMPT,
                description="Response formatting",
                variables=["results", "task", "cards"],
                **_meta("formatter"),
            ),
        )

    def register(self, name: str, template: PromptTemplate) -> None:
        """Register a prompt template, logging version transitions."""
        prev = self._templates.get(name)
        if prev is not None and prev.version != template.version:
            logger.info(
                "Prompt '%s' updated: v%s -> v%s",
                name,
                prev.version,
                template.version,
            )
        self._templates[name] = template

    def get(self, name: str) -> Optional[PromptTemplate]:
        """Get a prompt template by name"""
        return self._templates.get(name)

    def get_version_info(self, name: str) -> Optional[dict]:
        """Return version metadata for a registered prompt.

        Useful for audit logging and debugging which prompt version
        was active when a particular LLM call was made.
        """
        tpl = self._templates.get(name)
        if tpl is None:
            return None
        return {
            "name": tpl.name,
            "version": tpl.version,
            "author": tpl.author,
            "changelog": tpl.changelog,
            "variables": tpl.variables,
        }

    def format(self, name: str, **kwargs) -> str:
        """Format a prompt template with variables"""
        template = self._templates.get(name)
        if not template:
            raise ValueError(f"Prompt template not found: {name}")

        missing = template.validate(**kwargs)
        if missing:
            # Provide empty strings for missing variables
            for var in missing:
                kwargs[var] = ""

        return template.format(**kwargs)

    def load_from_file(self, name: str, filepath: str) -> PromptTemplate:
        """Load a prompt template from a file"""
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract metadata from file if present
        description = ""
        variables = []
        version = "1.0"

        # Parse frontmatter if present
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                metadata = parts[1].strip()
                content = parts[2].strip()

                for line in metadata.split("\n"):
                    if line.startswith("description:"):
                        description = line.split(":", 1)[1].strip()
                    elif line.startswith("variables:"):
                        variables = [v.strip() for v in line.split(":", 1)[1].split(",")]
                    elif line.startswith("version:"):
                        version = line.split(":", 1)[1].strip()

        template = PromptTemplate(
            name=name,
            content=content,
            description=description,
            variables=variables,
            version=version,
        )

        self.register(name, template)
        return template

    def load_directory(self, directory: Optional[str] = None) -> int:
        """Load all prompt templates from a directory"""
        prompt_dir = Path(directory) if directory else self._prompt_dir
        if not prompt_dir or not prompt_dir.exists():
            return 0

        count = 0
        for filepath in prompt_dir.glob("*.md"):
            name = filepath.stem
            self.load_from_file(name, str(filepath))
            count += 1

        return count

    def build_system_prompt(
        self,
        base_prompt: str,
        role: str = "assistant",
        capabilities: Optional[list[str]] = None,
        constraints: Optional[list[str]] = None,
        examples: Optional[list[dict]] = None,
    ) -> str:
        """Build a complete system prompt with role, capabilities, and constraints"""
        parts = [base_prompt]

        if capabilities:
            parts.append("\n## Capabilities\n")
            for cap in capabilities:
                parts.append(f"- {cap}")

        if constraints:
            parts.append("\n## Constraints\n")
            for con in constraints:
                parts.append(f"- {con}")

        if examples:
            parts.append("\n## Examples\n")
            for ex in examples:
                parts.append(f"### {ex.get('title', 'Example')}")
                if ex.get("input"):
                    parts.append(f"**Input:** {ex['input']}")
                if ex.get("output"):
                    parts.append(f"**Output:** {ex['output']}")

        return "\n".join(parts)

    def build_context_prompt(
        self,
        session_context: Optional[dict] = None,
        tool_results: Optional[list] = None,
        current_plan: Optional[dict] = None,
    ) -> str:
        """Build a context injection prompt"""
        parts = []

        if session_context:
            parts.append("## Session Context")
            for key, value in session_context.items():
                parts.append(f"- {key}: {value}")

        if tool_results:
            parts.append("\n## Recent Tool Results")
            for result in tool_results[-5:]:  # Last 5 results
                status = "✓" if result.get("success") else "✗"
                parts.append(f"- [{status}] {result.get('tool')}: {result.get('summary', '')}")

        if current_plan:
            parts.append("\n## Current Plan")
            for i, step in enumerate(current_plan.get("steps", [])):
                status = step.get("status", "pending")
                status_icon = {"completed": "✓", "in_progress": "→", "failed": "✗"}.get(status, "○")
                parts.append(f"{status_icon} Step {i+1}: {step.get('title')}")

        return "\n".join(parts)

    def list_templates(self) -> list[dict]:
        """List all registered templates with version metadata."""
        return [
            {
                "name": t.name,
                "description": t.description,
                "variables": t.variables,
                "version": t.version,
                "author": t.author,
            }
            for t in self._templates.values()
        ]


def get_prompt_manager() -> PromptManager:
    """Get the singleton prompt manager instance"""
    return PromptManager()
