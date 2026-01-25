"""
故障定位器

基于多种方法进行故障位置定位和融合。
"""

import logging
import random
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class LocationMethod(str, Enum):
    """定位方法枚举"""

    IMPEDANCE = "impedance"  # 阻抗法
    TRAVELING_WAVE = "traveling_wave"  # 行波法
    GRAPH_BASED = "graph_based"  # 基于图的拓扑分析
    PATTERN_MATCHING = "pattern_matching"  # 模式匹配
    STATISTICAL = "statistical"  # 统计分析


class FaultLocation(BaseModel):
    """故障位置"""

    device_id: str = Field(description="设备ID")
    device_name: Optional[str] = Field(None, description="设备名称")
    device_type: Optional[str] = Field(None, description="设备类型")
    section: Optional[str] = Field(None, description="区段/间隔")
    substation: Optional[str] = Field(None, description="变电站")
    voltage_level: Optional[float] = Field(None, description="电压等级（kV）")
    probability: float = Field(ge=0.0, le=1.0, description="概率")
    distance_from_source: Optional[float] = Field(None, description="距离源点距离（km）")
    method: LocationMethod = Field(description="定位方法")
    confidence_interval: Optional[Tuple[float, float]] = Field(None, description="置信区间（km）")


class TopologyInfo(BaseModel):
    """拓扑信息"""

    device_id: str
    upstream_devices: List[str] = Field(default_factory=list)
    downstream_devices: List[str] = Field(default_factory=list)
    substation: str
    voltage_level: float
    device_type: str


class MeasurementData(BaseModel):
    """测量数据"""

    device_id: str
    voltage: Optional[float] = None
    current: Optional[float] = None
    impedance: Optional[float] = None
    timestamp: datetime


class FaultLocator:
    """故障定位器基类"""

    def locate(
        self,
        fault_type: str,
        measurements: List[MeasurementData],
        topology: Dict[str, TopologyInfo],
        alarm_devices: List[str],
    ) -> List[FaultLocation]:
        """
        定位故障位置

        Args:
            fault_type: 故障类型
            measurements: 测量数据
            topology: 拓扑信息
            alarm_devices: 告警设备ID列表

        Returns:
            故障位置列表（按概率降序）
        """
        raise NotImplementedError


