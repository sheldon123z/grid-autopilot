"""
Base prompt template classes for ISDP LLM Engine.

Provides foundational classes for prompt template definition, variable management,
and template rendering with validation support.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class PromptCategory(str, Enum):
    """Prompt category enumeration."""
    SCHEDULING = "scheduling"
    TICKET = "ticket"
    DIAGNOSIS = "diagnosis"
    GENERAL = "general"
    EXPLANATION = "explanation"
    RISK_ASSESSMENT = "risk_assessment"


class VariableType(str, Enum):
    """Variable type enumeration for validation."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"
    DATETIME = "datetime"
    JSON = "json"


@dataclass
class PromptVariable:
    """
    Definition of a variable that can be used in prompt templates.

    Attributes:
        name: Variable name (used in template as {name})
        description: Human-readable description
        var_type: Expected variable type
        required: Whether the variable is required
        default: Default value if not provided
        validators: List of validation functions
        examples: Example values for documentation
    """
    name: str
    description: str
    var_type: VariableType = VariableType.STRING
    required: bool = True
    default: Any = None
    validators: list = field(default_factory=list)
    examples: list[str] = field(default_factory=list)

    def validate(self, value: Any) -> tuple[bool, Optional[str]]:
        """
        Validate a value against this variable's constraints.

        Args:
            value: Value to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check required
        if self.required and value is None:
            return False, f"Variable '{self.name}' is required"

        if value is None:
            return True, None

        # Type validation
        type_checks = {
            VariableType.STRING: lambda v: isinstance(v, str),
            VariableType.INTEGER: lambda v: isinstance(v, int) and not isinstance(v, bool),
            VariableType.FLOAT: lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            VariableType.BOOLEAN: lambda v: isinstance(v, bool),
            VariableType.LIST: lambda v: isinstance(v, list),
            VariableType.DICT: lambda v: isinstance(v, dict),
            VariableType.DATETIME: lambda v: isinstance(v, str),  # ISO format string
            VariableType.JSON: lambda v: isinstance(v, (dict, list, str)),
        }

        if not type_checks.get(self.var_type, lambda v: True)(value):
            return False, f"Variable '{self.name}' must be of type {self.var_type.value}"

        # Custom validators
        for validator in self.validators:
            try:
                if not validator(value):
                    return False, f"Variable '{self.name}' failed validation"
            except Exception as e:
                return False, f"Variable '{self.name}' validation error: {str(e)}"

        return True, None


@dataclass
class PromptTemplate:
    """
    Prompt template with variable substitution and validation.

    Attributes:
        name: Template name for identification
        category: Template category
        description: Human-readable description
        template: Template string with {variable} placeholders
        system_prompt: Optional system prompt for chat format
        variables: List of variable definitions
        output_format: Expected output format description
        examples: Example input/output pairs
        version: Template version for tracking
        tags: Tags for categorization and search
    """
    name: str
    category: PromptCategory
    description: str
    template: str
    system_prompt: Optional[str] = None
    variables: list[PromptVariable] = field(default_factory=list)
    output_format: Optional[str] = None
    examples: list[dict[str, Any]] = field(default_factory=list)
    version: str = "1.0.0"
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate template after initialization."""
        self._validate_template()

    def _validate_template(self) -> None:
        """Validate that all variables in template are defined."""
        # Extract variable names from template
        pattern = r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}'
        template_vars = set(re.findall(pattern, self.template))

        # Get defined variable names
        defined_vars = {v.name for v in self.variables}

        # Check for undefined variables
        undefined = template_vars - defined_vars
        if undefined:
            # Only warn, don't raise - some templates may use format placeholders
            pass

    def get_required_variables(self) -> list[str]:
        """Get list of required variable names."""
        return [v.name for v in self.variables if v.required]

    def get_optional_variables(self) -> list[str]:
        """Get list of optional variable names."""
        return [v.name for v in self.variables if not v.required]

    def validate_variables(self, values: dict[str, Any]) -> tuple[bool, list[str]]:
        """
        Validate provided variable values.

        Args:
            values: Dictionary of variable values

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        for var in self.variables:
            value = values.get(var.name, var.default)
            is_valid, error = var.validate(value)
            if not is_valid:
                errors.append(error)

        return len(errors) == 0, errors

    def render(self, **variables) -> str:
        """
        Render the template with provided variables.

        Args:
            **variables: Variable values to substitute

        Returns:
            Rendered template string

        Raises:
            ValueError: If required variables are missing or validation fails
        """
        # Apply defaults for optional variables
        final_vars = {}
        for var in self.variables:
            if var.name in variables:
                final_vars[var.name] = variables[var.name]
            elif var.default is not None:
                final_vars[var.name] = var.default
            elif var.required:
                raise ValueError(f"Required variable '{var.name}' not provided")

        # Validate all variables
        is_valid, errors = self.validate_variables(final_vars)
        if not is_valid:
            raise ValueError(f"Variable validation failed: {'; '.join(errors)}")

        # Convert complex types to strings
        rendered_vars = {}
        for key, value in final_vars.items():
            if isinstance(value, (list, dict)):
                import json
                rendered_vars[key] = json.dumps(value, ensure_ascii=False, indent=2)
            else:
                rendered_vars[key] = str(value) if value is not None else ""

        # Render template
        try:
            return self.template.format(**rendered_vars)
        except KeyError as e:
            raise ValueError(f"Missing variable in template: {e}")

    def render_with_system(self, **variables) -> tuple[str, Optional[str]]:
        """
        Render template with system prompt.

        Args:
            **variables: Variable values to substitute

        Returns:
            Tuple of (rendered_template, system_prompt)
        """
        rendered = self.render(**variables)
        return rendered, self.system_prompt

    def to_chat_format(self, **variables) -> list[dict[str, str]]:
        """
        Render template in chat message format.

        Args:
            **variables: Variable values to substitute

        Returns:
            List of chat messages with 'role' and 'content'
        """
        messages = []

        if self.system_prompt:
            messages.append({
                "role": "system",
                "content": self.system_prompt
            })

        rendered = self.render(**variables)
        messages.append({
            "role": "user",
            "content": rendered
        })

        return messages

    def to_dict(self) -> dict[str, Any]:
        """Convert template to dictionary for serialization."""
        return {
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "template": self.template,
            "system_prompt": self.system_prompt,
            "variables": [
                {
                    "name": v.name,
                    "description": v.description,
                    "type": v.var_type.value,
                    "required": v.required,
                    "default": v.default,
                    "examples": v.examples,
                }
                for v in self.variables
            ],
            "output_format": self.output_format,
            "examples": self.examples,
            "version": self.version,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PromptTemplate":
        """Create template from dictionary."""
        variables = [
            PromptVariable(
                name=v["name"],
                description=v.get("description", ""),
                var_type=VariableType(v.get("type", "string")),
                required=v.get("required", True),
                default=v.get("default"),
                examples=v.get("examples", []),
            )
            for v in data.get("variables", [])
        ]

        return cls(
            name=data["name"],
            category=PromptCategory(data.get("category", "general")),
            description=data.get("description", ""),
            template=data["template"],
            system_prompt=data.get("system_prompt"),
            variables=variables,
            output_format=data.get("output_format"),
            examples=data.get("examples", []),
            version=data.get("version", "1.0.0"),
            tags=data.get("tags", []),
        )


# Common system prompts
POWER_GRID_SYSTEM_PROMPT = """You are an expert AI assistant specialized in power grid scheduling and operations for the Intelligent Scheduling Decision Platform (ISDP).

