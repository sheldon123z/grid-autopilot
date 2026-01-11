# 设备巡检Playbook

<playbook_identity>
```
╔══════════════════════════════════════════════════════════════════════╗
║                       标准设备巡检流程 Playbook                         ║
╠══════════════════════════════════════════════════════════════════════╣
║  Playbook ID  │ patrol_standard                                      ║
║  名称         │ 标准设备巡检流程                                       ║
║  适用模块     │ ISDP/autopilot, GMCP                                  ║
║  风险级别     │ LOW ✅                                                ║
║  版本         │ v2.0                                                  ║
╚══════════════════════════════════════════════════════════════════════╝
```
</playbook_identity>

## 触发条件

<triggers>
| 触发类型 | 条件描述 | 优先级 |
|---------|---------|-------|
| 用户触发 | 用户请求巡检某区域/设备 | P1 |
| 定时触发 | 定时巡检任务触发 | P2 |
| 快捷入口 | 点击"启动巡检"按钮 | P1 |
| 联动触发 | 告警后自动触发关联设备巡检 | P2 |
| 事件触发 | 恶劣天气/重大活动前预巡检 | P0 |
</triggers>

## 输入参数Schema

<input_schema>
```yaml
patrol_input:
  type: object
  required: []
  properties:
    scope:
      type: object
      description: "巡检范围定义"
      properties:
        regions:
          type: array
          items: { type: string }
          description: "区域列表"
          example: ["阳光区域", "滨海区域"]
        equipment_types:
          type: array
          items: { type: string }
          description: "设备类型过滤"
          example: ["transformer", "circuit_breaker", "bus"]
        equipment_ids:
          type: array
          items: { type: string }
          description: "指定设备ID列表"
        voltage_levels:
          type: array
          items: { type: string }
          description: "电压等级过滤"
          example: ["110kV", "10kV"]

    focus_areas:
      type: array
      items:
        type: string
        enum: [alarms, equipment_health, load_balance, voltage_quality, protection_status, temperature]
      default: [alarms, equipment_health, load_balance]
      description: "重点关注领域"

    time_range:
      type: object
      properties:
        start: { type: string, format: datetime }
        end: { type: string, format: datetime }
      description: "数据时间范围"

    config:
      type: object
      properties:
        depth:
          type: string
          enum: [quick, standard, comprehensive]
          default: standard
          description: |
            巡检深度:
            - quick: 快速巡检，仅检查关键指标
            - standard: 标准巡检，完整流程
            - comprehensive: 深度巡检，包含历史分析
        parallel_workers:
          type: integer
          default: 5
          description: "并行处理数"
        include_history:
          type: boolean
          default: false
          description: "是否包含历史趋势分析"
        threshold_profile:
          type: string
          enum: [default, strict, relaxed]
          default: default
          description: "阈值配置"
```
</input_schema>

## 执行流程图

<flow_diagram>
```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                           设备巡检执行流程                                      ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                               ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 1: 准备阶段 (PREPARATION)                   │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [START] ──▶ [Step 1: 范围确认] ──▶ [Step 2: 任务规划]                 │  ║
║  │                      │                      │                           │  ║
║  │                      ▼                      ▼                           │  ║
║  │              equipment_list           patrol_plan                       │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 2: 数据采集 (DATA_FETCH)                    │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   ┌─────────────────────────────────────────────────────────────┐       │  ║
║  │   │                    并行数据采集任务                          │       │  ║
║  │   ├─────────────────────────────────────────────────────────────┤       │  ║
║  │   │  [Step 3a: 实时数据]  [Step 3b: 告警数据]  [Step 3c: 保护]  │       │  ║
║  │   │         │                    │                  │           │       │  ║
║  │   │         ▼                    ▼                  ▼           │       │  ║
║  │   │    realtime_data        alarm_list         protection       │       │  ║
║  │   └─────────────────────────────────────────────────────────────┘       │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 3: 分析诊断 (DIAGNOSIS)                     │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 4: 异常检测] ──▶ [Step 5: 健康评估] ──▶ [Step 6: 趋势分析]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    anomaly_list           health_scores          trend_analysis         │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 4: 报告生成 (REVIEW)                        │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 7: 汇总分析] ──▶ [Step 8: 报告生成] ──▶ [END]                   │  ║
║  │          │                      │                                       │  ║
║  │          ▼                      ▼                                       │  ║
║  │    summary_data          CruiseReportCard                               │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```
</flow_diagram>

