"""数据网关工厂 — 从配置文件自动注册和创建适配器

Usage::

    from shared.data_gateway.factory import create_registry_from_config

    registry = create_registry_from_config("configs/data_gateway.yaml")
    await registry.connect_all()
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, Type

import yaml

from .adapters.d5000 import D5000CIMAdapter, IEC104Adapter
from .adapters.huayun import HuayunRESTAdapter, HuayunSOAPAdapter
from .base import ExternalSystemAdapter
from .registry import AdapterRegistry

logger = logging.getLogger(__name__)

# 内置适配器类型映射
_BUILTIN_TYPES: dict[str, type[ExternalSystemAdapter]] = {
    "d5000_cim": D5000CIMAdapter,
    "d5000_iec104": IEC104Adapter,
    "huayun_rest": HuayunRESTAdapter,
    "huayun_soap": HuayunSOAPAdapter,
}

# 环境变量替换正则: ${VAR_NAME:default_value} 或 ${VAR_NAME}
_ENV_VAR_PATTERN = re.compile(r"\$\{([^}:]+)(?::([^}]*))?\}")


def _resolve_env_vars(value: Any) -> Any:
    """递归解析配置中的环境变量引用"""
    if isinstance(value, str):

        def _replace(match: re.Match) -> str:
            var_name = match.group(1)
            default = match.group(2) if match.group(2) is not None else ""
            return os.environ.get(var_name, default)

        return _ENV_VAR_PATTERN.sub(_replace, value)

    if isinstance(value, dict):
        return {k: _resolve_env_vars(v) for k, v in value.items()}

    if isinstance(value, list):
        return [_resolve_env_vars(item) for item in value]

    return value


def load_config(config_path: str | Path) -> dict[str, Any]:
    """加载并解析数据网关配置文件

    自动替换 ${ENV_VAR:default} 格式的环境变量引用。
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}")

    with open(path) as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ValueError(f"Invalid config format in {path}")

    return _resolve_env_vars(raw)


def create_registry_from_config(
    config_path: str | Path,
) -> AdapterRegistry:
    """从配置文件创建并初始化适配器注册中心

    1. 加载 YAML 配置
    2. 注册所有适配器类型
    3. 创建 enabled 的适配器实例

    Args:
        config_path: 配置文件路径

    Returns:
        初始化完成的 AdapterRegistry
    """
    config = load_config(config_path)
    registry = AdapterRegistry()

    # 注册内置类型
    for type_name, adapter_class in _BUILTIN_TYPES.items():
        registry.register_type(type_name, adapter_class)

    # 注册配置文件中声明的自定义类型 (如果有)
    for type_name in config.get("adapter_types", {}):
        if type_name not in _BUILTIN_TYPES:
            logger.warning(
                "Custom adapter type '%s' requires manual registration",
                type_name,
            )

    # 创建适配器实例
    adapters_config = config.get("adapters", {})
    for instance_name, instance_cfg in adapters_config.items():
        if not isinstance(instance_cfg, dict):
            continue

        enabled = instance_cfg.get("enabled", True)
        if not enabled:
            logger.info("Skipping disabled adapter: %s", instance_name)
            continue

        type_name = instance_cfg.get("type", "")
        adapter_config = instance_cfg.get("config", {})

        try:
            registry.create(instance_name, type_name, config=adapter_config)
        except Exception:
            logger.exception(
                "Failed to create adapter '%s' (type=%s)",
                instance_name,
                type_name,
            )

    logger.info(
        "Registry initialized: %d types, %d instances",
        len(registry.list_types()),
        len(registry.list_instances()),
    )
    return registry
