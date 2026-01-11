# Tool Definitions - 工具定义规范

<tool_registry_metadata>
module: tool_definitions
version: 2.0
description: Grid AutoPilot系统所有可用工具的完整定义规范
author: Grid AutoPilot Team
last_updated: 2024-01
</tool_registry_metadata>

## 概述

本文档定义了所有可用工具的详细规范，供Agent在规划和执行时参考。工具按所属模块分类组织。

```
┌────────────────────────────────────────────────────────────────────────────┐
│                         工具体系架构                                        │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│   ┌─────────────────────────────────────────────────────────────────────┐ │
│   │                        GMCP 工具集                                   │ │
│   │  ┌─────────────┬─────────────┬─────────────┬─────────────┐         │ │
│   │  │data-ingestion│ time-series │   vision   │  topology   │         │ │
│   │  └─────────────┴─────────────┴─────────────┴─────────────┘         │ │
│   └─────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│   ┌─────────────────────────────────────────────────────────────────────┐ │
│   │                        ISDP 工具集                                   │ │
│   │  ┌─────────────┬─────────────┬─────────────┬─────────────┐         │ │
│   │  │  scheduling │  risk-check │  ticket-gen │   retrieval │         │ │
│   │  └─────────────┴─────────────┴─────────────┴─────────────┘         │ │
│   └─────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
│   ┌─────────────────────────────────────────────────────────────────────┐ │
│   │                        FCDS 工具集                                   │ │
│   │  ┌─────────────┬─────────────┬─────────────┬─────────────┐         │ │
│   │  │ alarm-fusion│  diagnosis  │  decision   │  execution  │         │ │
│   │  └─────────────┴─────────────┴─────────────┴─────────────┘         │ │
│   └─────────────────────────────────────────────────────────────────────┘ │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 工具调用规范

<calling_convention>
### 请求格式

```yaml
ToolRequest:
  type: object
  required:
    - tool
    - params
  properties:
    tool:
      type: string
      description: 工具名称
      example: fetch_realtime_data

    params:
      type: object
      description: 工具参数，各工具定义不同

    timeout:
      type: number
      default: 30000
      description: 超时时间（毫秒）

    retry:
      type: object
      properties:
        max_attempts:
          type: number
          default: 3
        backoff:
          type: string
          enum: [linear, exponential, fixed]
          default: exponential
        initial_delay:
          type: number
          default: 1000

    context:
      type: object
      description: 调用上下文
      properties:
        request_id:
          type: string
        session_id:
          type: string
        priority:
          type: string
          enum: [low, normal, high, urgent]
```

### 响应格式

```yaml
ToolResponse:
  type: object
  properties:
    success:
      type: boolean
      description: 调用是否成功

    data:
      type: object
      description: 返回数据，成功时存在

    error:
      type: object
      description: 错误信息，失败时存在
      properties:
        code:
          type: string
        message:
          type: string
        details:
          type: object
        retry_after:
          type: number
          description: 建议重试等待时间（秒）

    duration_ms:
      type: number
      description: 调用耗时

    metadata:
      type: object
      properties:
        source:
          type: string
          description: 数据来源服务
        cached:
          type: boolean
          description: 是否来自缓存
        cache_age:
          type: number
          description: 缓存年龄（秒）
        timestamp:
          type: datetime
          description: 数据时间戳
        request_id:
          type: string
```
</calling_convention>

---

## GMCP 工具集 - 电网多模态认知平台

<gmcp_tools>

### data-ingestion (数据接入服务)

#### query_data_sources
**描述**: 查询数据源状态
**服务**: GMCP/data-ingestion
**HTTP**: GET /api/v1/sources
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  source_type:
    type: string
    required: false
    enum: [scada, pmu, ems, dms, wams, ams, gis]
    description: 数据源类型过滤

  status:
    type: string
    required: false
    enum: [online, offline, error, degraded]
    description: 状态过滤

  region:
    type: string
    required: false
    description: 区域过滤
```

**返回**:
```yaml
response:
  sources:
    type: array
    items:
      source_id: string
      name: string
      type: string
      status: string
      last_update: datetime
      data_quality: number  # 0-1
      latency_ms: number
      metrics:
        records_per_second: number
        error_rate: number
```

**示例**:
```json
{
  "tool": "query_data_sources",
  "params": {
    "source_type": "scada",
    "status": "online"
  }
}
```

**错误处理**:
```yaml
errors:
  - code: SERVICE_UNAVAILABLE
    action: 返回缓存数据，标注缓存时间
  - code: INVALID_PARAMS
    action: 返回参数校验错误信息
```

---

#### fetch_realtime_data
**描述**: 获取设备实时数据
**服务**: GMCP/data-ingestion
**HTTP**: POST /api/v1/realtime
**需确认**: 否
**风险级别**: low
**缓存策略**: 10秒TTL

**参数**:
```yaml
params:
  equipment_ids:
    type: array
    items: string
    required: true
    max_items: 100
    description: 设备ID列表

  metrics:
    type: array
    items: string
    required: false
    default: ["all"]
    enum:
      - voltage
      - current
      - power
      - frequency
      - load_rate
      - temperature
      - status
      - all
    description: 指标列表

  include_quality:
    type: boolean
    default: true
    description: 是否包含数据质量信息
```

**返回**:
```yaml
response:
  data:
    type: array
    items:
      equipment_id: string
      equipment_name: string
      equipment_type: string
      metrics:
        voltage:
          value: number
          unit: string  # kV
          quality: string  # good|suspect|bad
          timestamp: datetime
        current:
          value: number
          unit: string  # A
          quality: string
          timestamp: datetime
        power:
          value: number
          unit: string  # MW
          quality: string
          timestamp: datetime
        # ... 其他指标
      last_update: datetime
      data_source: string

  summary:
    total_requested: number
    total_returned: number
    failed_ids: array
    data_age_seconds: number
```