## 执行步骤详解

<execution_steps>

### PHASE 1: 准备阶段 (PREPARATION)

---

#### Step 1: 范围确认
**目的**: 确定巡检范围和设备清单

**前置条件**: 无

**工具调用**:
```yaml
tool: query_topology
params:
  region: "${input.scope.regions}"
  equipment_type: "${input.scope.equipment_types}"
  voltage_level: "${input.scope.voltage_levels}"
  include_status: true
timeout: 15s
retry: 2
```

**预期输出**:
```yaml
output:
  equipment_list:
    - equipment_id: string
      name: string
      type: string
      voltage_level: string
      region: string
      status: string
      last_patrol: datetime
  total_count: integer
  topology_info:
    substations: array
    lines: array
    connections: array
```

**范围检查**:
```python
if total_count > 500:
    # 范围过大，建议分批
    suggestion = "建议分批执行或使用快速巡检模式"
    action = "warn_and_suggest"
elif total_count == 0:
    # 无匹配设备
    action = "no_equipment_found"
    message = "未找到符合条件的设备，请检查筛选条件"
```

---

#### Step 2: 任务规划
**目的**: 规划巡检任务执行顺序

**前置条件**: Step 1 完成

**规划逻辑**:
```yaml
planning:
  # 按优先级排序
  priority_order:
    1: "近期有告警的设备"
    2: "长期未巡检的设备"
    3: "关键设备（主变、母线）"
    4: "其他设备"

  # 分组策略
  grouping:
    by: "substation"
    parallel_groups: "${input.config.parallel_workers}"

  # 深度配置
  depth_settings:
    quick:
      metrics: [voltage, current, status]
      history_depth: 0
      anomaly_check: basic
    standard:
      metrics: [voltage, current, power, temperature, status]
      history_depth: "24h"
      anomaly_check: full
    comprehensive:
      metrics: [all]
      history_depth: "7d"
      anomaly_check: full
      trend_analysis: true
```

**预期输出**:
```yaml
output:
  patrol_plan:
    total_tasks: integer
    task_groups: array
    estimated_duration: string
    parallel_level: integer
```

---

### PHASE 2: 数据采集 (DATA_FETCH)

---

#### Step 3a: 实时数据采集
**目的**: 获取设备实时运行数据

**并行执行**: 是

**工具调用**:
```yaml
tool: fetch_realtime_data
params:
  equipment_ids: "${step1.equipment_ids}"
  metrics:
    - voltage
    - current
    - power
    - power_factor
    - temperature
    - frequency
  batch_size: 50
timeout: 30s
retry: 2
```

**预期输出**:
```yaml
output:
  realtime_data:
    - equipment_id: string
      timestamp: datetime
      metrics:
        voltage: { value: float, unit: string }
        current: { value: float, unit: string }
        power: { value: float, unit: string }
        temperature: { value: float, unit: string }
      quality: string  # good|suspect|bad
  data_coverage: float  # 数据覆盖率
  missing_equipment: array
```

---

#### Step 3b: 告警数据采集
**目的**: 获取当前活动告警

**并行执行**: 是

**工具调用**:
```yaml
tool: fetch_alarms
params:
  equipment_ids: "${step1.equipment_ids}"
  status: "all"  # 包含历史告警
  time_range: "${input.time_range}"
  include_acknowledged: true
timeout: 20s
retry: 2
```

**预期输出**:
```yaml
output:
  alarms:
    active:
      - alarm_id: string
        equipment_id: string
        level: string
        message: string
        timestamp: datetime
    historical:
      - alarm_id: string
        resolved_at: datetime
  alarm_summary:
    critical: integer
    major: integer
    minor: integer
    warning: integer
```

---

#### Step 3c: 保护状态采集
**目的**: 获取保护装置状态

**并行执行**: 是

**工具调用**:
```yaml
tool: fetch_protection_status
params:
  equipment_ids: "${step1.equipment_ids}"
  include_settings: true
timeout: 20s
retry: 1
```

