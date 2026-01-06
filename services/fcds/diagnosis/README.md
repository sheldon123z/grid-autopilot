# FCDS Fault Diagnosis Service

故障诊断服务 - 提供电网故障的智能诊断、分类、定位和可解释推理。

## 功能概述

### 核心能力

1. **故障分类** - 基于电气特征和告警信息进行多类型故障识别
2. **故障定位** - 多方法融合的高精度故障位置定位
3. **神经-符号推理** - 结合深度学习和专家规则的可解释诊断
4. **历史分析** - 基于历史案例的模式匹配和验证

### 支持的故障类型

- 短路故障 (Short Circuit)
- 接地故障 (Ground Fault)
- 过载 (Overload)
- 欠压 (Undervoltage)
- 过压 (Overvoltage)
- 三相不平衡 (Phase Imbalance)
- 谐波畸变 (Harmonic Distortion)
- 频率偏移 (Frequency Deviation)
- 绝缘故障 (Insulation Fault)
- 设备故障 (Equipment Failure)
- 保护误动 (Protection Misoperation)

## 架构设计

### 系统组件

```
┌─────────────────────────────────────────────────────┐
│              Fault Diagnosis Engine                 │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │
│  │   Fault      │  │    Fault     │  │ Neural-  │ │
│  │ Classifier   │  │   Locator    │  │ Symbolic │ │
│  │              │  │              │  │ Reasoner │ │
│  └──────────────┘  └──────────────┘  └──────────┘ │
│                                                     │
│  Classification     Multi-method     Rule-based    │
│  - Pattern recog    - Impedance      - Expert      │
│  - Confidence       - Traveling wave - Neural      │
│  - Severity         - Graph-based    - Explainable │
│                     - Fusion                        │
└─────────────────────────────────────────────────────┘
```

### 定位方法

1. **阻抗法** - 基于故障点阻抗计算距离
2. **行波法** - 利用行波传播时间差定位
3. **图拓扑法** - 基于网络拓扑和告警分布
4. **模式匹配** - 基于历史故障模式
5. **多方法融合** - 加权融合提高精度

## API接口

### 1. 健康检查

```http
GET /health
```

