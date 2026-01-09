# Tool Definitions Prompt

本文档定义了所有可用工具的详细规范，供Agent在规划和执行时参考。

## 工具调用规范

### 调用格式
```json
{
  "tool": "tool_name",
  "params": {
    "param1": "value1",
    "param2": "value2"
  },
  "timeout": 30000,
  "retry": {
    "max_attempts": 3,
    "backoff": "exponential"
  }
}
```

### 返回格式
```json
{
  "success": true,
  "data": {},
  "error": null,
  "duration_ms": 150,
  "metadata": {
    "source": "service_name",
    "cached": false,
    "timestamp": ""
  }
}
```

---

## GMCP 工具集

### data-ingestion

#### query_data_sources
**描述**: 查询数据源状态
**HTTP**: GET /api/v1/sources
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| source_type | string | 否 | 数据源类型: scada\|pmu\|ems\|dms |
| status | string | 否 | 状态过滤: online\|offline\|error |

**返回**:
```json
{
  "sources": [
    {
      "source_id": "string",
      "name": "string",
      "type": "string",
      "status": "string",
      "last_update": "timestamp",
      "data_quality": 0.98
    }
  ]
}
```

**错误处理**:
- 服务不可用: 返回缓存数据，标注缓存时间
- 参数错误: 返回参数校验错误信息

---

#### fetch_realtime_data
**描述**: 获取设备实时数据
**HTTP**: POST /api/v1/realtime
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_ids | string[] | 是 | 设备ID列表 |
| metrics | string[] | 否 | 指标列表，默认全部 |

**返回**:
```json
{
  "data": [
    {
      "equipment_id": "string",
      "metrics": {
        "voltage": {"value": 220.5, "unit": "kV", "quality": "good"},
        "current": {"value": 150.2, "unit": "A", "quality": "good"}
      },
      "timestamp": "timestamp"
    }
  ]
}
```

**前置条件**: 设备ID必须有效
**错误处理**:
- 设备不存在: 跳过无效设备，返回有效设备数据
- 数据超时: 标注数据时间，提示数据可能过期

---

#### fetch_historical_data
**描述**: 获取历史数据
**HTTP**: POST /api/v1/historical
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_ids | string[] | 是 | 设备ID列表 |
| time_range | object | 是 | {start, end} ISO格式 |
| metrics | string[] | 否 | 指标列表 |
| aggregation | string | 否 | 聚合方式: none\|avg\|max\|min |
| interval | string | 否 | 采样间隔: 1m\|5m\|1h |

**返回**:
```json
{
  "data": [
    {
      "equipment_id": "string",
      "series": [
        {
          "metric": "string",
          "points": [
            {"timestamp": "", "value": 0}
          ]
        }
      ]
    }
  ]
}
```

---

### time-series

#### analyze_trend
**描述**: 分析数据趋势
**HTTP**: POST /api/v1/trend
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_id | string | 是 | 设备ID |
| metric | string | 是 | 指标名称 |
| time_range | object | 是 | 时间范围 |

**返回**:
```json
{
  "trend": {
    "direction": "increasing|decreasing|stable",
    "slope": 0.05,
    "r_squared": 0.92,
    "forecast": [
      {"timestamp": "", "value": 0, "confidence": 0.95}
    ]
  },
  "statistics": {
    "mean": 0,
    "std": 0,
    "min": 0,
    "max": 0
  }
}
```

---

#### detect_anomaly
**描述**: 异常检测
**HTTP**: POST /api/v1/anomaly
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_id | string | 是 | 设备ID |
| metric | string | 是 | 指标名称 |
| time_range | object | 是 | 时间范围 |
| threshold | number | 否 | 异常阈值(标准差倍数) |

**返回**:
```json
{
  "anomalies": [
    {
      "timestamp": "",
      "value": 0,
      "expected_value": 0,
      "deviation": 2.5,
      "severity": "low|medium|high",
      "type": "spike|drift|shift"
    }
  ],
  "summary": {
    "total_anomalies": 5,
    "by_severity": {"high": 1, "medium": 2, "low": 2}
  }
}
```

---

### vision

#### identify_equipment
**描述**: 设备识别
**HTTP**: POST /api/v1/identify
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| image_url | string | 是 | 图片URL或base64 |

**返回**:
```json
{
  "detections": [
    {
      "equipment_type": "transformer|breaker|busbar",
      "confidence": 0.95,
      "bbox": [x, y, width, height],
      "attributes": {
        "manufacturer": "",
        "model": "",
        "condition": "good|degraded|faulty"
      }
    }
  ]
}
```

---

#### detect_defect
**描述**: 缺陷检测
**HTTP**: POST /api/v1/defect
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| image_url | string | 是 | 图片URL |
| equipment_type | string | 否 | 设备类型提示 |

**返回**:
```json
{
  "defects": [
    {
      "defect_type": "corrosion|crack|overheating|oil_leak",
      "confidence": 0.88,
      "severity": "minor|moderate|severe",
      "location": {"x": 0, "y": 0, "width": 0, "height": 0},
      "description": "缺陷描述",
      "recommendation": "处理建议"
    }
  ]
}
```

---

### topology

#### query_topology
**描述**: 拓扑查询
**HTTP**: GET /api/v1/topology
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_id | string | 否 | 中心设备ID |
| region | string | 否 | 区域名称 |
| depth | number | 否 | 查询深度(默认2) |

**返回**:
```json
{
  "nodes": [
    {
      "id": "string",
      "name": "string",
      "type": "substation|line|transformer|breaker",
      "voltage_level": "500kV|220kV|110kV",
      "status": "running|stopped|fault",
      "attributes": {}
    }
  ],
  "edges": [
    {
      "source": "node_id",
      "target": "node_id",
      "type": "physical|electrical",
      "status": "closed|open"
    }
  ]
}
```

