"""
Supervisor Agent Module

基于 langgraph-supervisor 的多智能体协调器。
使用 create_supervisor() 创建 Supervisor，负责将任务分派给:
- Deep Research Agent (深度研究)
- Knowledge Retrieval Agent (知识检索)
- Brainstorm Agent (方案头脑风暴)

支持:
- 直接 Handoff 和 Supervisor 双模调度
- Human-in-the-loop 干预
- 状态持久化和检查点
- 审计日志记录
"""

from .config import SupervisorConfig
from .factory import create_grid_supervisor
from .state import SupervisorState

__all__ = [
    "SupervisorConfig",
    "SupervisorState",
    "create_grid_supervisor",
]
