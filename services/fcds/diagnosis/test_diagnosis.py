"""
测试故障诊断服务

简单的测试脚本来验证诊断引擎的功能。
"""

from datetime import datetime

from .diagnosis_engine import DiagnosisEngine, DiagnosisRequest
from .fault_classifier import AlarmInfo, ElectricalFeatures
from .fault_locator import MeasurementData, TopologyInfo


def test_short_circuit_diagnosis():
    """测试短路故障诊断"""

    print("\n" + "=" * 60)
    print("测试场景: 短路故障诊断")
    print("=" * 60 + "\n")

    # 创建诊断引擎
    engine = DiagnosisEngine(confidence_threshold=0.75)

    # 构建测试数据 - 模拟短路故障
    electrical_features = ElectricalFeatures(
        voltage_a=85.0,  # 电压骤降
        voltage_b=86.5,
        voltage_c=84.2,
        current_a=2500.0,  # 大电流
        current_b=2480.0,
        current_c=2520.0,
        frequency=50.0,
        active_power=180.0,
        reactive_power=50.0,
        power_factor=0.85,
        thd=4.2,
    )

    # 告警信息
    alarms = [
        AlarmInfo(
            alarm_id="ALM_001",
            device_id="DEVICE_001",
            alarm_type="overcurrent_protection_trip",
            severity="critical",
            message="过流保护动作",
            timestamp=datetime.now(),
        ),
        AlarmInfo(
            alarm_id="ALM_002",
            device_id="DEVICE_001",
            alarm_type="voltage_sag",
            severity="high",
            message="电压骤降告警",
            timestamp=datetime.now(),
        ),
        AlarmInfo(
            alarm_id="ALM_003",
            device_id="DEVICE_002",
            alarm_type="protection_trip",
            severity="high",
            message="断路器跳闸",
            timestamp=datetime.now(),
        ),
    ]

    # 测量数据
    measurements = [
        MeasurementData(
            device_id="DEVICE_001",
            voltage=85.0,
            current=2500.0,
            impedance=0.034,
            timestamp=datetime.now(),
        ),
        MeasurementData(
            device_id="DEVICE_002",
            voltage=88.0,
            current=2400.0,
            impedance=0.037,
            timestamp=datetime.now(),
        ),
    ]

    # 拓扑信息
    topology = {
        "DEVICE_001": TopologyInfo(
            device_id="DEVICE_001",
            upstream_devices=[],
            downstream_devices=["DEVICE_002", "DEVICE_003"],
            substation="中心变电站",
            voltage_level=110.0,
            device_type="transformer",
        ),
        "DEVICE_002": TopologyInfo(
            device_id="DEVICE_002",
            upstream_devices=["DEVICE_001"],
            downstream_devices=["DEVICE_004"],
            substation="中心变电站",
            voltage_level=110.0,
            device_type="line",
        ),
    }

    # 构建诊断请求
    request = DiagnosisRequest(
        request_id="TEST_001",
        event_id="EVT_20240115_001",
        electrical_features=electrical_features,
        alarms=alarms,
        measurements=measurements,
        topology=topology,
    )

    # 执行诊断
    result = engine.diagnose(request)

    # 输出结果
    print(f"诊断状态: {result.status.value}")
    print(
        f"故障类型: {result.primary_fault_type.value if result.primary_fault_type else 'Unknown'}"
    )
    print(f"严重程度: {result.fault_severity.value if result.fault_severity else 'Unknown'}")
    print(f"总体置信度: {result.overall_confidence:.1%}")

    if result.primary_location:
        print("\n故障位置:")
        print(f"  设备ID: {result.primary_location.device_id}")
        print(f"  设备名称: {result.primary_location.device_name}")
        print(f"  设备类型: {result.primary_location.device_type}")
        print(f"  定位概率: {result.primary_location.probability:.1%}")
        if result.primary_location.distance_from_source:
            print(f"  距离: {result.primary_location.distance_from_source:.2f} km")

    print(f"\n诊断耗时: {result.diagnosis_time_ms:.1f} ms")

    print("\n建议措施:")
    for i, action in enumerate(result.recommended_actions, 1):
        print(f"  {i}. {action}")

    print("\n" + "-" * 60)
    print("诊断解释:")
    print("-" * 60)
    print(result.explanation)

    return result


