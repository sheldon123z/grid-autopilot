"""Tests for context injector."""

import pytest

from services.isdp.chat.services.context_injector import ContextInjector


class TestContextInjector:
    """Test cases for ContextInjector."""

    @pytest.fixture
    def injector(self):
        return ContextInjector()

    def test_build_system_prompt_default(self, injector):
        """Test building system prompt with only default prompt."""
        prompt = injector.build_system_prompt({}, "默认提示")
        assert prompt == "默认提示"

    def test_build_system_prompt_with_task(self, injector):
        """Test building system prompt with task context."""
        context = {
            "task": {
                "id": "task-001",
                "name": "设备检修",
                "status": "进行中",
                "description": "变压器例行检修",
            }
        }
        prompt = injector.build_system_prompt(context, "默认提示")

        assert "默认提示" in prompt
        assert "task-001" in prompt
        assert "设备检修" in prompt
        assert "进行中" in prompt

    def test_build_system_prompt_with_fault(self, injector):
        """Test building system prompt with fault context."""
        context = {
            "fault": {
                "id": "fault-001",
                "type": "short_circuit",
                "location": "变电站A",
                "severity": "high",
            }
        }
        prompt = injector.build_system_prompt(context, "默认提示")

        assert "默认提示" in prompt
        assert "fault-001" in prompt
        assert "short_circuit" in prompt
        assert "变电站A" in prompt

    def test_build_system_prompt_with_selection(self, injector):
        """Test building system prompt with selection context."""
        context = {
            "selection": {
                "text": "测试引用文字",
                "source": "故障报告",
            }
        }
        prompt = injector.build_system_prompt(context, "默认提示")

        assert "默认提示" in prompt
        assert "测试引用文字" in prompt
        assert "故障报告" in prompt

    def test_build_messages_empty_history(self, injector):
        """Test building messages with empty history."""
        messages = injector.build_messages(
            context_data={},
            history=[],
            new_message="你好",
            default_prompt="系统提示",
        )

        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "系统提示"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "你好"

    def test_build_messages_with_history(self, injector):
        """Test building messages with conversation history."""
        history = [
            {"role": "user", "content": "第一条消息"},
            {"role": "assistant", "content": "回复第一条"},
        ]
        messages = injector.build_messages(
            context_data={},
            history=history,
            new_message="第二条消息",
            default_prompt="系统提示",
        )

        assert len(messages) == 4
        assert messages[0]["role"] == "system"
        assert messages[1]["content"] == "第一条消息"
        assert messages[2]["content"] == "回复第一条"
        assert messages[3]["content"] == "第二条消息"

    def test_build_messages_with_context(self, injector):
        """Test building messages with context data."""
        context = {
            "task": {
                "id": "task-001",
                "name": "检修任务",
                "status": "进行中",
            }
        }
        messages = injector.build_messages(
            context_data=context,
            history=[],
            new_message="请分析任务",
            default_prompt="你是调度助手",
        )

        assert len(messages) == 2
        assert "task-001" in messages[0]["content"]
        assert "检修任务" in messages[0]["content"]
