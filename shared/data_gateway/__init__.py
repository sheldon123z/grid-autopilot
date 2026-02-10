"""统一数据网关 -- 外部系统适配器框架

提供与 D5000、华云等外部电力系统对接的统一抽象层:
- ExternalSystemAdapter: 通用适配器基类
- ScadaProtocolAdapter: SCADA 协议适配器 (IEC 104 等)
- CIMExchangeAdapter: CIM 模型交换适配器 (IEC 61970/61968)
- AdapterRegistry: 适配器注册中心
"""

from .base import (
    AdapterStatus,
    CIMExchangeAdapter,
    DataBatch,
    DataQuery,
    ExternalSystemAdapter,
    HealthStatus,
    ScadaProtocolAdapter,
)
from .registry import AdapterRegistry, AdapterRegistryError

__all__ = [
    "AdapterRegistry",
    "AdapterRegistryError",
    "AdapterStatus",
    "CIMExchangeAdapter",
    "DataBatch",
    "DataQuery",
    "ExternalSystemAdapter",
    "HealthStatus",
    "ScadaProtocolAdapter",
]
