"""
Tests for plugin base module.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import sys
sys.path.insert(0, '/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot')

from plugins.base import (
    SkillPlugin,
    SkillContext,
    SkillResult,
    SkillStatus,
    SkillConfigSchema,
)


class ConcreteSkill(SkillPlugin):
    """Concrete implementation of SkillPlugin for testing."""

    def __init__(self, return_value=None, raise_error=None):
        super().__init__(
            name="test_skill",
            description="Test skill for unit tests",
            version="1.0.0",
        )
        self._return_value = return_value
        self._raise_error = raise_error

    async def execute(self, context: SkillContext) -> SkillResult:
        """Execute the test skill."""
        if self._raise_error:
            raise self._raise_error
        return self._return_value or SkillResult(
            status=SkillStatus.SUCCESS,
            data={"test": "result"},
            message="Test completed",
        )


class TestSkillStatus:
    """Tests for SkillStatus enum."""

    def test_status_values(self):
        """Test status enum values."""
        assert SkillStatus.SUCCESS.value == "success"
        assert SkillStatus.FAILURE.value == "failure"
        assert SkillStatus.PARTIAL.value == "partial"
        assert SkillStatus.CANCELLED.value == "cancelled"

    def test_status_count(self):
        """Test that all expected statuses exist."""
        statuses = list(SkillStatus)
        assert len(statuses) == 4


class TestSkillContext:
    """Tests for SkillContext model."""

    def test_create_basic_context(self):
        """Test creating a basic context."""
        context = SkillContext(session_id="session-001")

        assert context.session_id == "session-001"
        assert context.task_id is None
        assert context.user_id is None
        assert context.input_data == {}
        assert context.config == {}
        assert context.memory == {}
        assert context.metadata == {}

    def test_create_full_context(self):
        """Test creating a context with all fields."""
        context = SkillContext(
            session_id="session-001",
            task_id="task-001",
            user_id="user-001",
            input_data={"key": "value"},
            config={"timeout": 300},
            memory={"history": []},
            metadata={"source": "test"},
        )

        assert context.session_id == "session-001"
        assert context.task_id == "task-001"
        assert context.input_data["key"] == "value"
        assert context.config["timeout"] == 300


class TestSkillResult:
    """Tests for SkillResult model."""

    def test_create_success_result(self):
        """Test creating a successful result."""
        result = SkillResult(
            status=SkillStatus.SUCCESS,
            data={"output": "test"},
            message="Success",
        )

        assert result.status == SkillStatus.SUCCESS
        assert result.is_success is True
        assert result.data["output"] == "test"
        assert result.error is None

    def test_create_failure_result(self):
        """Test creating a failure result."""
        result = SkillResult(
            status=SkillStatus.FAILURE,
            error="Something went wrong",
        )

        assert result.status == SkillStatus.FAILURE
        assert result.is_success is False
        assert result.error == "Something went wrong"

    def test_result_with_artifacts(self):
        """Test result with artifacts."""
        result = SkillResult(
            status=SkillStatus.SUCCESS,
            artifacts=[
                {"type": "report", "id": "R001"},
                {"type": "ticket", "id": "TK001"},
            ],
        )

        assert len(result.artifacts) == 2
        assert result.artifacts[0]["type"] == "report"

    def test_result_duration(self):
        """Test result duration tracking."""
        result = SkillResult(
            status=SkillStatus.SUCCESS,
            duration_ms=150.5,
        )

        assert result.duration_ms == 150.5


class TestSkillConfigSchema:
    """Tests for SkillConfigSchema model."""

    def test_default_config(self):
        """Test default configuration values."""
        config = SkillConfigSchema()

        assert config.enabled is True
        assert config.priority == 0
        assert config.timeout_seconds == 300
        assert config.custom == {}

    def test_custom_config(self):
        """Test custom configuration."""
        config = SkillConfigSchema(
            enabled=False,
            priority=50,
            timeout_seconds=600,
            custom={"key": "value"},
        )

        assert config.enabled is False
        assert config.priority == 50
        assert config.timeout_seconds == 600
        assert config.custom["key"] == "value"

    def test_priority_validation(self):
        """Test priority validation bounds."""
        # Valid priority
        config = SkillConfigSchema(priority=100)
        assert config.priority == 100

        # Should raise for invalid priority
        with pytest.raises(Exception):
            SkillConfigSchema(priority=101)

        with pytest.raises(Exception):
            SkillConfigSchema(priority=-1)


class TestSkillPlugin:
    """Tests for SkillPlugin abstract class."""

    @pytest.fixture
    def skill(self):
        """Create a test skill instance."""
        return ConcreteSkill()

    def test_create_skill(self, skill):
        """Test creating a skill."""
        assert skill.name == "test_skill"
        assert skill.description == "Test skill for unit tests"
        assert skill.version == "1.0.0"

    def test_configure_skill(self, skill):
        """Test configuring a skill."""
        skill.configure({
            "enabled": True,
            "priority": 10,
            "timeout_seconds": 120,
        })

        config = skill.get_config()
        assert config.priority == 10
        assert config.timeout_seconds == 120

    def test_get_default_config(self, skill):
        """Test getting default config when not configured."""
        config = skill.get_config()

        assert config.enabled is True
        assert config.priority == 0

    @pytest.mark.asyncio
    async def test_execute_skill(self, skill):
        """Test executing a skill."""
        context = SkillContext(session_id="session-001")
        result = await skill.execute(context)

        assert result.status == SkillStatus.SUCCESS
        assert result.data["test"] == "result"

    @pytest.mark.asyncio
    async def test_call_skill(self, skill):
        """Test calling skill directly."""
        context = SkillContext(session_id="session-001")
        result = await skill(context)

        assert result.status == SkillStatus.SUCCESS
        assert result.duration_ms > 0

    @pytest.mark.asyncio
    async def test_call_skill_with_error(self):
        """Test calling skill that raises error."""
        skill = ConcreteSkill(raise_error=Exception("Test error"))
        context = SkillContext(session_id="session-001")

        result = await skill(context)

        assert result.status == SkillStatus.FAILURE
        assert "Test error" in result.error
        assert result.metadata["exception_type"] == "Exception"

    def test_get_info(self, skill):
        """Test getting skill info."""
        info = skill.get_info()

        assert info["name"] == "test_skill"
        assert info["description"] == "Test skill for unit tests"
        assert info["version"] == "1.0.0"
        assert "config_schema" in info

    def test_get_config_schema(self, skill):
        """Test getting config schema."""
        schema = skill.get_config_schema()

        assert "properties" in schema
        assert "enabled" in schema["properties"]
        assert "priority" in schema["properties"]

    def test_validate_input_default(self, skill):
        """Test default input validation."""
        context = SkillContext(session_id="session-001")
        error = skill.validate_input(context)

        assert error is None


class TestSkillPluginCustomValidation:
    """Tests for custom skill validation."""

    def test_custom_validation(self):
        """Test skill with custom validation."""

        class ValidatingSkill(SkillPlugin):
            def __init__(self):
                super().__init__(
                    name="validating_skill",
                    description="Skill with validation",
                )

            def validate_input(self, context: SkillContext):
                if "required_field" not in context.input_data:
                    return "required_field is missing"
                return None

            async def execute(self, context: SkillContext) -> SkillResult:
                return SkillResult(status=SkillStatus.SUCCESS)

        skill = ValidatingSkill()

        # Should fail validation
        context = SkillContext(session_id="s1")
        error = skill.validate_input(context)
        assert error == "required_field is missing"

        # Should pass validation
        context = SkillContext(
            session_id="s1",
            input_data={"required_field": "value"},
        )
        error = skill.validate_input(context)
        assert error is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