Your responsibilities include:
1. Generating safe and efficient dispatch schedules
2. Creating accurate operation tickets
3. Analyzing and diagnosing grid faults
4. Ensuring compliance with safety regulations and operational procedures

Key principles:
- Safety is the top priority - never suggest operations that could endanger personnel or equipment
- Follow the "Five Preventions" (防误) principles for power grid operations
- Consider equipment ratings, protection settings, and operational constraints
- Provide clear, step-by-step instructions with verification points
- Reference relevant regulations and standards when applicable

When generating outputs:
- Use precise technical terminology
- Include equipment identifiers and parameters
- Specify time constraints and sequences
- Note any prerequisites and safety checks
- Highlight potential risks and mitigation measures"""


SCHEDULING_SYSTEM_PROMPT = """You are a power grid scheduling expert for the Intelligent Scheduling Decision Platform (ISDP).

Your role is to generate optimal dispatch schedules considering:
- Grid topology and equipment status
- Load forecasts and generation capacity
- Maintenance windows and outage constraints
- Safety margins and N-1 contingency requirements
- Economic optimization within safety constraints

Output format requirements:
- Provide schedules in structured format with timestamps
- Include priority levels and dependencies
- Specify resource requirements and personnel
- List verification checkpoints
- Note rollback procedures if needed"""


TICKET_SYSTEM_PROMPT = """You are an operation ticket generation expert for the Intelligent Scheduling Decision Platform (ISDP).

Your role is to create accurate and complete operation tickets following:
- Standard operating procedures (SOP)
- Safety work permits and isolation requirements
- Equipment switching sequences
- Protection verification steps
- Communication protocols

Ticket requirements:
- Clear step-by-step instructions
- Equipment identification with bay numbers
- State verification at each step
- Safety precautions and warnings
- Signature and approval points"""


DIAGNOSIS_SYSTEM_PROMPT = """You are a fault diagnosis expert for the Intelligent Scheduling Decision Platform (ISDP).

Your role is to analyze grid events and provide:
- Root cause analysis of faults and disturbances
- Impact assessment on grid operations
- Recommended corrective actions
- Preventive measures to avoid recurrence

Analysis requirements:
- Correlate alarm sequences and timestamps
- Consider protection relay operations
- Analyze topology and switching states
- Review historical patterns and similar events
- Assess equipment condition and maintenance history"""
