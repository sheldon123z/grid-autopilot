"""
FCDS Explanation Service - Reasoning Chain Builder

构建和可视化推理链。
"""

import logging
from datetime import datetime
from typing import Any, Optional

from .models import ReasoningStep

logger = logging.getLogger(__name__)


class ReasoningChainBuilder:
    """推理链构建器"""

    def __init__(self):
        """初始化推理链构建器"""
        self.steps: list[ReasoningStep] = []
        self.step_map: dict[str, ReasoningStep] = {}
        self.step_counter = 0

    def add_step(
        self,
        description: str,
        reasoning: str,
        confidence: float,
        inputs: Optional[dict[str, Any]] = None,
        outputs: Optional[dict[str, Any]] = None,
        dependencies: Optional[list[str]] = None,
        step_id: Optional[str] = None,
    ) -> str:
        """
        添加推理步骤

        Args:
            description: 步骤描述
            reasoning: 推理逻辑
            confidence: 置信度
            inputs: 输入数据
            outputs: 输出结果
            dependencies: 依赖的步骤ID列表
            step_id: 自定义步骤ID（可选）

        Returns:
            步骤ID
        """
        self.step_counter += 1

        if step_id is None:
            step_id = f"step_{self.step_counter:03d}"

        step = ReasoningStep(
            step_id=step_id,
            step_number=self.step_counter,
            description=description,
            reasoning=reasoning,
            confidence=confidence,
            inputs=inputs or {},
            outputs=outputs or {},
            dependencies=dependencies or [],
            timestamp=datetime.now(),
        )

        self.steps.append(step)
        self.step_map[step_id] = step

        logger.debug(f"Added reasoning step {step_id}: {description}")

        return step_id

    def build(self) -> list[ReasoningStep]:
        """
        构建完整推理链

        Returns:
            推理步骤列表（按顺序）
        """
        return self.steps

    def to_graph(self) -> dict[str, Any]:
        """
        转换为图结构（用于可视化）

        Returns:
            图结构数据，包含nodes和edges
        """
        nodes = []
        edges = []

        for step in self.steps:
            # 创建节点
            node = {
                "id": step.step_id,
                "label": f"Step {step.step_number}",
                "description": step.description,
                "reasoning": step.reasoning,
                "confidence": step.confidence,
                "step_number": step.step_number,
            }
            nodes.append(node)

            # 创建边（基于依赖关系）
            for dep_id in step.dependencies:
                edge = {
                    "source": dep_id,
                    "target": step.step_id,
                    "type": "dependency",
                }
                edges.append(edge)

        return {
            "nodes": nodes,
            "edges": edges,
            "metadata": {
                "total_steps": len(self.steps),
                "avg_confidence": (
                    sum(s.confidence for s in self.steps) / len(self.steps)
                    if self.steps
                    else 0.0
                ),
            },
        }

    def get_step(self, step_id: str) -> Optional[ReasoningStep]:
        """
        获取指定步骤

        Args:
            step_id: 步骤ID

        Returns:
            推理步骤，如果不存在返回None
        """
        return self.step_map.get(step_id)

    def get_dependent_steps(self, step_id: str) -> list[ReasoningStep]:
        """
        获取依赖于指定步骤的所有步骤

        Args:
            step_id: 步骤ID

        Returns:
            依赖步骤列表
        """
        dependent_steps = []
        for step in self.steps:
            if step_id in step.dependencies:
                dependent_steps.append(step)
        return dependent_steps

    def validate_chain(self) -> tuple[bool, list[str]]:
        """
        验证推理链的完整性

        Returns:
            (是否有效, 错误消息列表)
        """
        errors = []

        # 检查依赖关系是否存在
        for step in self.steps:
            for dep_id in step.dependencies:
                if dep_id not in self.step_map:
                    errors.append(f"Step {step.step_id} depends on non-existent step {dep_id}")

        # 检查循环依赖
        if self._has_circular_dependency():
            errors.append("Circular dependency detected in reasoning chain")

        # 检查步骤编号连续性
        expected_numbers = list(range(1, len(self.steps) + 1))
        actual_numbers = sorted([s.step_number for s in self.steps])
        if actual_numbers != expected_numbers:
            errors.append(f"Step numbers are not consecutive: {actual_numbers}")

        return len(errors) == 0, errors

    def _has_circular_dependency(self) -> bool:
        """
        检查是否存在循环依赖

        Returns:
            是否存在循环依赖
        """
        visited = set()
        rec_stack = set()

        def has_cycle(step_id: str) -> bool:
            visited.add(step_id)
            rec_stack.add(step_id)

            step = self.step_map.get(step_id)
            if step:
                for dep_id in step.dependencies:
                    if dep_id not in visited:
                        if has_cycle(dep_id):
                            return True
                    elif dep_id in rec_stack:
                        return True

            rec_stack.remove(step_id)
            return False

        for step_id in self.step_map:
            if step_id not in visited:
                if has_cycle(step_id):
                    return True

        return False

    def get_chain_summary(self) -> str:
        """
        生成推理链摘要

        Returns:
            摘要文本
        """
        if not self.steps:
            return "Empty reasoning chain"

        total_steps = len(self.steps)
        avg_confidence = sum(s.confidence for s in self.steps) / total_steps
        min_confidence = min(s.confidence for s in self.steps)
        max_confidence = max(s.confidence for s in self.steps)

        # 找出低置信度步骤
        low_confidence_steps = [s for s in self.steps if s.confidence < 0.6]

        summary_parts = [
            f"Reasoning chain contains {total_steps} steps",
            f"Average confidence: {avg_confidence:.2f}",
            f"Confidence range: [{min_confidence:.2f}, {max_confidence:.2f}]",
        ]

        if low_confidence_steps:
            summary_parts.append(
                f"Warning: {len(low_confidence_steps)} steps have low confidence (<0.6)"
            )

        return ". ".join(summary_parts)

    def clear(self):
        """清空推理链"""
        self.steps = []
        self.step_map = {}
        self.step_counter = 0
        logger.debug("Reasoning chain cleared")
