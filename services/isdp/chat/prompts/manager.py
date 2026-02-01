"""
Prompt Manager

Manages loading, caching, and formatting of agent prompts.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class PromptTemplate:
    """A prompt template with metadata"""

    name: str
    content: str
    description: str = ""
    variables: list[str] = field(default_factory=list)
    version: str = "1.0"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def format(self, **kwargs) -> str:
        """Format the template with provided variables"""
        result = self.content
        for key, value in kwargs.items():
            placeholder = "{" + key + "}"
            if placeholder in result:
                result = result.replace(placeholder, str(value))
        return result

    def validate(self, **kwargs) -> list[str]:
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
        self._prompt_dir: Path | None = None
        self._initialized = True
        self._load_default_templates()

    def set_prompt_directory(self, path: str) -> None:
        """Set the directory to load prompts from"""
        self._prompt_dir = Path(path)

    def _load_default_templates(self) -> None:
        """Load default prompt templates from code"""
        from services.isdp.chat.prompts.templates import (EXECUTOR_PROMPT,
                                                          FORMATTER_PROMPT,
                                                          OBSERVER_PROMPT,
                                                          PLANNER_PROMPT,
                                                          ROUTER_PROMPT)

        self.register(
            "router",
            PromptTemplate(
                name="router",
                content=ROUTER_PROMPT,
                description="Intent classification and module routing",
                variables=["user_message", "context", "available_modules"],
            ),
        )

        self.register(
            "planner",
            PromptTemplate(
                name="planner",
                content=PLANNER_PROMPT,
                description="Execution plan generation",
                variables=["task", "available_tools", "context", "constraints"],
            ),
        )

        self.register(
            "executor",
            PromptTemplate(
                name="executor",
                content=EXECUTOR_PROMPT,
                description="Tool execution guidance",
                variables=["step", "tools", "context"],
            ),
        )

        self.register(
            "observer",
            PromptTemplate(
                name="observer",
                content=OBSERVER_PROMPT,
                description="Execution result observation",
                variables=["step", "result", "expected_outcome"],
            ),
        )

        self.register(
            "formatter",
            PromptTemplate(
                name="formatter",
                content=FORMATTER_PROMPT,
                description="Response formatting",
                variables=["results", "task", "cards"],
            ),
        )

    def register(self, name: str, template: PromptTemplate) -> None:
        """Register a prompt template"""
        self._templates[name] = template

    def get(self, name: str) -> PromptTemplate | None:
        """Get a prompt template by name"""
        return self._templates.get(name)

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
        with open(filepath, encoding="utf-8") as f:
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

    def load_directory(self, directory: str | None = None) -> int:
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
        capabilities: list[str] | None = None,
        constraints: list[str] | None = None,
        examples: list[dict] | None = None,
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
        session_context: dict | None = None,
        tool_results: list | None = None,
        current_plan: dict | None = None,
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
        """List all registered templates"""
        return [
            {
                "name": t.name,
                "description": t.description,
                "variables": t.variables,
                "version": t.version,
            }
            for t in self._templates.values()
        ]


def get_prompt_manager() -> PromptManager:
    """Get the singleton prompt manager instance"""
    return PromptManager()