**预期输出**:
```yaml
output:
  protection_status:
    - equipment_id: string
      protection_devices:
        - device_id: string
          type: string
          status: string  # normal|abnormal|testing
          last_action: datetime
          settings_verified: boolean
```

---

### PHASE 3: 分析诊断 (DIAGNOSIS)

---

#### Step 4: 异常检测
**目的**: 分析数据异常

**前置条件**: Step 3a, 3b, 3c 完成

**工具调用**:
```yaml
tool: detect_anomaly
params:
  data: "${step3a.realtime_data}"
  thresholds: "${input.config.threshold_profile}"
  detection_methods:
    - statistical    # 统计异常
    - threshold     # 阈值越限
    - pattern       # 模式异常
    - correlation   # 关联异常
timeout: 30s
retry: 1
```

**预期输出**:
```yaml
output:
  anomalies:
    - equipment_id: string
      anomaly_type: string
      metric: string
      severity: string  # low|medium|high|critical
      current_value: float
      expected_range: { min: float, max: float }
      description: string
      confidence: float
  anomaly_count:
    critical: integer
    high: integer
    medium: integer
    low: integer
```

**输出卡片**: AnomalyCard (如有异常)

---

#### Step 5: 健康评估
**目的**: 综合评估设备健康状态

**前置条件**: Step 4 完成

**评估维度**:
```yaml
health_dimensions:
  operational_status:
    weight: 0.30
    factors:
      - current_status
      - availability_rate
      - recent_faults

  measurement_quality:
    weight: 0.25
    factors:
      - data_accuracy
      - measurement_stability
      - deviation_from_baseline

  alarm_history:
    weight: 0.20
    factors:
      - alarm_frequency
      - alarm_severity
      - unresolved_alarms

  maintenance_status:
    weight: 0.15
    factors:
      - last_maintenance
      - maintenance_due
      - known_issues

  environmental_factors:
    weight: 0.10
    factors:
      - temperature_status
      - humidity_impact
      - external_conditions
```

**预期输出**:
```yaml
output:
  health_assessment:
    - equipment_id: string
      name: string
      health_score: float  # 0-100
      health_grade: string  # A|B|C|D|F
      dimension_scores:
        operational: float
        measurement: float
        alarm: float
        maintenance: float
        environmental: float
      risk_level: string
      issues: array
      recommendations: array
  overall_statistics:
    avg_health_score: float
    grade_distribution:
      A: integer
      B: integer
      C: integer
      D: integer
      F: integer
```

---

#### Step 6: 趋势分析 (可选)
**目的**: 分析历史趋势

**执行条件**: `config.depth == "comprehensive"` 或 `config.include_history == true`

**工具调用**:
```yaml
tool: analyze_trend
params:
  equipment_ids: "${step1.equipment_ids}"
  metrics: [load, temperature, alarm_count]
  time_range: "${extended_time_range}"  # 扩展到7天
  analysis_type:
    - trend_direction
    - seasonality
    - anomaly_pattern
timeout: 60s
retry: 1
```

**预期输出**:
```yaml
output:
  trend_analysis:
    - equipment_id: string
      metric: string
      trend:
        direction: string  # increasing|stable|decreasing
        slope: float
        confidence: float
      forecast:
        next_24h: float
        risk_prediction: string
      anomaly_patterns:
        - pattern: string
          frequency: string
          last_occurrence: datetime
```

---

### PHASE 4: 报告生成 (REVIEW)

---

#### Step 7: 汇总分析
**目的**: 汇总所有巡检结果

**前置条件**: Step 4, 5, 6 完成

**汇总逻辑**:
```yaml
summary_generation:
  # 关键发现排序
  findings_priority:
    1: "critical级异常"
    2: "健康评分D/F设备"
    3: "趋势恶化设备"
    4: "其他异常"

  # 统计汇总
  statistics:
    - total_checked
    - pass_rate
    - anomaly_count_by_severity
    - health_distribution
    - comparison_with_last_patrol

  # 建议生成
  recommendations:
    - immediate_action_required
    - scheduled_maintenance
    - monitoring_enhancement
    - follow_up_checks
```

---

#### Step 8: 报告生成
**目的**: 生成巡检报告

**前置条件**: Step 7 完成