**前置条件**: 设备ID必须有效
**错误处理**:
```yaml
errors:
  - code: EQUIPMENT_NOT_FOUND
    action: 跳过无效设备，返回有效设备数据
  - code: DATA_TIMEOUT
    action: 标注数据时间，提示数据可能过期
  - code: PARTIAL_SUCCESS
    action: 返回成功部分，列出失败设备
```

**示例**:
```json
{
  "tool": "fetch_realtime_data",
  "params": {
    "equipment_ids": ["TR-220-001", "LINE-220-001"],
    "metrics": ["voltage", "current", "power", "load_rate"]
  }
}
```

---

#### fetch_historical_data
**描述**: 获取历史数据
**服务**: GMCP/data-ingestion
**HTTP**: POST /api/v1/historical
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  equipment_ids:
    type: array
    items: string
    required: true
    max_items: 50
    description: 设备ID列表

  time_range:
    type: object
    required: true
    properties:
      start:
        type: datetime
        description: ISO 8601格式
      end:
        type: datetime
        description: ISO 8601格式
    constraints:
      max_range: 30d  # 最大30天

  metrics:
    type: array
    items: string
    required: false
    description: 指标列表

  aggregation:
    type: string
    required: false
    enum: [none, avg, max, min, sum, count]
    default: none
    description: 聚合方式

  interval:
    type: string
    required: false
    enum: [1m, 5m, 15m, 1h, 1d]
    default: 5m
    description: 采样间隔

  fill_missing:
    type: string
    required: false
    enum: [null, previous, linear, zero]
    default: null
    description: 缺失值填充策略
```

**返回**:
```yaml
response:
  data:
    type: array
    items:
      equipment_id: string
      series:
        - metric: string
          unit: string
          points:
            - timestamp: datetime
              value: number
              quality: string
          statistics:
            min: number
            max: number
            avg: number
            count: number

  metadata:
    query_time_ms: number
    total_points: number
    data_coverage: number  # 数据覆盖率
```

**示例**:
```json
{
  "tool": "fetch_historical_data",
  "params": {
    "equipment_ids": ["TR-220-001"],
    "time_range": {
      "start": "2024-01-14T00:00:00+08:00",
      "end": "2024-01-15T00:00:00+08:00"
    },
    "metrics": ["load_rate", "temperature"],
    "aggregation": "avg",
    "interval": "1h"
  }
}
```

---

### time-series (时序分析服务)

#### analyze_trend
**描述**: 分析数据趋势
**服务**: GMCP/time-series
**HTTP**: POST /api/v1/trend
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  equipment_id:
    type: string
    required: true
    description: 设备ID

  metric:
    type: string
    required: true
    description: 指标名称

  time_range:
    type: object
    required: true
    properties:
      start: datetime
      end: datetime

  analysis_options:
    type: object
    required: false
    properties:
      trend_method:
        type: string
        enum: [linear, polynomial, exponential]
        default: linear
      forecast_horizon:
        type: string
        description: 预测时长（如 1h, 6h, 1d）
      confidence_level:
        type: number
        default: 0.95
```

**返回**:
```yaml
response:
  trend:
    direction: string  # increasing|decreasing|stable
    slope: number
    slope_unit: string  # 单位时间变化量
    r_squared: number   # 拟合优度
    p_value: number     # 统计显著性

    change_rate:
      hourly: number
      daily: number

    forecast:
      - timestamp: datetime
        value: number
        confidence_lower: number
        confidence_upper: number

  statistics:
    mean: number
    std: number
    min: number
    max: number
    median: number
    percentile_95: number

  changepoints:
    - timestamp: datetime
      type: string  # level_shift|trend_change
      magnitude: number
```

**示例**:
```json
{
  "tool": "analyze_trend",
  "params": {
    "equipment_id": "TR-220-001",
    "metric": "temperature",
    "time_range": {
      "start": "2024-01-14T00:00:00+08:00",
      "end": "2024-01-15T00:00:00+08:00"
    },
    "analysis_options": {
      "forecast_horizon": "6h"
    }
  }
}
```

---

#### detect_anomaly
**描述**: 异常检测
**服务**: GMCP/time-series
**HTTP**: POST /api/v1/anomaly
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  equipment_id:
    type: string
    required: true
    description: 设备ID

  metric:
    type: string
    required: true
    description: 指标名称

  time_range:
    type: object
    required: true
    properties:
      start: datetime
      end: datetime

  detection_config:
    type: object
    required: false
    properties:
      method:
        type: string
        enum: [zscore, isolation_forest, prophet, lstm]
        default: zscore
      threshold:
        type: number
        default: 3.0
        description: 异常阈值（标准差倍数）
      min_duration:
        type: string
        default: 1m
        description: 最小持续时间
```

**返回**:
```yaml
response:
  anomalies:
    type: array
    items:
      anomaly_id: string
      timestamp: datetime
      value: number
      expected_value: number
      deviation: number  # 标准差倍数
      severity: string   # low|medium|high
      type: string       # spike|drift|shift|oscillation|missing
      duration_seconds: number
      context:
        before: array    # 异常前数据点
        after: array     # 异常后数据点

  summary:
    total_anomalies: number
    by_severity:
      high: number
      medium: number
      low: number
    by_type: object
    anomaly_rate: number  # 异常点占比

  baseline:
    mean: number
    std: number
    min: number
    max: number
