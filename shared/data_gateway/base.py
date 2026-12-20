"""统一数据网关 — 适配器基类定义

提供三层抽象:
- ExternalSystemAdapter: 通用外部系统适配器
- ScadaProtocolAdapter: SCADA 协议适配器 (IEC 104/Modbus/DNP3)
- CIMExchangeAdapter: CIM 模型交换适配器 (IEC 61970/61968)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from typing import Any, Optional


class AdapterStatus(StrEnum):
    """适配器连接状态"""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    DEGRADED = "degraded"


@dataclass
class DataQuery:
    """数据查询请求"""

    source: str
    query_type: str
    parameters: dict[str, Any] = field(default_factory=dict)
    time_range: tuple[str, str] | None = None
    max_records: int = 1000


@dataclass
class DataBatch:
    """批量数据结果"""

    source: str
    records: list[dict[str, Any]]
    timestamp: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.records)

    @property
    def empty(self) -> bool:
        return len(self.records) == 0


@dataclass
class HealthStatus:
    """适配器健康状态"""

    healthy: bool
    latency_ms: float
    details: dict[str, Any] = field(default_factory=dict)
    adapter_status: AdapterStatus = AdapterStatus.DISCONNECTED


class ExternalSystemAdapter(ABC):
    """外部系统适配器基类

    所有外部系统对接都应继承此基类，提供统一的
    连接管理、数据读写和健康检查接口。
    """

    def __init__(self, name: str, config: dict[str, Any] | None = None) -> None:
        self.name = name
        self.config = config or {}
        self._status = AdapterStatus.DISCONNECTED

    @property
    def status(self) -> AdapterStatus:
        return self._status

    @abstractmethod
    async def connect(self) -> None:
        """建立与外部系统的连接"""
        ...

    @abstractmethod
    async def disconnect(self) -> None:
        """断开与外部系统的连接"""
        ...

    @abstractmethod
    async def read_data(self, query: DataQuery) -> DataBatch:
        """从外部系统读取数据"""
        ...

    @abstractmethod
    async def write_data(self, data: DataBatch) -> dict[str, Any]:
        """向外部系统写入数据"""
        ...

    @abstractmethod
    async def health_check(self) -> HealthStatus:
        """执行健康检查"""
        ...


class ScadaProtocolAdapter(ExternalSystemAdapter):
    """SCADA 协议适配器基类

    用于 IEC 104、Modbus TCP、DNP3 等 SCADA 通信协议。
    在 ExternalSystemAdapter 基础上增加量测读取和遥控命令接口。
    """

    @abstractmethod
    async def send_command(self, command: dict[str, Any]) -> dict[str, Any]:
        """发送遥控命令 (遥控/遥调)"""
        ...

    @abstractmethod
    async def read_measurements(self, point_ids: list[int]) -> DataBatch:
        """读取指定量测点数据 (遥测/遥信)"""
        ...


class CIMExchangeAdapter(ExternalSystemAdapter):
    """CIM 模型交换适配器基类

    用于 IEC 61970 (CIM for EMS) 和 IEC 61968 (CIM for DMS) 数据交换。
    在 ExternalSystemAdapter 基础上增加 CIM 模型导入导出接口。
    """

    @abstractmethod
    async def import_cim(self, document: Any) -> dict[str, Any]:
        """导入 CIM 模型文档 (RDF/XML)"""
        ...

    @abstractmethod
    async def export_cim(self, scope: dict[str, Any]) -> Any:
        """导出 CIM 模型文档"""
        ...
