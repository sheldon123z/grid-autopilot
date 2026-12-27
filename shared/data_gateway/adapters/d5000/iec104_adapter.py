"""D5000 IEC 60870-5-104 协议适配器

基于 IEC 104 标准实现 SCADA 数据采集和遥控命令下发。
框架实现: 使用模拟数据生成器，不做实际 TCP 连接。

典型 D5000 遥测数据范围:
- 电压: 110kV / 220kV / 500kV
- 功率: 0-1000 MW
- 电流: 0-2000 A
"""

from __future__ import annotations

import logging
import random
import time
from datetime import datetime
from typing import Any

from ...base import (AdapterStatus, DataBatch, DataQuery, HealthStatus,
                     ScadaProtocolAdapter)
from ...exchange.measurement import (MeasurementBatch, MeasurementPoint,
                                     MeasurementType, QualityFlag)
from .models import ASDUTypeId, CauseOfTransmission, D5000StationConfig

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Mock Data Generator
# ---------------------------------------------------------------------------


class _MockDataGenerator:
    """D5000 SCADA 模拟数据生成器

    生成符合电力系统实际范围的遥测/遥信数据。
    """

    # 电压等级和典型值范围
    VOLTAGE_PROFILES = {
        500: {"min": 490.0, "max": 525.0, "unit": "kV"},
        220: {"min": 215.0, "max": 235.0, "unit": "kV"},
        110: {"min": 107.0, "max": 117.0, "unit": "kV"},
        35: {"min": 33.5, "max": 37.5, "unit": "kV"},
        10: {"min": 9.5, "max": 10.5, "unit": "kV"},
    }

    @staticmethod
    def generate_voltage(voltage_level_kv: int = 220) -> float:
        profile = _MockDataGenerator.VOLTAGE_PROFILES.get(
            voltage_level_kv,
            {"min": voltage_level_kv * 0.95, "max": voltage_level_kv * 1.05},
        )
        return round(random.uniform(profile["min"], profile["max"]), 2)

    @staticmethod
    def generate_power() -> float:
        """生成有功功率 (0-1000 MW)"""
        return round(random.uniform(0.0, 1000.0), 2)

    @staticmethod
    def generate_reactive_power() -> float:
        """生成无功功率 (-500 ~ 500 Mvar)"""
        return round(random.uniform(-500.0, 500.0), 2)

    @staticmethod
    def generate_current() -> float:
        """生成电流 (0-2000 A)"""
        return round(random.uniform(0.0, 2000.0), 2)

    @staticmethod
    def generate_frequency() -> float:
        """生成频率 (49.9-50.1 Hz)"""
        return round(random.uniform(49.90, 50.10), 3)

    @staticmethod
    def generate_switch_state() -> int:
        """生成开关状态 (0=分, 1=合)"""
        return random.choice([0, 1])

    @staticmethod
    def generate_measurement(
        point_id: int,
        name: str = "",
        measurement_type: MeasurementType = MeasurementType.TELEMETRY,
        voltage_level_kv: int = 220,
    ) -> MeasurementPoint:
        """生成单个模拟量测点"""
        gen = _MockDataGenerator

        if measurement_type == MeasurementType.STATUS:
            return MeasurementPoint(
                point_id=point_id,
                name=name or f"DI_{point_id}",
                measurement_type=MeasurementType.STATUS,
                value=float(gen.generate_switch_state()),
                quality=QualityFlag.GOOD,
                unit="",
            )

        # 随机选择一种遥测类型
        telemetry_type = random.choice(["voltage", "power", "current", "frequency"])
        if telemetry_type == "voltage":
            value = gen.generate_voltage(voltage_level_kv)
            unit = "kV"
        elif telemetry_type == "power":
            value = gen.generate_power()
            unit = "MW"
        elif telemetry_type == "current":
            value = gen.generate_current()
            unit = "A"
        else:
            value = gen.generate_frequency()
            unit = "Hz"

        # 偶尔生成可疑数据 (约 2%)
        quality = QualityFlag.GOOD
        if random.random() < 0.02:
            quality = random.choice([QualityFlag.SUSPECT, QualityFlag.OLD_DATA])

        return MeasurementPoint(
            point_id=point_id,
            name=name or f"AI_{point_id}",
            measurement_type=MeasurementType.TELEMETRY,
            value=value,
            quality=quality,
            unit=unit,
        )


# ---------------------------------------------------------------------------
# IEC 104 Adapter
# ---------------------------------------------------------------------------