```

**示例**:
```json
{
  "tool": "detect_anomaly",
  "params": {
    "equipment_id": "TR-220-001",
    "metric": "temperature",
    "time_range": {
      "start": "2024-01-14T00:00:00+08:00",
      "end": "2024-01-15T00:00:00+08:00"
    },
    "detection_config": {
      "threshold": 3.0,
      "method": "zscore"
    }
  }
}
```

---

### vision (视觉识别服务)

#### identify_equipment
**描述**: 设备识别
**服务**: GMCP/vision
**HTTP**: POST /api/v1/identify
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  image:
    type: string
    required: true
    description: 图片URL或base64编码

  options:
    type: object
    required: false
    properties:
      model:
        type: string
        enum: [general, transformer, breaker, line]
        default: general
      min_confidence:
        type: number
        default: 0.5
      include_attributes:
        type: boolean
        default: true
      match_database:
        type: boolean
        default: true
        description: 是否与设备库匹配
```

**返回**:
```yaml
response:
  detections:
    type: array
    items:
      detection_id: string
      equipment_type: string
      equipment_subtype: string
      confidence: number
      bbox:
        x: number
        y: number
        width: number
        height: number
      attributes:
        manufacturer: string
        model: string
        condition: string  # good|degraded|faulty
        estimated_age: string
      matched_equipment:
        equipment_id: string
        name: string
        location: string
        match_confidence: number

  image_info:
    width: number
    height: number
    format: string
    annotations_url: string

  processing_info:
    model_version: string
    processing_time_ms: number
```

**示例**:
```json
{
  "tool": "identify_equipment",
  "params": {
    "image": "https://storage.example.com/images/inspection-001.jpg",
    "options": {
      "model": "transformer",
      "min_confidence": 0.8,
      "match_database": true
    }
  }
}
```

---

#### detect_defect
**描述**: 缺陷检测
**服务**: GMCP/vision
**HTTP**: POST /api/v1/defect
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  image:
    type: string
    required: true
    description: 图片URL或base64

  equipment_type:
    type: string
    required: false
    description: 设备类型提示，提高检测准确率

  detection_types:
    type: array
    items: string
    required: false
    enum:
      - corrosion      # 锈蚀
      - crack          # 裂纹
      - overheating    # 过热
      - oil_leak       # 漏油
      - contamination  # 污染
      - deformation    # 变形
      - damage         # 损坏
      - all
    default: [all]
```

**返回**:
```yaml
response:
  defects:
    type: array
    items:
      defect_id: string
      defect_type: string
      confidence: number
      severity: string  # minor|moderate|severe|critical
      location:
        x: number
        y: number
        width: number
        height: number
      description: string
      recommendation: string
      priority: string  # immediate|soon|planned|monitor

  summary:
    total_defects: number
    by_severity: object
    overall_condition: string
    maintenance_priority: string

  annotations:
    annotated_image_url: string
    heatmap_url: string
```

**示例**:
```json
{
  "tool": "detect_defect",
  "params": {
    "image": "https://storage.example.com/images/transformer-001.jpg",
    "equipment_type": "transformer",
    "detection_types": ["oil_leak", "overheating", "corrosion"]
  }
}
```

---

### topology (拓扑建模服务)

#### query_topology
**描述**: 拓扑查询
**服务**: GMCP/topology
**HTTP**: GET /api/v1/topology
**需确认**: 否
**风险级别**: low
**缓存策略**: 60秒TTL

**参数**:
```yaml
params:
  equipment_id:
    type: string
    required: false
    description: 中心设备ID（与region二选一）

  region:
    type: string
    required: false
    description: 区域名称

  depth:
    type: number
    required: false
    default: 2
    min: 1
    max: 5
    description: 查询深度

  include:
    type: array
    items: string
    required: false
    enum:
      - nodes
      - edges
      - attributes
      - status
      - power_flow
    default: [nodes, edges, attributes]

  voltage_levels:
    type: array
    items: string
    required: false
    description: 电压等级过滤

  node_types:
    type: array
    items: string
    required: false
    enum: [substation, line, transformer, breaker, busbar, generator, load]
```

**返回**:
```yaml
response:
  nodes:
    type: array
    items:
      id: string
      name: string
      type: string
      voltage_level: string
      status: string  # running|stopped|fault|maintenance
      position:
        x: number
        y: number
      attributes:
        type: object
      metrics:
        voltage: number
        power: number
        load_rate: number

  edges:
    type: array
    items:
      id: string
      source: string
      target: string
      type: string  # physical|electrical|logical
      status: string  # closed|open|fault
      attributes:
        impedance: number
        capacity: number
        current_flow: number

  summary:
    total_nodes: number
    total_edges: number
    by_type: object
    by_voltage: object
```

**示例**:
```json
{
  "tool": "query_topology",
  "params": {
    "equipment_id": "SUB-220-001",
    "depth": 3,
    "include": ["nodes", "edges", "status"],
    "voltage_levels": ["220kV", "110kV"]
  }
}
```

---

#### trace_path
**描述**: 路径追溯
**服务**: GMCP/topology
**HTTP**: POST /api/v1/path
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  start_id:
    type: string
    required: true
    description: 起点设备ID

  end_id:
    type: string
    required: true
    description: 终点设备ID

  path_type:
    type: string
    required: false
    enum: [electrical, physical, shortest]
    default: electrical
    description: 路径类型

  constraints:
    type: object
    required: false
    properties:
      exclude_open:
        type: boolean
        default: true
        description: 排除断开的开关
      voltage_levels:
        type: array
        description: 限制电压等级
      max_hops:
        type: number
        default: 20
```

**返回**:
```yaml
response:
  paths:
    type: array
    items:
      path_id: string
      nodes:
        type: array
        items: string
      edges:
        type: array
        items: string
      length: number
      impedance: number
      is_shortest: boolean
      is_active: boolean
      attributes:
        total_capacity: number
        bottleneck: string
        bottleneck_capacity: number

  summary:
    total_paths: number
    shortest_path_length: number
    all_active: boolean
```