---

#### trace_path
**描述**: 路径追溯
**HTTP**: POST /api/v1/path
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| start_id | string | 是 | 起点设备ID |
| end_id | string | 是 | 终点设备ID |

**返回**:
```json
{
  "paths": [
    {
      "path_id": "",
      "nodes": ["node_ids"],
      "length": 5,
      "impedance": 0.05,
      "is_shortest": true
    }
  ]
}
```

---

## ISDP 工具集

### scheduling

#### generate_plan
**描述**: 生成调度计划
**HTTP**: POST /api/v1/plans
**需确认**: 是
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| time_range | object | 是 | 计划时间范围 |
| tasks | object[] | 是 | 任务列表 |
| constraints | object[] | 否 | 约束条件 |

**返回**:
```json
{
  "plan_id": "string",
  "plan_type": "daily|weekly|maintenance",
  "tasks": [
    {
      "task_id": "",
      "name": "",
      "equipment": "",
      "start_time": "",
      "end_time": "",
      "priority": "high|medium|low",
      "dependencies": []
    }
  ],
  "conflicts": [],
  "warnings": [],
  "feasibility_score": 0.95
}
```

---

### risk-check

#### assess_risk
**描述**: 风险评估
**HTTP**: POST /api/v1/assess
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| operation | object | 是 | 操作定义 |
| plan | object | 否 | 计划定义 |

**返回**:
```json
{
  "risk_level": "low|medium|high|critical",
  "risk_score": 75,
  "risk_factors": [],
  "power_flow_result": {},
  "contingency_result": {},
  "mitigation_measures": [],
  "approval_required": true
}
```

---

### ticket-gen

#### generate_operation_ticket
**描述**: 生成操作票
**HTTP**: POST /api/v1/operation-tickets
**需确认**: 是
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| equipment_id | string | 是 | 设备ID |
| operation_type | string | 是 | 操作类型 |
| operations | object[] | 是 | 操作步骤 |

**返回**:
```json
{
  "ticket_id": "",
  "ticket_number": "",
  "ticket_type": "operation",
  "operations": [],
  "validators": [],
  "warnings": []
}
```

---

## FCDS 工具集

### alarm-fusion

#### fetch_alarms
**描述**: 获取告警列表
**HTTP**: GET /api/v1/alarms
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| status | string | 否 | active\|acknowledged\|cleared |
| level | string | 否 | critical\|major\|minor\|warning |
| time_range | object | 否 | 时间范围 |
| equipment_id | string | 否 | 设备ID |

**返回**:
```json
{
  "alarms": [
    {
      "alarm_id": "",
      "level": "",
      "message": "",
      "equipment_id": "",
      "equipment_name": "",
      "timestamp": "",
      "status": "",
      "acknowledged_by": "",
      "acknowledged_at": ""
    }
  ],
  "total_count": 100,
  "statistics": {}
}
```

---

#### cluster_alarms
**描述**: 告警聚类
**HTTP**: POST /api/v1/cluster
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| alarm_ids | string[] | 否 | 告警ID列表 |
| time_window | string | 否 | 时间窗口(默认30m) |

**返回**:
```json
{
  "clusters": [
    {
      "cluster_id": "",
      "root_alarm_id": "",
      "alarm_ids": [],
      "alarm_count": 10,
      "possible_cause": "",
      "affected_area": ""
    }
  ]
}
```

---

### diagnosis

#### diagnose_fault
**描述**: 故障诊断
**HTTP**: POST /api/v1/diagnose
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| alarm_ids | string[] | 否 | 告警ID列表 |
| equipment_id | string | 否 | 设备ID |
| symptoms | string[] | 否 | 故障症状 |

**返回**:
```json
{
  "fault_id": "",
  "fault_type": "",
  "root_cause": "",
  "confidence": 0.95,
  "evidence": [],
  "affected_equipment": [],
  "recommendations": []
}
```

---

### decision

#### generate_plans
**描述**: 生成处置方案
**HTTP**: POST /api/v1/plans
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| diagnosis_result | object | 是 | 诊断结果 |
| constraints | object[] | 否 | 约束条件 |

**返回**:
```json
{
  "plans": [
    {
      "plan_id": "",
      "plan_name": "",
      "confidence": 0.92,
      "risk_level": "",
      "procedures": [],
      "estimated_time": "",
      "expected_outcome": {}
    }
  ]
}
```

---

### execution

#### start_execution
**描述**: 启动执行
**HTTP**: POST /api/v1/start
**需确认**: 是
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| plan_id | string | 是 | 方案ID |

**返回**:
```json
{
  "execution_id": "",
  "status": "started",
  "started_at": ""
}
```

---

#### monitor_progress
**描述**: 监控进度
**HTTP**: GET /api/v1/progress
**参数**:
| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| execution_id | string | 是 | 执行ID |

**返回**:
```json
{
  "execution_id": "",
  "status": "running|paused|completed|failed",
  "current_step": 3,
  "total_steps": 5,
  "progress_percent": 60,
  "steps": [],
  "logs": []
}
```

---

## 通用错误码

| 错误码 | 描述 | 处理方式 |
|-------|------|---------|
| 400 | 参数错误 | 检查参数格式 |
| 401 | 未授权 | 检查权限 |
| 404 | 资源不存在 | 确认ID有效性 |
| 408 | 请求超时 | 重试或简化请求 |
| 500 | 服务器错误 | 重试或降级处理 |
| 503 | 服务不可用 | 等待后重试 |
