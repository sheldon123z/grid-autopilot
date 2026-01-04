# 数据接入服务 (gmcp-data-ingestion)

[返回服务列表](./README.md)

---

## 3.1.1 功能概述

数据接入服务负责从多种异构数据源采集电网运行数据，进行协议适配、数据清洗和标准化处理，为下游服务提供统一格式的数据流。

## 3.1.2 模块架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    gmcp-data-ingestion 模块架构                          │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐ │
│  │                        【协议适配层】                               │ │
│  │  IEC 61850  │  IEC 104  │  MQTT  │  OPC-UA  │  Database CDC       │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【数据处理层】                               │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐               │ │
│  │  │ 数据解析    │  │ 数据清洗    │  │ 数据标准化  │               │ │
│  │  │ Parser      │  │ Cleaner     │  │ Normalizer  │               │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘               │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                  │                                      │
│  ┌───────────────────────────────▼───────────────────────────────────┐ │
│  │                        【数据分发层】                               │ │
│  │              Kafka Producer │ File Storage │ Cache                │ │
│  └───────────────────────────────────────────────────────────────────┘ │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## 3.1.3 数据源配置规范

### SCADA数据源配置示例

```yaml
# config/sources/scada.yaml
source:
  id: scada_source_001
  type: iec104
  name: 主站SCADA系统
  connection:
    host: 192.168.1.100
    port: 2404
    common_address: 1
  options:
    reconnect_interval: 10s
    heartbeat_interval: 30s
    max_retry: 3
  data_mapping:
    - point_type: single_point
      ioa_range: [1, 1000]
      target_type: switch_status
    - point_type: measured_value
      ioa_range: [2001, 3000]
      target_type: analog_measurement
  quality_rules:
    - rule: value_range_check
      params:
        voltage: { min: 0, max: 500 }
        current: { min: 0, max: 5000 }
```

### 数据库CDC配置示例

```yaml
# config/sources/ledger_cdc.yaml
source:
  id: ledger_cdc_001
  type: debezium_postgres
  name: PMS台账同步
  connection:
    host: 192.168.1.200
    port: 5432
    database: pms_db
    user: ${CDC_USER}
    password: ${CDC_PASSWORD}
  tables:
    - schema: public
      table: equipment
      columns: [id, name, type, voltage_level, status, updated_at]
      primary_key: id
    - schema: public
      table: topology_link
      columns: [id, from_node, to_node, line_type, status]
      primary_key: id
  kafka:
    topic_prefix: gmcp.cdc.ledger
    partitions: 6
```

## 3.1.4 数据质量规则