**示例**:
```json
{
  "tool": "trace_path",
  "params": {
    "start_id": "GEN-001",
    "end_id": "LOAD-001",
    "path_type": "electrical",
    "constraints": {
      "exclude_open": true
    }
  }
}
```

---

#### analyze_impact
**描述**: 影响分析
**服务**: GMCP/topology
**HTTP**: POST /api/v1/impact
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  equipment_id:
    type: string
    required: true
    description: 目标设备ID

  scenario:
    type: string
    required: true
    enum: [trip, maintenance, fault, overload]
    description: 场景类型

  analysis_depth:
    type: string
    required: false
    enum: [quick, standard, comprehensive]
    default: standard
```

**返回**:
```yaml
response:
  impact:
    direct_affected:
      type: array
      items:
        equipment_id: string
        name: string
        type: string
        impact_type: string  # power_loss|voltage_drop|overload
        severity: string

    indirect_affected:
      type: array
      items:
        equipment_id: string
        name: string
        impact_probability: number

    load_impact:
      total_loss_mw: number
      affected_users: number
      affected_feeders: number

    alternative_paths:
      type: array
      items:
        path_id: string
        capacity: number
        available: boolean

  recommendations:
    - action: string
      priority: string
      reason: string
```

---

</gmcp_tools>

---

## ISDP 工具集 - 智能调度决策平台

<isdp_tools>

### scheduling (计划编排服务)

#### generate_plan
**描述**: 生成调度计划
**服务**: ISDP/scheduling
**HTTP**: POST /api/v1/plans
**需确认**: 是
**风险级别**: medium

**参数**:
```yaml
params:
  time_range:
    type: object
    required: true
    properties:
      start: datetime
      end: datetime

  tasks:
    type: array
    required: true
    items:
      type: object
      properties:
        name:
          type: string
        task_type:
          type: string
          enum: [maintenance, switching, inspection, test]
        equipment_id:
          type: string
        priority:
          type: string
          enum: [critical, high, medium, low]
        duration_minutes:
          type: number
        dependencies:
          type: array
          items: string
        constraints:
          type: object

  constraints:
    type: array
    required: false
    items:
      type: object
      properties:
        type:
          type: string
          enum: [time_window, resource_limit, sequence, exclusion]
        value: object

  optimization_goal:
    type: string
    required: false
    enum: [minimize_time, minimize_risk, balance]
    default: balance
```

**返回**:
```yaml
response:
  plan_id: string
  plan_type: string
  status: string  # draft|pending_approval

  tasks:
    type: array
    items:
      task_id: string
      name: string
      equipment_id: string
      start_time: datetime
      end_time: datetime
      priority: string
      dependencies: array
      assigned_resources: array

  conflicts:
    type: array
    items:
      type: string
      affected_tasks: array
      description: string
      resolution_options: array

  warnings:
    type: array
    items:
      type: string
      message: string
      affected_tasks: array

  feasibility_score: number
  risk_summary:
    overall_risk: string
    high_risk_count: number
```

**示例**:
```json
{
  "tool": "generate_plan",
  "params": {
    "time_range": {
      "start": "2024-01-15T08:00:00+08:00",
      "end": "2024-01-15T18:00:00+08:00"
    },
    "tasks": [
      {
        "name": "主变检修",
        "task_type": "maintenance",
        "equipment_id": "TR-220-001",
        "priority": "high",
        "duration_minutes": 240
      }
    ],
    "optimization_goal": "minimize_risk"
  }
}
```

---

### risk-check (风险校核服务)

#### assess_risk
**描述**: 风险评估
**服务**: ISDP/risk-check
**HTTP**: POST /api/v1/assess
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  assessment_type:
    type: string
    required: true
    enum: [operation, plan, scenario]

  target:
    type: object
    required: true
    description: 评估目标（根据assessment_type不同结构不同）

  detail_level:
    type: string
    required: false
    enum: [quick, standard, comprehensive]
    default: standard

  include_analysis:
    type: array
    required: false
    items: string
    enum: [power_flow, contingency, short_circuit, stability]
    default: [power_flow, contingency]
```

**返回**:
```yaml
response:
  assessment_id: string
  risk_level: string  # low|medium|high|critical
  risk_score: number  # 0-100
  confidence: number

  risk_factors:
    type: array
    items:
      factor_id: string
      factor: string
      category: string
      level: string
      description: string
      affected_equipment: array
      probability: number
      impact: number

  power_flow_result:
    converged: boolean
    iterations: number
    max_load_rate: number
    max_load_equipment: string
    min_voltage: number
    voltage_violations: array
    thermal_violations: array

  contingency_result:
    analyzed_count: number
    n1_pass: boolean
    pass_rate: number
    critical_contingencies: array

  mitigation_measures:
    type: array
    items:
      measure_id: string
      measure: string
      effect: string
      feasibility: string
      implementation_time: string

  approval_required: boolean
  approval_level: string
```

**示例**:
```json
{
  "tool": "assess_risk",
  "params": {
    "assessment_type": "operation",
    "target": {
      "equipment_id": "LINE-220-001",
      "operation_type": "maintenance"
    },
    "detail_level": "standard",
    "include_analysis": ["power_flow", "contingency"]
  }
}
```

---

#### run_power_flow
**描述**: 潮流计算
**服务**: ISDP/risk-check
**HTTP**: POST /api/v1/power-flow
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  scenario:
    type: object
    required: true
    properties:
      base_case:
        type: string
        enum: [current, snapshot, custom]
        default: current
      changes:
        type: array
        items:
          equipment_id: string
          change_type: string
          before_value: object
          after_value: object

  options:
    type: object
    required: false
    properties:
      calculation_mode:
        type: string
        enum: [AC, DC]
        default: AC
      max_iterations:
        type: number
        default: 100
      convergence_threshold:
        type: number
        default: 0.0001
      flat_start:
        type: boolean
        default: false

  output_options:
    type: object
    required: false
    properties:
      include_losses: boolean
      include_sensitivity: boolean
      include_marginal: boolean
