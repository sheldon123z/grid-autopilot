"""统一事件总线抽象

提供服务间事件发布/订阅的统一接口。
支持内存实现 (开发/测试) 和 Kafka 实现 (生产)。

Usage::

    from shared.data_gateway.internal.event_bus import InMemoryEventBus

    bus = InMemoryEventBus()
    bus.subscribe("alarm.created", handle_alarm)
    await bus.publish("alarm.created", {"alarm_id": "...", "severity": "critical"})
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# 事件处理器类型: async (topic, payload) -> None
EventHandler = Callable[[str, dict[str, Any]], Awaitable[None]]


@dataclass
class Event:
    """事件消息"""

    topic: str
    payload: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    source: str = ""
    event_id: str = ""


class EventBus(ABC):
    """事件总线抽象基类"""

    @abstractmethod
    async def publish(
        self,
        topic: str,
        payload: dict[str, Any],
        source: str = "",
    ) -> None:
        """发布事件"""
        ...

    @abstractmethod
    def subscribe(
        self,
        topic: str,
        handler: EventHandler,
    ) -> None:
        """订阅事件"""
        ...

    @abstractmethod
    def unsubscribe(
        self,
        topic: str,
        handler: EventHandler,
    ) -> None:
        """取消订阅"""
        ...


class InMemoryEventBus(EventBus):
    """内存事件总线 (开发/测试用)

    事件同步分发给所有订阅者。
    不支持持久化和跨进程通信。
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._history: list[Event] = []
        self._max_history = 1000

    async def publish(
        self,
        topic: str,
        payload: dict[str, Any],
        source: str = "",
    ) -> None:
        event = Event(topic=topic, payload=payload, source=source)

        # 记录历史
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]

        # 分发给订阅者
        handlers = self._handlers.get(topic, [])
        # 也支持通配符订阅 (e.g., "alarm.*")
        for pattern, pattern_handlers in self._handlers.items():
            if pattern.endswith(".*") and topic.startswith(pattern[:-2]):
                handlers = handlers + pattern_handlers

        for handler in handlers:
            try:
                await handler(topic, payload)
            except Exception:
                logger.exception(
                    "Event handler error: topic=%s handler=%s",
                    topic,
                    handler.__name__,
                )

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        if handler not in self._handlers[topic]:
            self._handlers[topic].append(handler)
            logger.debug("Subscribed to '%s': %s", topic, handler.__name__)

    def unsubscribe(self, topic: str, handler: EventHandler) -> None:
        handlers = self._handlers.get(topic, [])
        if handler in handlers:
            handlers.remove(handler)
            logger.debug("Unsubscribed from '%s': %s", topic, handler.__name__)

    @property
    def history(self) -> list[Event]:
        """获取事件历史 (只读)"""
        return list(self._history)

    def clear_history(self) -> None:
        """清空事件历史"""
        self._history.clear()


# 标准事件主题定义
class Topics:
    """预定义事件主题"""

    # 告警事件
    ALARM_CREATED = "alarm.created"
    ALARM_ACKNOWLEDGED = "alarm.acknowledged"
    ALARM_CLEARED = "alarm.cleared"

    # 量测数据
    MEASUREMENT_BATCH = "measurement.batch"
    MEASUREMENT_ANOMALY = "measurement.anomaly"

    # 模型变更
    CIM_IMPORTED = "cim.imported"
    CIM_UPDATED = "cim.updated"
    TOPOLOGY_CHANGED = "topology.changed"

    # 适配器状态
    ADAPTER_CONNECTED = "adapter.connected"
    ADAPTER_DISCONNECTED = "adapter.disconnected"
    ADAPTER_ERROR = "adapter.error"

    # 命令执行
    COMMAND_SENT = "command.sent"
    COMMAND_CONFIRMED = "command.confirmed"
    COMMAND_FAILED = "command.failed"
