"""API 契约管理

提供跨服务 API 契约定义和验证:
- ServiceContract: 服务契约基类
- ContractRegistry: 契约注册中心
- 预定义契约: 数据网关、GMCP、ISDP、FCDS
"""

from .base import (ContractRegistry, ContractViolationError, EndpointContract,
                   ServiceContract)

__all__ = [
    "ContractRegistry",
    "ContractViolationError",
    "EndpointContract",
    "ServiceContract",
]
