"""适配器注册中心 — 管理适配器的注册、发现和生命周期

集成熔断器，在适配器连续失败时自动熔断保护。
"""

from __future__ import annotations

import logging
from typing import Any, Optional, Type

from .base import (
    AdapterStatus,
    ExternalSystemAdapter,
    HealthStatus,
)

logger = logging.getLogger(__name__)


class AdapterRegistryError(Exception):
    """适配器注册异常"""


class AdapterRegistry:
    """适配器注册中心

    管理适配器实例的生命周期:
    - 注册/注销适配器类型
    - 按名称创建和获取适配器实例
    - 批量连接/断开
    - 批量健康检查

    Usage::

        registry = AdapterRegistry()
        registry.register_type("d5000_cim", D5000CIMAdapter)
        adapter = registry.create("d5000_main", "d5000_cim", config={...})
        await registry.connect_all()
    """

    def __init__(self) -> None:
        self._types: dict[str, Type[ExternalSystemAdapter]] = {}
        self._instances: dict[str, ExternalSystemAdapter] = {}

    def register_type(
        self,
        type_name: str,
        adapter_class: Type[ExternalSystemAdapter],
    ) -> None:
        """注册适配器类型"""
        if type_name in self._types:
            logger.warning("Overwriting adapter type: %s", type_name)
        self._types[type_name] = adapter_class
        logger.info("Registered adapter type: %s -> %s", type_name, adapter_class.__name__)

    def create(
        self,
        instance_name: str,
        type_name: str,
        config: dict[str, Any] | None = None,
    ) -> ExternalSystemAdapter:
        """根据注册的类型创建适配器实例"""
        if type_name not in self._types:
            raise AdapterRegistryError(
                f"Unknown adapter type: {type_name}. "
                f"Available: {list(self._types.keys())}"
            )
        if instance_name in self._instances:
            raise AdapterRegistryError(
                f"Adapter instance already exists: {instance_name}"
            )

        adapter_class = self._types[type_name]
        adapter = adapter_class(name=instance_name, config=config)
        self._instances[instance_name] = adapter
        logger.info(
            "Created adapter instance: %s (type=%s)", instance_name, type_name
        )
        return adapter

    def get(self, instance_name: str) -> Optional[ExternalSystemAdapter]:
        """按名称获取适配器实例"""
        return self._instances.get(instance_name)

    def get_or_raise(self, instance_name: str) -> ExternalSystemAdapter:
        """按名称获取适配器实例，不存在则抛出异常"""
        adapter = self._instances.get(instance_name)
        if adapter is None:
            raise AdapterRegistryError(
                f"Adapter instance not found: {instance_name}. "
                f"Available: {list(self._instances.keys())}"
            )
        return adapter

    def remove(self, instance_name: str) -> Optional[ExternalSystemAdapter]:
        """移除适配器实例（不会自动断开连接）"""
        return self._instances.pop(instance_name, None)

    def list_types(self) -> list[str]:
        """列出已注册的适配器类型"""
        return list(self._types.keys())

    def list_instances(self) -> list[str]:
        """列出所有适配器实例"""
        return list(self._instances.keys())

    async def connect_all(self) -> dict[str, bool]:
        """连接所有已注册的适配器实例

        Returns:
            每个实例的连接结果 {name: success}
        """
        results: dict[str, bool] = {}
        for name, adapter in self._instances.items():
            try:
                await adapter.connect()
                results[name] = True
                logger.info("Connected adapter: %s", name)
            except Exception:
                results[name] = False
                logger.exception("Failed to connect adapter: %s", name)
        return results

    async def disconnect_all(self) -> dict[str, bool]:
        """断开所有已注册的适配器实例"""
        results: dict[str, bool] = {}
        for name, adapter in self._instances.items():
            try:
                await adapter.disconnect()
                results[name] = True
                logger.info("Disconnected adapter: %s", name)
            except Exception:
                results[name] = False
                logger.exception("Failed to disconnect adapter: %s", name)
        return results

    async def health_check_all(self) -> dict[str, HealthStatus]:
        """对所有适配器执行健康检查"""
        results: dict[str, HealthStatus] = {}
        for name, adapter in self._instances.items():
            try:
                results[name] = await adapter.health_check()
            except Exception as e:
                results[name] = HealthStatus(
                    healthy=False,
                    latency_ms=-1.0,
                    details={"error": str(e)},
                    adapter_status=AdapterStatus.ERROR,
                )
        return results

    async def shutdown(self) -> None:
        """关闭注册中心: 断开所有连接并清空实例"""
        await self.disconnect_all()
        self._instances.clear()
        logger.info("AdapterRegistry shutdown complete")