```python
# src/gmcp_data_ingestion/quality/rules.py

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
import numpy as np

class QualityLevel(Enum):
    GOOD = 0
    SUSPECT = 1
    BAD = 2
    INVALID = 3

@dataclass
class QualityCheckResult:
    level: QualityLevel
    code: str
    message: str
    original_value: any
    corrected_value: Optional[any] = None

class DataQualityChecker:
    """数据质量检查器"""

    def __init__(self, config: dict):
        self.config = config
        self.rules = self._load_rules(config)

    def check_value_range(
        self,
        value: float,
        measurement_type: str
    ) -> QualityCheckResult:
        """值域检查"""
        range_config = self.config.get('value_range', {}).get(measurement_type)
        if not range_config:
            return QualityCheckResult(
                level=QualityLevel.GOOD,
                code='PASS',
                message='No range check configured',
                original_value=value
            )

        min_val, max_val = range_config['min'], range_config['max']

        if value < min_val or value > max_val:
            return QualityCheckResult(
                level=QualityLevel.BAD,
                code='OUT_OF_RANGE',
                message=f'Value {value} out of range [{min_val}, {max_val}]',
                original_value=value
            )

        # 检查是否接近边界（可疑）
        margin = (max_val - min_val) * 0.05
        if value < min_val + margin or value > max_val - margin:
            return QualityCheckResult(
                level=QualityLevel.SUSPECT,
                code='NEAR_BOUNDARY',
                message=f'Value {value} near boundary',
                original_value=value
            )

        return QualityCheckResult(
            level=QualityLevel.GOOD,
            code='PASS',
            message='Value within acceptable range',
            original_value=value
        )

    def check_rate_of_change(
        self,
        current_value: float,
        previous_value: float,
        time_delta_seconds: float,
        measurement_type: str
    ) -> QualityCheckResult:
        """变化率检查"""
        roc_config = self.config.get('rate_of_change', {}).get(measurement_type)
        if not roc_config or time_delta_seconds <= 0:
            return QualityCheckResult(
                level=QualityLevel.GOOD,
                code='PASS',
                message='No rate of change check',
                original_value=current_value
            )

        rate = abs(current_value - previous_value) / time_delta_seconds
        max_rate = roc_config['max_rate_per_second']

        if rate > max_rate:
            return QualityCheckResult(
                level=QualityLevel.SUSPECT,
                code='HIGH_RATE_OF_CHANGE',
                message=f'Rate of change {rate:.2f}/s exceeds limit {max_rate}/s',
                original_value=current_value
            )

        return QualityCheckResult(
            level=QualityLevel.GOOD,
            code='PASS',
            message='Rate of change acceptable',
            original_value=current_value
        )

    def check_consistency(
        self,
        values: List[float],
        source_ids: List[str]
    ) -> QualityCheckResult:
        """多源一致性检查"""
        if len(values) < 2:
            return QualityCheckResult(
                level=QualityLevel.GOOD,
                code='SINGLE_SOURCE',
                message='Single source, no consistency check',
                original_value=values[0] if values else None
            )

        std_dev = np.std(values)
        mean_val = np.mean(values)
        threshold = self.config.get('consistency', {}).get('std_threshold', 0.1)

        if std_dev > mean_val * threshold:
            return QualityCheckResult(
                level=QualityLevel.SUSPECT,
                code='INCONSISTENT_SOURCES',
                message=f'Standard deviation {std_dev:.4f} exceeds threshold',
                original_value=values,
                corrected_value=mean_val
            )

        return QualityCheckResult(
            level=QualityLevel.GOOD,
            code='PASS',
            message='Sources consistent',
            original_value=values,
            corrected_value=mean_val
        )
```

## 3.1.5 服务接口

### gRPC服务定义

```protobuf
// proto/gmcp/data_ingestion/v1/service.proto

syntax = "proto3";
package gmcp.data_ingestion.v1;

service DataIngestionService {
  // 获取数据源状态
  rpc GetSourceStatus(GetSourceStatusRequest) returns (GetSourceStatusResponse);

  // 添加数据源
  rpc AddSource(AddSourceRequest) returns (AddSourceResponse);

  // 移除数据源
  rpc RemoveSource(RemoveSourceRequest) returns (RemoveSourceResponse);

  // 获取数据质量统计
  rpc GetQualityMetrics(GetQualityMetricsRequest) returns (GetQualityMetricsResponse);

  // 数据重放（历史数据）
  rpc ReplayData(ReplayDataRequest) returns (stream DataPoint);
}

message DataPoint {
  string point_id = 1;
  string source_id = 2;
  double value = 3;
  int64 timestamp_ms = 4;
  QualityLevel quality = 5;
  map<string, string> tags = 6;
}

enum QualityLevel {
  QUALITY_UNKNOWN = 0;
  QUALITY_GOOD = 1;
  QUALITY_SUSPECT = 2;
  QUALITY_BAD = 3;
}

message GetSourceStatusRequest {
  repeated string source_ids = 1;
}

message GetSourceStatusResponse {
  repeated SourceStatus statuses = 1;
}

message SourceStatus {
  string source_id = 1;
  string name = 2;
  SourceState state = 3;
  int64 last_data_time_ms = 4;
  int64 points_received = 5;
  int64 points_errors = 6;
}

enum SourceState {
  STATE_UNKNOWN = 0;
  STATE_CONNECTING = 1;
  STATE_CONNECTED = 2;
  STATE_DISCONNECTED = 3;
  STATE_ERROR = 4;
}
```

---

[下一服务：时序分析服务](./time-series.md)