```

**返回**:
```yaml
response:
  converged: boolean
  iterations: number
  mismatch: number

  bus_results:
    type: array
    items:
      bus_id: string
      bus_name: string
      voltage_pu: number
      voltage_kv: number
      angle_deg: number
      p_gen_mw: number
      q_gen_mvar: number
      p_load_mw: number
      q_load_mvar: number

  branch_results:
    type: array
    items:
      branch_id: string
      from_bus: string
      to_bus: string
      p_from_mw: number
      q_from_mvar: number
      loading_percent: number
      losses_mw: number

  violations:
    voltage: array
    thermal: array

  system_summary:
    total_generation_mw: number
    total_load_mw: number
    total_losses_mw: number
    max_loading_percent: number
    min_voltage_pu: number
```

---

#### run_contingency
**描述**: N-1安全分析
**服务**: ISDP/risk-check
**HTTP**: POST /api/v1/contingency
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  base_case:
    type: object
    required: true
    description: 基础场景（可以是power_flow结果）

  contingency_selection:
    type: object
    required: false
    properties:
      mode:
        type: string
        enum: [all, auto_select, custom]
        default: auto_select
      auto_criteria:
        type: array
        items: string
        enum: [high_loading_branches, critical_generators, tie_lines]
      custom_list:
        type: array
        items: string
      max_contingencies:
        type: number
        default: 100

  analysis_options:
    type: object
    required: false
    properties:
      check_voltage: boolean
      check_thermal: boolean
      check_transient: boolean
      parallel_execution: boolean

  thresholds:
    type: object
    required: false
    properties:
      voltage_low: number
      voltage_high: number
      thermal_limit: number
```

**返回**:
```yaml
response:
  summary:
    total_analyzed: number
    n1_passed: number
    n1_failed: number
    pass_rate: number
    analysis_time_seconds: number

  results:
    type: array
    items:
      contingency_id: string
      description: string
      element_outage: string
      passed: boolean
      severity_index: number
      violations: array

  critical_contingencies:
    type: array
    items:
      contingency_id: string
      description: string
      severity_rank: number
      worst_violation:
        type: string
        element: string
        value: number

  weak_points:
    type: array
    items:
      element: string
      type: string
      frequency: number
      recommendation: string
```

---

### ticket-gen (票据生成服务)

#### generate_operation_ticket
**描述**: 生成操作票
**服务**: ISDP/ticket-gen
**HTTP**: POST /api/v1/operation-tickets
**需确认**: 是
**风险级别**: medium

**参数**:
```yaml
params:
  equipment_id:
    type: string
    required: true
    description: 设备ID

  operation_type:
    type: string
    required: true
    enum: [switch_on, switch_off, isolate, restore, test, maintenance]

  operations:
    type: array
    required: false
    description: 自定义操作步骤（可选，否则自动生成）
    items:
      step: number
      action: string
      equipment: string

  options:
    type: object
    required: false
    properties:
      include_safety_measures: boolean
      validate_sequence: boolean
      check_five_prevention: boolean
      reference_cases: boolean
```

**返回**:
```yaml
response:
  ticket_id: string
  ticket_number: string
  ticket_type: string
  status: string

  equipment:
    equipment_id: string
    name: string
    type: string
    voltage_level: string
    location: string

  operations:
    type: array
    items:
      step: number
      action: string
      equipment: string
      precondition: string
      safety_check: string
      expected_result: string

  safety_measures:
    type: array
    items:
      type: string
      description: string

  validators:
    type: array
    items:
      rule_id: string
      rule: string
      category: string
      passed: boolean
      message: string

  warnings:
    type: array
    items:
      level: string
      message: string
      suggestion: string

  references:
    type: array
    items:
      type: string
      id: string
      title: string

  generated_at: datetime
  expires_at: datetime
```

**示例**:
```json
{
  "tool": "generate_operation_ticket",
  "params": {
    "equipment_id": "CB-220-001",
    "operation_type": "switch_off",
    "options": {
      "include_safety_measures": true,
      "check_five_prevention": true
    }
  }
}
```

---

#### generate_switching_ticket
**描述**: 生成倒闸操作票
**服务**: ISDP/ticket-gen
**HTTP**: POST /api/v1/switching-tickets
**需确认**: 是
**风险级别**: high

**参数**:
```yaml
params:
  switching_type:
    type: string
    required: true
    enum: [line_maintenance, transformer_maintenance, bus_transfer, load_transfer]

  target_equipment:
    type: string
    required: true

  final_state:
    type: string
    required: true
    enum: [isolated, running, hot_standby, cold_standby]

  constraints:
    type: object
    required: false
    properties:
      max_load_transfer: number
      allowed_time_window: object
```

**返回**:
```yaml
response:
  ticket_id: string
  ticket_number: string
  ticket_type: string

  switching_sequence:
    type: array
    items:
      phase: string
      step: number
      action: string
      equipment: string
      precondition: string
      verification: string
      estimated_time: string

  risk_assessment:
    risk_level: string
    risk_factors: array
    mitigation: array

  approval_chain:
    type: array
    items:
      level: string
      approver: string
      required: boolean
```

---

### retrieval (知识检索服务)