**响应示例:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "service": "fcds-diagnosis",
  "version": "1.0.0"
}
```

### 2. 故障诊断

```http
POST /v1/diagnose
```

**请求示例:**
```json
{
  "event_id": "EVT_20240115_001",
  "electrical_features": {
    "voltage_a": 105.5,
    "voltage_b": 106.2,
    "voltage_c": 104.8,
    "current_a": 1250.0,
    "current_b": 1280.0,
    "current_c": 1230.0,
    "frequency": 50.1,
    "active_power": 215.0,
    "reactive_power": 45.0,
    "power_factor": 0.92,
    "thd": 3.5
  },
  "alarms": [
    {
      "alarm_id": "ALM_001",
      "device_id": "DEVICE_001",
      "alarm_type": "overcurrent",
      "severity": "high",
      "message": "过流保护动作",
      "timestamp": "2024-01-15T10:28:00Z"
    }
  ],
  "measurements": [
    {
      "device_id": "DEVICE_001",
      "voltage": 105.5,
      "current": 1250.0,
      "impedance": 0.084,
      "timestamp": "2024-01-15T10:28:00Z"
    }
  ],
  "topology": {
    "DEVICE_001": {
      "device_id": "DEVICE_001",
      "upstream_devices": [],
      "downstream_devices": ["DEVICE_002", "DEVICE_003"],
      "substation": "中心变电站",
      "voltage_level": 110.0,
      "device_type": "transformer"
    }
  }
}
```

**响应示例:**
```json
{
  "request_id": "DIAG_20240115102800_EVT_20240115_001",
  "event_id": "EVT_20240115_001",
  "status": "completed",
  "fault_classifications": [
    {
      "fault_type": "short_circuit",
      "confidence": 0.92,
      "severity": "critical",
      "contributing_factors": [
        "overcurrent",
        "voltage_sag",
        "protection_trip"
      ],
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ],
  "primary_fault_type": "short_circuit",
  "fault_severity": "critical",
  "fault_locations": [
    {
      "device_id": "DEVICE_001",
      "device_name": "110kV主变#1",
      "device_type": "transformer",
      "substation": "中心变电站",
      "voltage_level": 110.0,
      "probability": 0.88,
      "distance_from_source": 0.21,
      "method": "traveling_wave",
      "confidence_interval": [0.16, 0.26]
    }
  ],
  "primary_location": {
    "device_id": "DEVICE_001",
    "device_name": "110kV主变#1",
    "probability": 0.88
  },
  "overall_confidence": 0.90,
  "explanation": "...",
  "diagnosis_time_ms": 125.5,
  "recommended_actions": [
    "立即隔离故障区段",
    "检查保护装置动作情况",
    "派遣现场人员进行设备检查"
  ],
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 3. 故障定位

```http
POST /v1/locate
```

**请求示例:**
```json
{
  "event_id": "EVT_20240115_001",
  "fault_type": "short_circuit",
  "measurements": [...],
  "topology": {...},
  "alarm_devices": ["DEVICE_001", "DEVICE_002"]
}
```

### 4. 获取历史记录

```http
GET /v1/history?fault_type=short_circuit&days=7&limit=10
```

**查询参数:**
- `fault_type`: 故障类型过滤（可选）
- `location`: 位置过滤（可选）
- `days`: 查询最近N天（默认7天）
- `limit`: 返回数量限制（默认10，最大100）

### 5. 获取统计信息

```http
GET /v1/statistics
```

**响应示例:**
```json
{
  "total_diagnoses": 150,
  "fault_type_distribution": {
    "short_circuit": 45,
    "ground_fault": 30,
    "overload": 25,
    "undervoltage": 20,
    "equipment_failure": 15,
    "others": 15
  },
  "average_confidence": 0.85,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 6. 更新诊断结果

```http
POST /v1/history/{event_id}/outcome?outcome=confirmed_short_circuit
```

## 配置说明

### 环境变量

```bash
# 诊断配置
DIAGNOSIS_DIAGNOSIS__MODEL_PATH=models/fault_diagnosis_v1.pth
DIAGNOSIS_DIAGNOSIS__CONFIDENCE_THRESHOLD=0.75
DIAGNOSIS_DIAGNOSIS__MIN_EVIDENCE_COUNT=3
DIAGNOSIS_DIAGNOSIS__LOCATION_PRECISION=100.0

# 推理配置
DIAGNOSIS_INFERENCE__USE_NEURAL=true
DIAGNOSIS_INFERENCE__USE_SYMBOLIC=true
DIAGNOSIS_INFERENCE__FUSION_WEIGHT_NEURAL=0.6
DIAGNOSIS_INFERENCE__FUSION_WEIGHT_SYMBOLIC=0.4

# 服务配置
DIAGNOSIS_SERVICE__HOST=0.0.0.0
DIAGNOSIS_SERVICE__PORT=8080
DIAGNOSIS_SERVICE__LOG_LEVEL=INFO
DIAGNOSIS_SERVICE__MAX_WORKERS=4
```

### 配置文件示例

```python
from config import AppConfig

config = AppConfig(
    diagnosis=DiagnosisConfig(
        confidence_threshold=0.75,
        location_precision=100.0
    ),
    inference=InferenceConfig(
        neural_weight=0.6,
        symbolic_weight=0.4
    ),
    service=ServiceConfig(
        port=8080,
        log_level="INFO"
    )
)
```

## 运行服务

### 开发模式

```bash
cd services/fcds/diagnosis
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

### 生产模式

```bash
python main.py
```

### Docker部署

```bash
docker build -t fcds-diagnosis:latest .
docker run -p 8080:8080 fcds-diagnosis:latest
```

## 使用示例

### Python客户端

```python
import requests

# 构建诊断请求
diagnosis_request = {
    "event_id": "EVT_001",
    "electrical_features": {
        "voltage_a": 105.5,
        "current_a": 1250.0,
        # ...
    },
    "alarms": [
        {
            "alarm_id": "ALM_001",
            "device_id": "DEVICE_001",
            "alarm_type": "overcurrent",
            "severity": "high",
            "message": "过流保护动作",
            "timestamp": "2024-01-15T10:28:00Z"
        }
    ]
}

# 发送诊断请求
response = requests.post(
    "http://localhost:8080/v1/diagnose",
    json=diagnosis_request
)

result = response.json()
print(f"故障类型: {result['primary_fault_type']}")
print(f"置信度: {result['overall_confidence']:.2%}")
print(f"故障位置: {result['primary_location']['device_name']}")
```

## 诊断流程

1. **数据接收** - 接收电气特征、告警和测量数据
2. **特征提取** - 分析电气指标和告警模式
3. **故障分类** - 使用分类器识别故障类型
4. **故障定位** - 多方法融合确定故障位置
5. **证据构建** - 整合神经网络证据
6. **符号推理** - 应用专家规则验证
7. **置信度融合** - 神经-符号融合计算
8. **解释生成** - 生成可解释的诊断报告
9. **建议生成** - 基于诊断结果推荐处置措施

## 性能指标

- **诊断准确率**: >= 95% (关键设备)
- **定位精度**: <= 100米 (行波法)
- **诊断延迟**: < 200ms (P95)
- **并发处理**: 支持100+ QPS

## 技术特点

### 1. 神经-符号融合

- 结合深度学习的模式识别能力
- 利用专家规则的可靠性
- 提供可解释的诊断路径

### 2. 多方法定位

- 阻抗法、行波法、拓扑法多方法融合
- 自适应权重调整
- 置信区间估计

### 3. 可解释性

- 详细的推理步骤
- 证据链追溯
- 符号规则展示

### 4. 持续学习

- 历史案例记录
- 结果反馈机制
- 模式更新优化

## 扩展开发

### 添加新的故障类型

```python
from fault_classifier import FaultType

class FaultType(str, Enum):
    # 现有类型...
    NEW_FAULT_TYPE = "new_fault_type"
```

### 添加新的符号规则

```python
from neural_symbolic import SymbolicRule

class NewFaultRule(SymbolicRule):
    def __init__(self):
        super().__init__(
            rule_id="NF001",
            rule_name="新故障识别规则",
            description="规则描述",
            conditions=["condition1", "condition2"],
            conclusion="new_fault_type"
        )

    def evaluate(self, evidence):
        # 实现规则评估逻辑
        return True
```

### 集成实际AI模型

```python
class RealFaultClassifier(FaultClassifier):
    def __init__(self, model_path):
        self.model = load_model(model_path)

    def classify(self, features, alarms, context):
        # 使用真实模型进行推理
        return predictions
```

## 测试

```bash
# 运行单元测试
pytest tests/

# 运行集成测试
pytest tests/integration/

# 生成覆盖率报告
pytest --cov=diagnosis tests/
```

## 监控与日志

### 关键指标

- 诊断请求数
- 诊断成功率
- 平均诊断时间
- 各故障类型分布
- 平均置信度

### 日志级别

- DEBUG: 详细的调试信息
- INFO: 一般信息（默认）
- WARNING: 警告信息
- ERROR: 错误信息

## 故障排查

### 常见问题

1. **置信度过低**
   - 检查输入数据完整性
   - 增加告警证据
   - 调整置信度阈值

2. **定位不准确**
   - 验证拓扑信息正确性
   - 增加测量点
   - 检查定位方法权重

3. **诊断失败**
   - 查看日志详细错误
   - 验证输入数据格式
   - 检查服务依赖

## 许可证

Copyright © 2024 Grid AutoPilot Project