def test_overload_diagnosis():
    """测试过载故障诊断"""

    print("\n" + "=" * 60)
    print("测试场景: 过载故障诊断")
    print("=" * 60 + "\n")

    engine = DiagnosisEngine(confidence_threshold=0.75)

    # 模拟过载情况 - 电流持续较高但无突变
    electrical_features = ElectricalFeatures(
        voltage_a=108.0,  # 电压正常
        voltage_b=109.0,
        voltage_c=107.5,
        current_a=1800.0,  # 电流较高
        current_b=1850.0,
        current_c=1820.0,
        frequency=50.05,
        active_power=320.0,
        reactive_power=60.0,
        power_factor=0.88,
        thd=3.0,
    )

    alarms = [
        AlarmInfo(
            alarm_id="ALM_004",
            device_id="DEVICE_001",
            alarm_type="high_current",
            severity="medium",
            message="电流偏高告警",
            timestamp=datetime.now(),
        ),
        AlarmInfo(
            alarm_id="ALM_005",
            device_id="DEVICE_001",
            alarm_type="temperature_high",
            severity="medium",
            message="设备温度升高",
            timestamp=datetime.now(),
        ),
    ]

    measurements = [
        MeasurementData(
            device_id="DEVICE_001",
            voltage=108.0,
            current=1800.0,
            impedance=0.06,
            timestamp=datetime.now(),
        )
    ]

    topology = {
        "DEVICE_001": TopologyInfo(
            device_id="DEVICE_001",
            upstream_devices=[],
            downstream_devices=["DEVICE_002"],
            substation="中心变电站",
            voltage_level=110.0,
            device_type="transformer",
        )
    }

    request = DiagnosisRequest(
        request_id="TEST_002",
        event_id="EVT_20240115_002",
        electrical_features=electrical_features,
        alarms=alarms,
        measurements=measurements,
        topology=topology,
    )

    result = engine.diagnose(request)

    # 输出结果
    print(f"诊断状态: {result.status.value}")
    print(
        f"故障类型: {result.primary_fault_type.value if result.primary_fault_type else 'Unknown'}"
    )
    print(f"严重程度: {result.fault_severity.value if result.fault_severity else 'Unknown'}")
    print(f"总体置信度: {result.overall_confidence:.1%}")
    print("\n建议措施:")
    for i, action in enumerate(result.recommended_actions, 1):
        print(f"  {i}. {action}")

    return result


def test_diagnosis_statistics():
    """测试诊断统计功能"""

    print("\n" + "=" * 60)
    print("测试场景: 诊断统计")
    print("=" * 60 + "\n")

    engine = DiagnosisEngine(confidence_threshold=0.75)

    # 执行多次诊断以生成统计数据
    test_short_circuit_diagnosis()
    test_overload_diagnosis()

    # 获取统计信息
    stats = engine.get_statistics()

    print(f"总诊断次数: {stats['total_diagnoses']}")
    print(f"平均置信度: {stats['average_confidence']:.1%}")
    print("\n故障类型分布:")
    for fault_type, count in stats["fault_type_distribution"].items():
        print(f"  {fault_type}: {count}次")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("FCDS 故障诊断服务测试")
    print("=" * 60)

    # 测试1: 短路故障
    result1 = test_short_circuit_diagnosis()

    # 测试2: 过载故障
    result2 = test_overload_diagnosis()

    # 测试3: 统计信息
    test_diagnosis_statistics()

    print("\n" + "=" * 60)
    print("所有测试完成")
    print("=" * 60 + "\n")
