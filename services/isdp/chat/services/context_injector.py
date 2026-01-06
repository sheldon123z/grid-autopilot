"""Context injector for chat prompts."""

from typing import Any


class ContextInjector:
    """Build system prompt with context data."""

    def build_system_prompt(self, context_data: dict[str, Any], default_prompt: str) -> str:
        parts = [default_prompt]

        task = context_data.get("task")
        if isinstance(task, dict):
            parts.append(
                "\n\n当前任务信息:\n"
                f"- 任务ID: {task.get('id')}\n"
                f"- 名称: {task.get('name')}\n"
                f"- 状态: {task.get('status')}\n"
                f"- 描述: {task.get('description')}"
            )

        fault = context_data.get("fault")
        if isinstance(fault, dict):
            parts.append(
                "\n\n当前故障信息:\n"
                f"- 故障ID: {fault.get('id')}\n"
                f"- 类型: {fault.get('type')}\n"
                f"- 位置: {fault.get('location')}\n"
                f"- 严重程度: {fault.get('severity')}"
            )

        selection = context_data.get("selection")
        if isinstance(selection, dict) and selection.get("text"):
            source = selection.get("source", "未知")
            parts.append(
                "\n\n用户选中的参考文字:\n"
                f"```\n{selection.get('text')}\n```\n"
                f"来源: {source}"
            )

        return "\n".join(parts)

    def build_messages(
        self,
        context_data: dict[str, Any],
        history: list[dict[str, Any]],
        new_message: str,
        default_prompt: str,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        system_prompt = self.build_system_prompt(context_data, default_prompt)
        messages.append({"role": "system", "content": system_prompt})

        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        messages.append({"role": "user", "content": new_message})
        return messages