#### search_knowledge
**描述**: 知识检索
**服务**: ISDP/retrieval
**HTTP**: POST /api/v1/search
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  query:
    type: string
    required: true
    description: 查询文本

  knowledge_base:
    type: array
    items: string
    required: false
    enum: [regulations, cases, manuals, procedures, faqs]
    default: [all]

  filters:
    type: object
    required: false
    properties:
      equipment_type: string
      voltage_level: string
      date_range: object

  top_k:
    type: number
    required: false
    default: 10
    max: 50
```

**返回**:
```yaml
response:
  results:
    type: array
    items:
      id: string
      title: string
      content: string
      source: string
      relevance_score: number
      metadata:
        type: string
        date: datetime
        tags: array

  total_count: number
  query_time_ms: number
```

---

#### get_regulation
**描述**: 获取规程条文
**服务**: ISDP/retrieval
**HTTP**: GET /api/v1/regulations/{regulation_id}
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  regulation_id:
    type: string
    required: true
    description: 规程ID

  section:
    type: string
    required: false
    description: 章节号

  include_related:
    type: boolean
    required: false
    default: false
```

**返回**:
```yaml
response:
  regulation:
    id: string
    title: string
    version: string
    effective_date: datetime
    content: string
    sections:
      type: array
      items:
        section_id: string
        title: string
        content: string

  related_regulations:
    type: array
    items:
      id: string
      title: string
      relation: string
```

---

</isdp_tools>

---

## FCDS 工具集 - 故障协同处置系统

<fcds_tools>

### alarm-fusion (告警汇聚服务)

#### fetch_alarms
**描述**: 获取告警列表
**服务**: FCDS/alarm-fusion
**HTTP**: GET /api/v1/alarms
**需确认**: 否
**风险级别**: low
**缓存策略**: 5秒TTL

**参数**:
```yaml
params:
  status:
    type: string
    required: false
    enum: [active, acknowledged, cleared, all]
    default: active

  level:
    type: string
    required: false
    enum: [critical, major, minor, warning, all]

  time_range:
    type: object
    required: false
    properties:
      start: datetime
      end: datetime

  equipment_id:
    type: string
    required: false

  region:
    type: string
    required: false

  limit:
    type: number
    required: false
    default: 100
    max: 1000

  sort_by:
    type: string
    required: false
    enum: [timestamp, level, equipment]
    default: timestamp

  sort_order:
    type: string
    required: false
    enum: [asc, desc]
    default: desc
```

**返回**:
```yaml
response:
  alarms:
    type: array
    items:
      alarm_id: string
      level: string
      level_code: number
      message: string
      equipment_id: string
      equipment_name: string
      equipment_type: string
      region: string
      timestamp: datetime
      status: string
      acknowledged_by: string
      acknowledged_at: datetime
      cleared_at: datetime
      duration_seconds: number
      related_alarm_ids: array

  total_count: number
  statistics:
    by_level:
      critical: number
      major: number
      minor: number
      warning: number
    by_status:
      active: number
      acknowledged: number
    by_equipment_type: object
```

**示例**:
```json
{
  "tool": "fetch_alarms",
  "params": {
    "status": "active",
    "level": "critical",
    "time_range": {
      "start": "2024-01-15T00:00:00+08:00",
      "end": "2024-01-15T12:00:00+08:00"
    },
    "limit": 50
  }
}
```

---

#### cluster_alarms
**描述**: 告警聚类
**服务**: FCDS/alarm-fusion
**HTTP**: POST /api/v1/cluster
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  alarm_ids:
    type: array
    items: string
    required: false
    description: 指定告警ID列表（不指定则自动选择最近告警）

  time_window:
    type: string
    required: false
    default: 30m
    description: 时间窗口

  clustering_method:
    type: string
    required: false
    enum: [temporal, spatial, semantic, causal, hybrid]
    default: hybrid

  min_cluster_size:
    type: number
    required: false
    default: 2
```

**返回**:
```yaml
response:
  clusters:
    type: array
    items:
      cluster_id: string
      cluster_type: string
      root_alarm_id: string
      alarm_ids: array
      alarm_count: number
      time_span_seconds: number
      possible_cause: string
      confidence: number
      affected_area: string
      affected_equipment: array
      suggested_action: string

  unclustered_alarms:
    type: array
    items: string

  summary:
    total_alarms: number
    total_clusters: number
    clustering_rate: number
```

---

#### acknowledge_alarm
**描述**: 确认告警
**服务**: FCDS/alarm-fusion
**HTTP**: POST /api/v1/alarms/{alarm_id}/acknowledge
**需确认**: 是
**风险级别**: low

**参数**:
```yaml
params:
  alarm_id:
    type: string
    required: true

  comment:
    type: string
    required: false

  batch_ids:
    type: array
    items: string
    required: false
    description: 批量确认时的告警ID列表
```

**返回**:
```yaml
response:
  acknowledged:
    type: array
    items:
      alarm_id: string
      acknowledged_at: datetime
      acknowledged_by: string

  failed:
    type: array
    items:
      alarm_id: string
      reason: string
```

---

### diagnosis (故障诊断服务)

#### diagnose_fault
**描述**: 故障诊断
**服务**: FCDS/diagnosis
**HTTP**: POST /api/v1/diagnose
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  trigger:
    type: object
    required: true
    oneOf:
      - alarm_ids:
          type: array
          items: string
      - equipment_id:
          type: string
      - cluster_id:
          type: string

  symptoms:
    type: array
    items: string
    required: false
    description: 额外症状描述

  diagnosis_options:
    type: object
    required: false
    properties:
      method:
        type: string
        enum: [rule_based, ml_based, hybrid]
        default: hybrid
      include_evidence:
        type: boolean
        default: true
      include_history:
        type: boolean
        default: true
      max_hypotheses:
        type: number
        default: 3
```

