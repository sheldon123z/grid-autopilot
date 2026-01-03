"""
Shared data models and schemas.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class AgentState(str, Enum):
    """智能体状态"""
    IDLE = "idle"
    RUNNING = "running"
    WAITING = "waiting"
    ERROR = "error"
    STOPPED = "stopped"


class MessageType(str, Enum):
    """智能体消息类型"""
    TASK_ASSIGN = "task_assign"
    TASK_RESULT = "task_result"
    STATE_UPDATE = "state_update"
    REQUEST_INFO = "request_info"
    COORDINATION = "coordination"
    ALERT = "alert"


@dataclass
class AgentMessage:
    """智能体间通信消息"""
    sender: str
    receiver: str
    msg_type: MessageType
    content: dict[str, Any]
    timestamp: datetime
    priority: int = 0
    correlation_id: Optional[str] = None


@dataclass
class GridState:
    """电网状态"""
    timestamp: datetime
    topology: dict[str, Any]
    measurements: dict[str, float]
    alarms: list[dict[str, Any]]
    switches: dict[str, bool]
