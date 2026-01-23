"""Base plugin interface for autopilot skills.

This module defines the abstract base class for all skill plugins
and the context/result structures for skill execution.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class SkillStatus(str, Enum):
    """Status of skill execution."""

    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"
    CANCELLED = "cancelled"


class SkillContext(BaseModel):
    """Context for skill execution.

    Contains all information needed by a skill to execute,
    including task information, session data, and configuration.

    Attributes:
        session_id: Current session identifier.
        task_id: Associated task identifier.
        user_id: User identifier.
        input_data: Input data for the skill.
        config: Skill-specific configuration.
        memory: Session memory data.
        metadata: Additional metadata.
    """

    session_id: str = Field(description="Session ID")
    task_id: Optional[str] = Field(default=None, description="Task ID")
    user_id: Optional[str] = Field(default=None, description="User ID")
    input_data: dict[str, Any] = Field(
        default_factory=dict, description="Input data"
    )
    config: dict[str, Any] = Field(
        default_factory=dict, description="Skill configuration"
    )
    memory: dict[str, Any] = Field(
        default_factory=dict, description="Session memory"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Metadata")


class SkillResult(BaseModel):
    """Result of skill execution.

    Contains the output from skill execution along with status
    and any errors that occurred.

    Attributes:
        status: Execution status.
        data: Result data from the skill.
        message: Human-readable result message.
        error: Error message if failed.
        duration_ms: Execution duration in milliseconds.
        artifacts: Generated artifacts (reports, tickets, etc.).
        metadata: Additional metadata.
    """

    status: SkillStatus = Field(description="Execution status")
    data: dict[str, Any] = Field(default_factory=dict, description="Result data")
    message: str = Field(default="", description="Result message")
    error: Optional[str] = Field(default=None, description="Error message")
    duration_ms: float = Field(default=0.0, description="Duration in milliseconds")
    artifacts: list[dict[str, Any]] = Field(
        default_factory=list, description="Generated artifacts"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Metadata")

    @property
    def is_success(self) -> bool:
        """Check if execution was successful."""
        return self.status == SkillStatus.SUCCESS


class SkillConfigSchema(BaseModel):
    """Schema for skill configuration.

    Defines the configuration options available for a skill.

    Attributes:
        enabled: Whether the skill is enabled.
        priority: Skill priority (higher = more important).
        timeout_seconds: Execution timeout.
        custom: Custom configuration options.
    """

    enabled: bool = Field(default=True, description="Is skill enabled")
    priority: int = Field(default=0, ge=0, le=100, description="Skill priority")
    timeout_seconds: int = Field(default=300, description="Execution timeout")
    custom: dict[str, Any] = Field(
        default_factory=dict, description="Custom configuration"
    )


class SkillPlugin(ABC):
    """Abstract base class for skill plugins.

    All autopilot skills must inherit from this class and implement
    the execute method. Skills encapsulate domain-specific business
    logic that can be composed and orchestrated by the autopilot.

    Attributes:
        name: Unique skill name.
        description: Human-readable description.
        version: Skill version.
        config_schema: Configuration schema class.
    """

    name: str
    description: str
    version: str = "1.0.0"
    config_schema: type[SkillConfigSchema] = SkillConfigSchema

    def __init__(
        self,
        name: str,
        description: str,
        version: str = "1.0.0",
    ) -> None:
        """Initialize the skill plugin.

        Args:
            name: Unique skill name.
            description: Human-readable description.
            version: Skill version.
        """
        self.name = name
        self.description = description
        self.version = version
        self._config: Optional[SkillConfigSchema] = None

    def configure(self, config: dict[str, Any]) -> None:
        """Configure the skill.

        Args:
            config: Configuration dictionary.
        """
        self._config = self.config_schema(**config)

    def get_config(self) -> SkillConfigSchema:
        """Get current configuration.

        Returns:
            Current configuration or default.
        """
        return self._config or self.config_schema()

    @abstractmethod
    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute the skill.

        This method must be implemented by all skill plugins.
        It performs the skill's main functionality and returns
        the result.

        Args:
            context: Execution context with input data and config.

        Returns:
            SkillResult with execution outcome.
        """
        pass

    async def __call__(self, context: SkillContext) -> SkillResult:
        """Allow skill to be called directly.

        Wraps execute with timing and error handling.

        Args:
            context: Execution context.

        Returns:
            SkillResult with execution outcome.
        """
        start_time = datetime.now()
        try:
            result = await self.execute(context)
            result.duration_ms = (
                datetime.now() - start_time
            ).total_seconds() * 1000
            return result
        except Exception as e:
            duration_ms = (datetime.now() - start_time).total_seconds() * 1000
            return SkillResult(
                status=SkillStatus.FAILURE,
                error=str(e),
                duration_ms=duration_ms,
                metadata={"exception_type": type(e).__name__},
            )

    def get_config_schema(self) -> dict[str, Any]:
        """Get the configuration schema as JSON Schema.

        Returns:
            JSON Schema dictionary.
        """
        return self.config_schema.model_json_schema()

    def get_info(self) -> dict[str, Any]:
        """Get skill information.

        Returns:
            Dictionary with skill metadata.
        """
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "config_schema": self.get_config_schema(),
            "enabled": self.get_config().enabled,
        }

    def validate_input(self, context: SkillContext) -> Optional[str]:
        """Validate input data before execution.

        Override this method to add custom validation.

        Args:
            context: Execution context.

        Returns:
            Error message if validation fails, None otherwise.
        """
        return None