**返回**:
```yaml
response:
  diagnosis_id: string
  diagnosed_at: datetime

  primary_diagnosis:
    fault_id: string
    fault_type: string
    fault_name: string
    root_cause: string
    confidence: number
    severity: string

  evidence:
    type: array
    items:
      evidence_id: string
      source: string
      type: string
      description: string
      weight: number
      timestamp: datetime
      data: object

  alternative_hypotheses:
    type: array
    items:
      fault_type: string
      confidence: number
      differentiating_evidence: array

  affected_equipment:
    type: array
    items:
      equipment_id: string
      name: string
      type: string
      impact_level: string
      impact_description: string

  impact_assessment:
    load_loss_mw: number
    affected_users: number
    affected_area: string
    economic_loss: number
    estimated_recovery_time: string

  recommendations:
    type: array
    items:
      priority: number
      action: string
      reason: string
      urgency: string

  related_faults:
    type: array
    items:
      fault_id: string
      relation: string
      timestamp: datetime
```

**示例**:
```json
{
  "tool": "diagnose_fault",
  "params": {
    "trigger": {
      "alarm_ids": ["ALM-001", "ALM-002", "ALM-003"]
    },
    "diagnosis_options": {
      "method": "hybrid",
      "include_evidence": true
    }
  }
}
```

---

### decision (处置决策服务)

#### generate_plans
**描述**: 生成处置方案
**服务**: FCDS/decision
**HTTP**: POST /api/v1/plans
**需确认**: 否
**风险级别**: medium

**参数**:
```yaml
params:
  diagnosis_result:
    type: object
    required: true
    description: 诊断结果

  constraints:
    type: array
    required: false
    items:
      type: object
      properties:
        type: string
        value: object

  preferences:
    type: object
    required: false
    properties:
      priority:
        type: string
        enum: [speed, safety, cost]
        default: safety
      max_plans:
        type: number
        default: 3
```

**返回**:
```yaml
response:
  plans:
    type: array
    items:
      plan_id: string
      plan_name: string
      plan_type: string
      confidence: number
      risk_level: string

      procedures:
        type: array
        items:
          step: number
          phase: string
          action: string
          equipment: string
          equipment_id: string
          precondition: string
          safety_note: string
          estimated_time: string
          requires_confirmation: boolean
          criticality: string

      total_estimated_time: string
      total_steps: number

      expected_outcome:
        load_restored_mw: number
        users_restored: number
        equipment_status: string

      risk_assessment:
        risks: array
        mitigation: array
        residual_risk: string

      comparison:
        pros: array
        cons: array
        score: number

  recommendation:
    recommended_plan_id: string
    reason: string

  generated_at: datetime
  valid_until: datetime
```

**示例**:
```json
{
  "tool": "generate_plans",
  "params": {
    "diagnosis_result": {
      "fault_id": "FAULT-001",
      "fault_type": "line_trip",
      "affected_equipment": ["LINE-220-001"]
    },
    "preferences": {
      "priority": "safety",
      "max_plans": 3
    }
  }
}
```

---

#### explain_plan
**描述**: 方案解释
**服务**: FCDS/decision
**HTTP**: POST /api/v1/plans/{plan_id}/explain
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  plan_id:
    type: string
    required: true

  explanation_type:
    type: string
    required: false
    enum: [full, step_by_step, why, comparison]
    default: full

  target_audience:
    type: string
    required: false
    enum: [operator, dispatcher, manager]
    default: dispatcher
```

**返回**:
```yaml
response:
  explanation:
    summary: string
    detailed_explanation: string
    step_explanations:
      type: array
      items:
        step: number
        action: string
        why: string
        risk: string
        alternative: string

    decision_factors:
      type: array
      items:
        factor: string
        weight: number
        value: string
        impact: string

    comparison_with_alternatives:
      type: array
      items:
        alternative_plan_id: string
        differences: array
        why_not_chosen: string

    references:
      type: array
      items:
        type: string
        id: string
        title: string
        relevance: string
```

---

### execution (执行监控服务)

#### start_execution
**描述**: 启动执行
**服务**: FCDS/execution
**HTTP**: POST /api/v1/start
**需确认**: 是
**风险级别**: high

**参数**:
```yaml
params:
  plan_id:
    type: string
    required: true

  execution_mode:
    type: string
    required: false
    enum: [manual, semi_auto, auto]
    default: manual

  confirmation_points:
    type: array
    items: number
    required: false
    description: 需要确认的步骤编号
```

**返回**:
```yaml
response:
  execution_id: string
  status: string
  started_at: datetime
  plan_id: string
  plan_name: string
  total_steps: number
  current_step: number
```

---

#### monitor_progress
**描述**: 监控进度
**服务**: FCDS/execution
**HTTP**: GET /api/v1/progress/{execution_id}
**需确认**: 否
**风险级别**: low

**参数**:
```yaml
params:
  execution_id:
    type: string
    required: true

  include_logs:
    type: boolean
    required: false
    default: true
```

**返回**:
```yaml
response:
  execution_id: string
  plan_id: string
  plan_name: string

  status: string
  started_at: datetime
  estimated_completion: datetime

  current_step: number
  total_steps: number
  progress_percent: number

  steps:
    type: array
    items:
      step: number
      action: string
      equipment: string
      status: string
      started_at: datetime
      completed_at: datetime
      duration_seconds: number
      result: string
      error: string

  logs:
    type: array
    items:
      timestamp: datetime
      level: string
      step: number
      message: string

  confirmation_required:
    required: boolean
    step: number
    action: string
    timeout_seconds: number

  exceptions:
    type: array
    items:
      step: number
      type: string
      message: string
      handled: boolean
