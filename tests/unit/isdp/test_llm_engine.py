"""Tests for ISDP LLM Engine components (prompt + response parsing)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest


LLM_ENGINE_DIR = Path(__file__).resolve().parents[3] / "services" / "isdp" / "llm-engine"
sys.path.insert(0, str(LLM_ENGINE_DIR))

from prompt_manager import PromptManager, TemplateNotFoundError  # noqa: E402
from prompt_templates.base import VariableType  # noqa: E402
from response_parser import ActionType, ResponseParser  # noqa: E402


def _dummy_vars_for_template(template) -> dict:
    values = {}
    for var in template.variables:
        if var.var_type == VariableType.STRING:
            values[var.name] = "test"
        elif var.var_type == VariableType.INTEGER:
            values[var.name] = 1
        elif var.var_type == VariableType.FLOAT:
            values[var.name] = 1.0
        elif var.var_type == VariableType.BOOLEAN:
            values[var.name] = True
        elif var.var_type == VariableType.LIST:
            values[var.name] = ["a", "b"]
        elif var.var_type == VariableType.DICT:
            values[var.name] = {"k": "v"}
        elif var.var_type == VariableType.DATETIME:
            values[var.name] = "2026-01-01T00:00:00"
        elif var.var_type == VariableType.JSON:
            values[var.name] = {"k": "v"}
        else:
            values[var.name] = "test"
    return values


class TestResponseParser:
    def test_extract_json_from_code_block(self):
        parser = ResponseParser()
        text = "Result:\n```json\n{\"a\": 1}\n```"
        result = parser.extract_json(text)
        assert result.success is True
        assert result.data == {"a": 1}
        assert result.metadata["extraction_method"] == "code_block"

    def test_extract_json_from_naked_object(self):
        parser = ResponseParser()
        text = "Here you go: {\"a\": 1, \"b\": 2}"
        result = parser.extract_json(text)
        assert result.success is True
        assert result.data == {"a": 1, "b": 2}
        assert result.metadata["extraction_method"] == "naked_object"

    def test_extract_json_with_repair(self):
        parser = ResponseParser()
        text = "Bad json: {'a': 1,}"
        result = parser.extract_json(text, strict=False)
        assert result.success is True
        assert result.data == {"a": 1}
        assert result.metadata["extraction_method"] in {"repaired", "naked_object"}

    def test_extract_actions_from_json(self):
        parser = ResponseParser()
        text = """```json
        [
          {"action": "switch", "target": "CB1", "priority": 1},
          {"action": "verify", "target": "voltage_normal"}
        ]
        ```"""
        result = parser.extract_actions(text)
        assert result.success is True
        assert result.data is not None
        assert [a.action_type for a in result.data] == [ActionType.SWITCH, ActionType.VERIFY]

    def test_extract_actions_from_patterns(self):
        parser = ResponseParser()
        text = "Open the CB1-220kV breaker, then monitor the bus voltage."
        result = parser.extract_actions(text)
        assert result.success is True
        assert result.data is not None
        assert any(a.action_type == ActionType.SWITCH for a in result.data)
        assert any(a.action_type == ActionType.MONITOR for a in result.data)

    def test_validate_json_schema_reports_errors(self):
        parser = ResponseParser()
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer"}}}
        ok, errors = parser.validate_json_schema({"a": "x"}, schema)
        assert ok is False
        assert errors


class TestPromptManager:
    def test_builtin_template_exists(self):
        manager = PromptManager(enable_caching=False)
        assert manager.has_template("daily_schedule") is True
        assert manager.has_template("scheduling.daily_schedule") is True

    def test_render_template(self):
        manager = PromptManager(enable_caching=True)
        template = manager.get_template("daily_schedule")
        rendered = manager.render("daily_schedule", **_dummy_vars_for_template(template))
        assert isinstance(rendered, str)
        assert len(rendered) > 0

    def test_missing_template_raises(self):
        manager = PromptManager(enable_caching=False)
        with pytest.raises(TemplateNotFoundError):
            manager.get_template("does_not_exist")