class MockFaultLocator(FaultLocator):
    """模拟故障定位器"""

    def __init__(self, location_precision: float = 100.0):
        self.location_precision = location_precision
        self._initialize_location_db()

    def _initialize_location_db(self):
        """初始化模拟定位数据库"""
        self.device_db = {
            "DEVICE_001": {
                "name": "110kV主变#1",
                "type": "transformer",
                "substation": "中心变电站",
                "voltage_level": 110.0,
            },
            "DEVICE_002": {
                "name": "110kV线路L1",
                "type": "line",
                "substation": "中心变电站",
                "voltage_level": 110.0,
            },
            "DEVICE_003": {
                "name": "断路器CB-101",
                "type": "circuit_breaker",
                "substation": "中心变电站",
                "voltage_level": 110.0,
            },
            "DEVICE_004": {
                "name": "母线BUS-A",
                "type": "busbar",
                "substation": "中心变电站",
                "voltage_level": 110.0,
            },
        }

    def locate(
        self,
        fault_type: str,
        measurements: List[MeasurementData],
        topology: Dict[str, TopologyInfo],
        alarm_devices: List[str],
    ) -> List[FaultLocation]:
        """定位故障（多方法融合）"""

        logger.info(f"Locating {fault_type} fault with {len(measurements)} measurements")

        locations = []

        # 方法1: 基于阻抗的定位
        impedance_locations = self._impedance_based_location(measurements)
        locations.extend(impedance_locations)

        # 方法2: 基于行波的定位
        traveling_wave_locations = self._traveling_wave_location(measurements)
        locations.extend(traveling_wave_locations)

        # 方法3: 基于图拓扑的分析
        graph_locations = self._graph_based_location(topology, alarm_devices)
        locations.extend(graph_locations)

        # 方法4: 基于模式匹配
        pattern_locations = self._pattern_matching_location(fault_type, alarm_devices)
        locations.extend(pattern_locations)

        # 融合多种方法的结果
        fused_locations = self._fuse_locations(locations)

        # 按概率降序排序
        fused_locations.sort(key=lambda x: x.probability, reverse=True)

        logger.info(f"Location complete: {len(fused_locations)} candidates identified")

        return fused_locations[:10]  # 返回前10个最可能的位置

    def _impedance_based_location(self, measurements: List[MeasurementData]) -> List[FaultLocation]:
        """基于阻抗的定位"""
        locations = []

        for measurement in measurements:
            if measurement.impedance is not None:
                # 简化的阻抗定位公式: distance = impedance / unit_impedance
                unit_impedance = 0.4  # Ω/km (假设值)
                distance = measurement.impedance / unit_impedance

                device_info = self.device_db.get(
                    measurement.device_id,
                    {
                        "name": "Unknown",
                        "type": "unknown",
                        "substation": "Unknown",
                        "voltage_level": 0,
                    },
                )

                locations.append(
                    FaultLocation(
                        device_id=measurement.device_id,
                        device_name=device_info["name"],
                        device_type=device_info["type"],
                        substation=device_info["substation"],
                        voltage_level=device_info["voltage_level"],
                        probability=0.7,  # 基础概率
                        distance_from_source=distance,
                        method=LocationMethod.IMPEDANCE,
                        confidence_interval=(
                            distance - self.location_precision / 1000,
                            distance + self.location_precision / 1000,
                        ),
                    )
                )

        return locations

    def _traveling_wave_location(self, measurements: List[MeasurementData]) -> List[FaultLocation]:
        """基于行波的定位"""
        locations = []

        # 行波定位需要多个测点的时间差
        if len(measurements) >= 2:
            # 模拟行波定位
            for measurement in measurements[:2]:
                # 假设已经通过行波分析得到距离
                distance = random.uniform(5.0, 15.0)  # km

                device_info = self.device_db.get(
                    measurement.device_id,
                    {
                        "name": "Unknown",
                        "type": "unknown",
                        "substation": "Unknown",
                        "voltage_level": 0,
                    },
                )

                locations.append(
                    FaultLocation(
                        device_id=measurement.device_id,
                        device_name=device_info["name"],
                        device_type=device_info["type"],
                        substation=device_info["substation"],
                        voltage_level=device_info["voltage_level"],
                        probability=0.85,  # 行波法精度较高
                        distance_from_source=distance,
                        method=LocationMethod.TRAVELING_WAVE,
                        confidence_interval=(distance - 0.05, distance + 0.05),
                    )
                )

        return locations

    def _graph_based_location(
        self, topology: Dict[str, TopologyInfo], alarm_devices: List[str]
    ) -> List[FaultLocation]:
        """基于图拓扑的分析"""
        locations = []

        if not alarm_devices:
            return locations

        # 分析告警设备的拓扑关系
        for device_id in alarm_devices:
            topo_info = topology.get(device_id)
            if topo_info:
                # 根据拓扑位置评估故障概率
                # 有告警的设备及其下游设备最可能是故障点
                probability = 0.8

                locations.append(
                    FaultLocation(
                        device_id=device_id,
                        device_name=f"{topo_info.device_type}_{device_id}",
                        device_type=topo_info.device_type,
                        substation=topo_info.substation,
                        voltage_level=topo_info.voltage_level,
                        probability=probability,
                        method=LocationMethod.GRAPH_BASED,
                    )
                )

                # 检查下游设备
                for downstream_id in topo_info.downstream_devices[:3]:
                    downstream_topo = topology.get(downstream_id)
                    if downstream_topo:
                        locations.append(
                            FaultLocation(
                                device_id=downstream_id,
                                device_name=f"{downstream_topo.device_type}_{downstream_id}",
                                device_type=downstream_topo.device_type,
                                substation=downstream_topo.substation,
                                voltage_level=downstream_topo.voltage_level,
                                probability=0.6,
                                method=LocationMethod.GRAPH_BASED,
                            )
                        )

        return locations

    def _pattern_matching_location(
        self, fault_type: str, alarm_devices: List[str]
    ) -> List[FaultLocation]:
        """基于模式匹配的定位"""
        locations = []

        # 基于故障类型和历史模式推断可能位置
        fault_patterns = {
            "short_circuit": ["line", "circuit_breaker"],
            "ground_fault": ["line", "transformer"],
            "overload": ["transformer", "line"],
            "equipment_failure": ["transformer", "circuit_breaker"],
        }

        likely_device_types = fault_patterns.get(fault_type, ["unknown"])

        # 在告警设备中查找匹配类型
        for device_id in alarm_devices:
            device_info = self.device_db.get(device_id)
            if device_info and device_info["type"] in likely_device_types:
                locations.append(
                    FaultLocation(
                        device_id=device_id,
                        device_name=device_info["name"],
                        device_type=device_info["type"],
                        substation=device_info["substation"],
                        voltage_level=device_info["voltage_level"],
                        probability=0.75,
                        method=LocationMethod.PATTERN_MATCHING,
                    )
                )

        return locations

    def _fuse_locations(self, locations: List[FaultLocation]) -> List[FaultLocation]:
        """融合多种方法的定位结果"""

        # 按设备ID分组
        device_locations: Dict[str, List[FaultLocation]] = {}
        for loc in locations:
            if loc.device_id not in device_locations:
                device_locations[loc.device_id] = []
            device_locations[loc.device_id].append(loc)

        fused = []

        # 对每个设备的多个定位结果进行融合
        for device_id, locs in device_locations.items():
            if len(locs) == 1:
                fused.append(locs[0])
            else:
                # 加权融合
                weights = {
                    LocationMethod.TRAVELING_WAVE: 0.35,
                    LocationMethod.IMPEDANCE: 0.25,
                    LocationMethod.GRAPH_BASED: 0.25,
                    LocationMethod.PATTERN_MATCHING: 0.15,
                }

                total_prob = sum(loc.probability * weights.get(loc.method, 0.1) for loc in locs)
                total_weight = sum(weights.get(loc.method, 0.1) for loc in locs)
                fused_prob = total_prob / total_weight if total_weight > 0 else 0.5

                # 使用置信度最高方法的其他信息
                best_loc = max(locs, key=lambda x: x.probability)

                fused.append(
                    FaultLocation(
                        device_id=device_id,
                        device_name=best_loc.device_name,
                        device_type=best_loc.device_type,
                        section=best_loc.section,
                        substation=best_loc.substation,
                        voltage_level=best_loc.voltage_level,
                        probability=min(fused_prob, 1.0),
                        distance_from_source=best_loc.distance_from_source,
                        method=best_loc.method,
                        confidence_interval=best_loc.confidence_interval,
                    )
                )

        return fused

    def refine_location(
        self, initial_location: FaultLocation, additional_measurements: List[MeasurementData]
    ) -> FaultLocation:
        """精化故障定位"""

        # 使用额外的测量数据提高定位精度
        if additional_measurements:
            # 重新计算概率
            new_probability = min(initial_location.probability * 1.1, 1.0)

            # 缩小置信区间
            if initial_location.confidence_interval:
                old_range = (
                    initial_location.confidence_interval[1]
                    - initial_location.confidence_interval[0]
                )
                new_range = old_range * 0.8
                mid_point = (
                    initial_location.confidence_interval[0]
                    + initial_location.confidence_interval[1]
                ) / 2
                new_interval = (mid_point - new_range / 2, mid_point + new_range / 2)
            else:
                new_interval = None

            return FaultLocation(
                device_id=initial_location.device_id,
                device_name=initial_location.device_name,
                device_type=initial_location.device_type,
                section=initial_location.section,
                substation=initial_location.substation,
                voltage_level=initial_location.voltage_level,
                probability=new_probability,
                distance_from_source=initial_location.distance_from_source,
                method=initial_location.method,
                confidence_interval=new_interval,
            )

        return initial_location