```

---

#### control_execution
**描述**: 控制执行
**服务**: FCDS/execution
**HTTP**: POST /api/v1/control/{execution_id}
**需确认**: 是
**风险级别**: high

**参数**:
```yaml
params:
  execution_id:
    type: string
    required: true

  action:
    type: string
    required: true
    enum: [pause, resume, skip, abort, confirm]

  confirmation_input:
    type: object
    required: false
    description: 确认操作时的输入

  reason:
    type: string
    required: false
    description: 操作原因
```

**返回**:
```yaml
response:
  execution_id: string
  action: string
  result: string
  new_status: string
  timestamp: datetime
```

---

</fcds_tools>

---

## 通用错误码

<error_codes>
```yaml
error_codes:
  # 客户端错误 4xx
  400:
    name: BAD_REQUEST
    description: 参数错误
    action: 检查参数格式和值

  401:
    name: UNAUTHORIZED
    description: 未授权
    action: 检查认证信息

  403:
    name: FORBIDDEN
    description: 权限不足
    action: 检查用户权限

  404:
    name: NOT_FOUND
    description: 资源不存在
    action: 确认ID有效性

  408:
    name: REQUEST_TIMEOUT
    description: 请求超时
    action: 重试或简化请求

  409:
    name: CONFLICT
    description: 资源冲突
    action: 解决冲突后重试

  422:
    name: UNPROCESSABLE_ENTITY
    description: 无法处理
    action: 检查业务逻辑约束

  429:
    name: TOO_MANY_REQUESTS
    description: 请求过于频繁
    action: 等待后重试（检查Retry-After头）

  # 服务端错误 5xx
  500:
    name: INTERNAL_ERROR
    description: 服务器内部错误
    action: 重试或联系管理员

  502:
    name: BAD_GATEWAY
    description: 网关错误
    action: 等待后重试

  503:
    name: SERVICE_UNAVAILABLE
    description: 服务不可用
    action: 等待后重试（检查Retry-After头）

  504:
    name: GATEWAY_TIMEOUT
    description: 网关超时
    action: 重试或简化请求

  # 业务错误
  EQUIPMENT_NOT_FOUND:
    description: 设备不存在
    action: 确认设备ID

  DATA_EXPIRED:
    description: 数据已过期
    action: 刷新数据

  CALCULATION_NOT_CONVERGED:
    description: 计算不收敛
    action: 调整参数或简化模型

  VALIDATION_FAILED:
    description: 校验失败
    action: 检查校验规则

  PERMISSION_DENIED:
    description: 操作权限不足
    action: 申请权限或联系管理员
```
</error_codes>

---

## 工具使用最佳实践

<best_practices>
### 工具选择原则

```yaml
selection_principles:
  1_specificity:
    description: 选择最具体的工具
    example: 查询设备数据用fetch_realtime_data而非通用query接口

  2_efficiency:
    description: 优先选择批量接口
    example: 一次获取多个设备数据而非多次单独获取

  3_necessity:
    description: 只调用必要的工具
    example: 快速评估不需要调用run_contingency

  4_caching:
    description: 利用缓存减少重复调用
    example: 拓扑数据变化慢，可复用之前的结果
```

### 错误处理策略

```yaml
error_handling:
  retry_strategy:
    - error: TIMEOUT
      action: 重试最多3次，指数退避
    - error: SERVICE_UNAVAILABLE
      action: 等待Retry-After后重试
    - error: RATE_LIMITED
      action: 降低请求频率

  fallback_strategy:
    - error: DATA_UNAVAILABLE
      action: 使用缓存数据或历史数据
    - error: CALCULATION_FAILED
      action: 使用简化计算方法

  escalation_strategy:
    - error: PERSISTENT_FAILURE
      action: 标记问题，通知人工处理
```

### 性能优化

```yaml
performance_tips:
  parallel_calls:
    description: 无依赖的工具可并行调用
    example: 同时获取多个设备的实时数据和告警

  batch_operations:
    description: 使用批量接口减少网络开销
    example: 批量确认告警而非逐个确认

  result_caching:
    description: 缓存不常变化的数据
    example: 拓扑结构、规程条文可缓存

  timeout_optimization:
    description: 根据操作类型设置合理超时
    example: 潮流计算设置较长超时，简单查询设置较短超时
```
</best_practices>

---

## 工具调用链示例

<workflow_examples>
### 故障诊断处置流程

```yaml
fault_diagnosis_workflow:
  step_1:
    tool: fetch_alarms
    params:
      status: active
      level: critical
    purpose: 获取活跃严重告警

  step_2:
    tool: cluster_alarms
    params:
      alarm_ids: ${step_1.result.alarms[*].alarm_id}
    purpose: 告警聚类分析

  step_3:
    tool: diagnose_fault
    params:
      trigger:
        cluster_id: ${step_2.result.clusters[0].cluster_id}
    purpose: 故障诊断

  step_4:
    tool: generate_plans
    params:
      diagnosis_result: ${step_3.result}
    purpose: 生成处置方案

  step_5:
    tool: assess_risk
    params:
      assessment_type: plan
      target:
        plan_id: ${step_4.result.plans[0].plan_id}
    purpose: 方案风险评估
```

### 设备巡检流程

```yaml
patrol_workflow:
  step_1:
    parallel:
      - tool: fetch_realtime_data
        params:
          equipment_ids: ${patrol_equipment_list}
      - tool: fetch_alarms
        params:
          equipment_id: ${patrol_equipment_list}
          status: active
    purpose: 并行获取实时数据和告警

  step_2:
    tool: detect_anomaly
    params:
      equipment_id: ${equipment_id}
      metric: ${key_metric}
    purpose: 异常检测
    loop: for each equipment

  step_3:
    tool: analyze_trend
    params:
      equipment_id: ${equipment_id}
      metric: ${key_metric}
    purpose: 趋势分析
    condition: if anomaly detected
```
</workflow_examples>