**工具调用**:
```yaml
tool: generate_cruise_report
params:
  scope: "${input.scope}"
  patrol_plan: "${step2.patrol_plan}"
  findings: "${step4.anomalies}"
  health_assessment: "${step5.health_assessment}"
  trend_analysis: "${step6.trend_analysis}"  # 可选
  alarms: "${step3b.alarms}"
  format: "structured"
timeout: 30s
```

**输出卡片**: CruiseReportCard

</execution_steps>

## 输出卡片

<output_cards>

### 主卡片: CruiseReportCard
```json
{
  "card_type": "cruise_report",
  "card_id": "UUID",
  "priority": 1,
  "content": {
    "cruise_id": "CRU-20240115-001",
    "title": "设备巡检报告",
    "scope": {
      "regions": ["阳光区域"],
      "equipment_types": ["transformer", "circuit_breaker"],
      "total_equipment": 85
    },
    "patrol_time": {
      "start": "2024-01-15T08:00:00+08:00",
      "end": "2024-01-15T08:15:00+08:00",
      "duration": "15分钟"
    },
    "summary": {
      "total_checks": 85,
      "passed": 78,
      "warnings": 5,
      "critical": 2,
      "pass_rate": "91.8%"
    },
    "health_overview": {
      "avg_score": 82.5,
      "grade_distribution": {
        "A": 45,
        "B": 28,
        "C": 8,
        "D": 3,
        "F": 1
      }
    },
    "key_findings": [
      {
        "priority": "critical",
        "equipment": "主变T1",
        "finding": "油温异常偏高",
        "value": "78°C",
        "threshold": "65°C",
        "recommendation": "立即检查冷却系统"
      },
      {
        "priority": "warning",
        "equipment": "10kV母线I段",
        "finding": "负载率持续偏高",
        "value": "88%",
        "threshold": "80%",
        "recommendation": "关注负荷变化，考虑负荷转移"
      }
    ],
    "alarm_summary": {
      "active": { "critical": 1, "major": 2, "minor": 3 },
      "new_since_last_patrol": 2
    },
    "recommendations": [
      {
        "priority": "high",
        "action": "检查主变T1冷却系统",
        "reason": "油温异常",
        "deadline": "立即"
      },
      {
        "priority": "medium",
        "action": "评估10kV母线负荷分配",
        "reason": "负载率偏高",
        "deadline": "24小时内"
      }
    ],
    "comparison": {
      "vs_last_patrol": {
        "health_change": "+2.3%",
        "new_issues": 2,
        "resolved_issues": 5
      }
    }
  },
  "visualization": {
    "type": "patrol_dashboard",
    "widgets": [
      {"type": "gauge", "metric": "pass_rate"},
      {"type": "pie", "metric": "health_distribution"},
      {"type": "bar", "metric": "findings_by_severity"}
    ]
  },
  "actions": [
    {"label": "查看详情", "action": "view_details", "icon": "info", "primary": true},
    {"label": "生成工单", "action": "create_tickets", "icon": "ticket"},
    {"label": "导出报告", "action": "export", "icon": "download"},
    {"label": "安排复检", "action": "schedule_recheck", "icon": "calendar"}
  ]
}
```

### 附加卡片: AnomalyCard (如有异常)
```json
{
  "card_type": "anomaly",
  "card_id": "UUID",
  "priority": 2,
  "content": {
    "anomaly_id": "ANO-20240115-001",
    "equipment": {
      "id": "TRANSFORMER_T1",
      "name": "主变T1",
      "type": "transformer"
    },
    "anomaly_type": "threshold_violation",
    "metric": "oil_temperature",
    "severity": "critical",
    "details": {
      "current_value": 78,
      "expected_range": { "min": 20, "max": 65 },
      "unit": "°C",
      "deviation": "+20%"
    },
    "history": {
      "trend": "increasing",
      "duration": "2小时"
    },
    "possible_causes": [
      "冷却风扇故障",
      "散热器堵塞",
      "负荷过高",
      "环境温度影响"
    ],
    "recommended_actions": [
      "检查冷却系统运行状态",
      "检查风扇和散热器",
      "评估当前负荷水平"
    ]
  },
  "actions": [
    {"label": "创建工单", "action": "create_ticket", "primary": true},
    {"label": "查看历史", "action": "view_history"},
    {"label": "关联告警", "action": "view_alarms"}
  ]
}
```