class IEC104Adapter(ScadaProtocolAdapter):
    """D5000 IEC 60870-5-104 SCADA 适配器

    负责通过 IEC 104 协议与 D5000 系统交互:
    - 接收遥测/遥信实时数据
    - 发送遥控/遥调命令
    - 总召唤和累计量召唤

    当前为框架实现，使用模拟数据生成器。

    Config keys:
        stations: list[D5000StationConfig] — 厂站配置列表
        general_interrogation_interval: 总召唤周期 (秒, 默认 900)
    """

    def __init__(self, name: str, config: dict[str, Any] | None = None) -> None:
        super().__init__(name=name, config=config)
        self._stations: list[D5000StationConfig] = []
        self._mock_gen = _MockDataGenerator()
        self._connected_since: datetime | None = None
        self._gi_interval = self.config.get("general_interrogation_interval", 900)

        # 解析厂站配置
        for station_cfg in self.config.get("stations", []):
            if isinstance(station_cfg, dict):
                self._stations.append(D5000StationConfig(**station_cfg))
            elif isinstance(station_cfg, D5000StationConfig):
                self._stations.append(station_cfg)

    async def connect(self) -> None:
        """建立 IEC 104 连接 (模拟)"""
        self._status = AdapterStatus.CONNECTING
        logger.info(
            "[%s] Connecting IEC 104 to %d stations",
            self.name,
            len(self._stations),
        )
        self._status = AdapterStatus.CONNECTED
        self._connected_since = datetime.utcnow()
        logger.info("[%s] IEC 104 connected", self.name)

    async def disconnect(self) -> None:
        """断开 IEC 104 连接"""
        self._status = AdapterStatus.DISCONNECTED
        self._connected_since = None
        logger.info("[%s] IEC 104 disconnected", self.name)

    async def read_data(self, query: DataQuery) -> DataBatch:
        """读取 SCADA 数据 (通用接口)"""
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        point_count = query.parameters.get("count", 10)
        voltage_kv = query.parameters.get("voltage_level_kv", 220)

        points = [
            self._mock_gen.generate_measurement(
                point_id=i,
                voltage_level_kv=voltage_kv,
            )
            for i in range(point_count)
        ]

        return DataBatch(
            source=f"d5000_iec104:{self.name}",
            records=[p.model_dump() for p in points],
            timestamp=datetime.utcnow().isoformat(),
            metadata={
                "protocol": "IEC 60870-5-104",
                "query_type": query.query_type,
                "point_count": len(points),
            },
        )

    async def write_data(self, data: DataBatch) -> dict[str, Any]:
        """通过 IEC 104 写入数据 (遥调)"""
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        logger.info(
            "[%s] IEC 104 write: %d records",
            self.name,
            data.count,
        )
        return {"written": data.count, "protocol": "IEC104"}

    async def health_check(self) -> HealthStatus:
        """IEC 104 链路健康检查"""
        start = time.monotonic()
        healthy = self._status == AdapterStatus.CONNECTED
        latency = (time.monotonic() - start) * 1000

        return HealthStatus(
            healthy=healthy,
            latency_ms=latency,
            adapter_status=self._status,
            details={
                "stations": len(self._stations),
                "protocol": "IEC 60870-5-104",
                "gi_interval": self._gi_interval,
                "connected_since": (
                    self._connected_since.isoformat() if self._connected_since else None
                ),
            },
        )

    async def send_command(self, command: dict[str, Any]) -> dict[str, Any]:
        """发送遥控命令

        Args:
            command: 遥控参数
                - type: "single" | "double" | "setpoint"
                - ioa: 信息体地址
                - value: 遥控值
                - station_id: 厂站编号
                - select_before_operate: 是否选择后执行 (SBO)

        Returns:
            命令执行结果
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        cmd_type = command.get("type", "single")
        ioa = command.get("ioa", 0)
        value = command.get("value", 0)
        sbo = command.get("select_before_operate", True)

        # 确定 ASDU 类型
        asdu_type_map = {
            "single": ASDUTypeId.C_SC_NA_1,
            "double": ASDUTypeId.C_DC_NA_1,
            "setpoint": ASDUTypeId.C_SE_NC_1,
            "step": ASDUTypeId.C_RC_NA_1,
        }
        asdu_type = asdu_type_map.get(cmd_type, ASDUTypeId.C_SC_NA_1)

        logger.info(
            "[%s] IEC 104 command: type=%s IOA=%d value=%s ASDU=%d SBO=%s",
            self.name,
            cmd_type,
            ioa,
            value,
            asdu_type.value,
            sbo,
        )

        # 模拟命令执行
        return {
            "success": True,
            "asdu_type": asdu_type.value,
            "ioa": ioa,
            "value": value,
            "cause": CauseOfTransmission.ACTIVATION_CON.value,
            "sbo": sbo,
        }

    async def read_measurements(self, point_ids: list[int]) -> DataBatch:
        """读取指定量测点数据

        Args:
            point_ids: 信息体地址列表

        Returns:
            包含各量测点数据的 DataBatch
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        points = [self._mock_gen.generate_measurement(point_id=pid) for pid in point_ids]

        return DataBatch(
            source=f"d5000_iec104:{self.name}",
            records=[p.model_dump() for p in points],
            timestamp=datetime.utcnow().isoformat(),
            metadata={
                "protocol": "IEC 60870-5-104",
                "requested_points": len(point_ids),
            },
        )

    async def general_interrogation(self, station_id: int = 0) -> DataBatch:
        """执行总召唤 (GI)

        Args:
            station_id: 厂站编号 (0 表示所有站)

        Returns:
            总召唤返回的全部量测数据
        """
        if self._status != AdapterStatus.CONNECTED:
            raise ConnectionError(f"[{self.name}] Not connected")

        logger.info(
            "[%s] General interrogation: station_id=%d",
            self.name,
            station_id,
        )

        # 模拟总召唤返回 100 个量测点
        points = [
            self._mock_gen.generate_measurement(
                point_id=i,
                voltage_level_kv=random.choice([110, 220, 500]),
            )
            for i in range(100)
        ]

        return DataBatch(
            source=f"d5000_iec104:{self.name}",
            records=[p.model_dump() for p in points],
            timestamp=datetime.utcnow().isoformat(),
            metadata={
                "protocol": "IEC 60870-5-104",
                "cause": CauseOfTransmission.INTERROGATED.value,
                "station_id": station_id,
                "asdu_type": ASDUTypeId.C_IC_NA_1.value,
            },
        )