</output_cards>

## 巡检深度配置

<depth_configurations>

### 快速巡检 (quick)
```yaml
quick_patrol:
  duration: "< 5分钟"
  scope: "关键设备"
  checks:
    - 实时状态
    - 活动告警
    - 关键指标（电压、电流）
  output: "简要报告"
  use_cases:
    - 紧急情况快速评估
    - 日常快速检查
    - 大范围粗略巡检
```

### 标准巡检 (standard)
```yaml
standard_patrol:
  duration: "10-30分钟"
  scope: "所有指定设备"
  checks:
    - 完整实时数据
    - 告警历史（24小时）
    - 异常检测
    - 健康评估
    - 保护状态
  output: "完整报告"
  use_cases:
    - 日常例行巡检
    - 值班交接巡检
    - 区域巡检
```

### 深度巡检 (comprehensive)
```yaml
comprehensive_patrol:
  duration: "30-60分钟"
  scope: "所有设备 + 历史分析"
  checks:
    - 所有标准检查项
    - 7天历史趋势
    - 模式分析
    - 预测性分析
    - 对比分析（与上次/上月）
  output: "详细分析报告"
  use_cases:
    - 月度深度巡检
    - 重大活动前巡检
    - 问题设备专项巡检
```

</depth_configurations>

## 后续动作建议

<follow_up_actions>
| 优先级 | 动作 | 触发条件 | 描述 |
|-------|------|---------|------|
| P0 | 创建紧急工单 | 发现critical异常 | 立即生成紧急工单并通知 |
| P1 | 安排设备检查 | 健康评分D/F级 | 安排详细现场检查 |
| P1 | 通知值班人员 | 发现high级异常 | 通知相关人员关注 |
| P2 | 安排复检 | 发现趋势恶化 | 计划短期内复检 |
| P2 | 更新维护计划 | 发现潜在问题 | 纳入维护计划 |
| P3 | 存档报告 | 巡检完成 | 归档巡检报告 |
</follow_up_actions>

## 异常处理策略

<exception_handling>

### 数据获取失败
```yaml
condition: data_fetch_failed
actions:
  - 记录失败的设备和原因
  - 继续其他设备的巡检
  - 尝试备用数据源
  - 在报告中标注数据缺失
ui_hint: "显示数据缺失警告"
retry: 3
fallback: "use_cached_data"
```

### 范围过大
```yaml
condition: equipment_count > 500
actions:
  - 提示用户范围过大
  - 建议分批执行
  - 提供快速巡检选项
  - 自动分组执行
ui_hint: "显示范围警告和建议"
auto_action: "suggest_split"
```

### 网络超时
```yaml
condition: request_timeout
actions:
  - 自动重试（最多3次）
  - 降低并行度
  - 使用批量请求
  - 返回部分结果
ui_hint: "显示超时警告"
retry: 3
backoff: exponential
```

### 无设备匹配
```yaml
condition: equipment_count == 0
actions:
  - 提示无匹配设备
  - 显示当前筛选条件
  - 建议调整条件
  - 提供快速选项
ui_hint: "显示空结果说明"
```

### 异常检测失败
```yaml
condition: anomaly_detection_failed
actions:
  - 使用简化检测规则
  - 仅进行阈值检查
  - 标注分析能力受限
  - 建议人工复核
fallback: "basic_threshold_check"
```

</exception_handling>

## 质量检查清单

<quality_checklist>
### 准备阶段
- [ ] 范围确认合理
- [ ] 设备清单完整
- [ ] 任务规划有效

### 数据采集阶段
- [ ] 数据覆盖率 > 95%
- [ ] 数据质量良好
- [ ] 告警数据完整
- [ ] 保护状态获取

### 分析诊断阶段
- [ ] 异常检测完成
- [ ] 健康评估合理
- [ ] 趋势分析（如适用）

### 报告生成阶段
- [ ] 关键发现突出
- [ ] 建议可操作
- [ ] 格式规范完整
</quality_checklist>

---
*Playbook Version: 2.0 | Last Updated: 2024-01*
