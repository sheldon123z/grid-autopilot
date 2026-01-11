# 故障诊断处置Playbook

<playbook_identity>
```
╔══════════════════════════════════════════════════════════════════════╗
║                    故障诊断与处置全流程 Playbook                        ║
╠══════════════════════════════════════════════════════════════════════╣
║  Playbook ID  │ fault_diagnosis_disposal                             ║
║  名称         │ 故障诊断与处置全流程                                   ║
║  适用模块     │ FCDS (故障协同处置系统)                                ║
║  风险级别     │ HIGH ⚠️                                               ║
║  版本         │ v2.0                                                  ║
╚══════════════════════════════════════════════════════════════════════╝
```
</playbook_identity>

## 触发条件

<triggers>
| 触发类型 | 条件描述 | 优先级 |
|---------|---------|-------|
| 自动触发 | 收到 critical 级别告警 | P0 |
| 自动触发 | 收到 major 级别告警且数量 >= 3 | P1 |
| 用户触发 | 用户请求"诊断故障" / "分析告警" | P1 |
| 快捷入口 | 点击"故障诊断"按钮 | P1 |
| 联动触发 | 其他Playbook请求故障诊断 | P2 |
</triggers>

## 输入参数Schema

<input_schema>
```yaml
fault_diagnosis_input:
  type: object
  required: []
  properties:
    alarm_ids:
      type: array
      items: { type: string }
      description: "触发告警ID列表，为空则自动获取最近活动告警"
      example: ["ALM-20240115-001", "ALM-20240115-002"]

    equipment_id:
      type: string
      description: "指定故障设备ID，可选"
      example: "SUBSTATION_YG_10kV_BUS_I"

    symptoms:
      type: array
      items: { type: string }
      description: "用户描述的故障症状"
      example: ["电压波动", "保护动作", "接地信号"]

    urgency:
      type: string
      enum: [normal, urgent, critical]
      default: normal
      description: |
        紧急程度:
        - normal: 常规诊断，完整流程
        - urgent: 加急诊断，简化部分步骤
        - critical: 紧急模式，快速诊断，最短路径

    context:
      type: object
      properties:
        weather:
          type: string
          description: "天气情况"
        recent_operations:
          type: array
          description: "最近操作记录"
        maintenance_info:
          type: object
          description: "在建工程/检修信息"
```
</input_schema>

## 执行流程图

<flow_diagram>
```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                         故障诊断处置执行流程                                    ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                               ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 1: 数据采集 (DATA_FETCH)                    │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [START] ──▶ [Step 1: 告警汇聚] ──▶ [Step 2: 告警关联]                 │  ║
║  │                      │                      │                           │  ║
║  │                      ▼                      ▼                           │  ║
║  │              AlarmClusterCard        correlation_graph                  │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 2: 诊断分析 (DIAGNOSIS)                     │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 3: 故障诊断] ──▶ [Step 4: 根因追溯] ──▶ [Step 5: 影响评估]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    DiagnosisCard          evidence_chain         impact_report          │  ║
║  │                                                                         │  ║
║  │   ┌──────────────────────────────────────────────────────────────┐      │  ║
║  │   │  置信度检查: confidence < 0.7 ? ──▶ 请求人工确认/补充信息    │      │  ║
║  │   └──────────────────────────────────────────────────────────────┘      │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 3: 方案决策 (DISPOSAL)                      │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 6: 方案生成] ──▶ [Step 7: 方案评估] ──▶ [Step 8: 方案选择]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │   candidate_plans        RiskAssessmentCard      DisposalPlanCard       │  ║
║  │                                                                         │  ║
║  │   ┌──────────────────────────────────────────────────────────────┐      │  ║
║  │   │  风险检查: risk_level in [high, critical] ? ──▶ 需更高级审批  │      │  ║
║  │   └──────────────────────────────────────────────────────────────┘      │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 4: 执行监控 (EXECUTION)                     │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 9: 执行确认] ──▶ [Step 10: 执行监控] ──▶ [Step 11: 完成验证]    │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │   user_confirmation    ExecutionProgressCard     verification_report    │  ║
║  │                                                                         │  ║
║  │   ┌──────────────────────────────────────────────────────────────┐      │  ║
║  │   │  异常处理: exception ? ──▶ 暂停 ──▶ 评估 ──▶ 重试/跳过/终止   │      │  ║
║  │   └──────────────────────────────────────────────────────────────┘      │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 5: 总结归档 (REVIEW)                        │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 12: 生成报告] ──▶ [Step 13: 案例归档] ──▶ [END]                 │  ║
║  │          │                      │                                       │  ║
║  │          ▼                      ▼                                       │  ║
║  │   FaultReportCard          case_archived                                │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```
</flow_diagram>

## 执行步骤详解

<execution_steps>

### PHASE 1: 数据采集 (DATA_FETCH)

---

#### Step 1: 告警汇聚
**目的**: 收集并聚类相关告警，识别关联事件

**前置条件**: 无

**工具调用**:
```yaml
tool: cluster_alarms
params:
  alarm_ids: "${input.alarm_ids}"  # 为空则获取最近活动告警
  time_window: "30m"               # 30分钟时间窗口
  algorithm: "hybrid"              # 混合聚类算法
timeout: 10s
retry: 2
```

**预期输出**:
```yaml
output:
  clusters:
    - cluster_id: string
      root_alarm: object           # 根告警
      related_alarms: array        # 关联告警列表
      alarm_count: integer
      possible_cause: string       # 初步原因判断
      affected_area: string        # 影响区域
  total_clusters: integer
  unclustered_alarms: array        # 未能聚类的告警
```

**输出卡片**: AlarmClusterCard

**异常处理**:
| 异常情况 | 处理策略 |
|---------|---------|
| 无活动告警 | 提示无告警，询问是否查询历史告警 |
| 聚类超时 | 使用简化算法重试，或返回部分结果 |
| 单个告警 | 跳过聚类，直接进入诊断 |

---

#### Step 2: 告警关联
**目的**: 分析告警间的因果关系，识别根源告警

**前置条件**: Step 1 完成

**工具调用**:
```yaml
tool: correlate_alarms
params:
  alarm_ids: "${step1.all_alarm_ids}"  # 所有聚类告警
  include_topology: true                # 包含拓扑关联
  include_temporal: true                # 包含时序关联
timeout: 15s
retry: 2
```

**预期输出**:
```yaml
output:
  correlation_graph:
    nodes: array                    # 告警节点
    edges: array                    # 因果关系边
  root_cause_candidates:            # 根因候选
    - alarm_id: string
      probability: float
      reasoning: string
  correlation_strength: float       # 关联强度
```

**异常处理**:
| 异常情况 | 处理策略 |
|---------|---------|
| 关联分析失败 | 使用规则匹配降级 |
| 无明显关联 | 标记为独立事件，继续诊断 |

---

### PHASE 2: 诊断分析 (DIAGNOSIS)

---

#### Step 3: 故障诊断
**目的**: 诊断故障类型和原因

**前置条件**: Step 1, Step 2 完成

**工具调用**:
```yaml
tool: diagnose_fault
params:
  alarm_cluster: "${step1.clusters}"
  correlations: "${step2.correlation_graph}"
  symptoms: "${input.symptoms}"
  equipment_id: "${input.equipment_id}"
  include_similar_cases: true       # 匹配相似案例
timeout: 20s
retry: 1
```

**预期输出**:
```yaml
output:
  diagnosis_id: string
  fault_type: string                # 故障类型
  fault_category: string            # 故障分类
  root_cause: string                # 根本原因
  confidence: float                 # 置信度 0-1
  evidence:                         # 证据列表
    - source: string
      description: string
      weight: float
  similar_cases:                    # 相似案例
    - case_id: string
      similarity: float
      resolution: string
```

**输出卡片**: DiagnosisCard

**置信度检查**:
```python
if confidence < 0.5:
    # 低置信度 - 请求人工确认
    action = "request_human_confirmation"
    message = "诊断置信度较低，请确认或提供更多信息"
elif confidence < 0.7:
    # 中等置信度 - 警告但继续
    action = "warn_and_continue"
    message = "诊断结果仅供参考，建议人工复核"
else:
    # 高置信度 - 正常继续
    action = "continue"
```

---

#### Step 4: 根因追溯
**目的**: 追溯故障根本原因，构建证据链

**前置条件**: Step 3 完成

**工具调用**:
```yaml
tool: trace_root_cause
params:
  fault_id: "${step3.diagnosis_id}"
  depth: 3                          # 追溯深度
  include_timeline: true            # 包含时间线
timeout: 15s
retry: 1
```

**预期输出**:
```yaml
output:
  fault_id: string
  root_cause_chain:                 # 根因链
    - level: integer
      cause: string
      evidence: string
      confidence: float
  contributing_factors: array       # 促成因素
  timeline:                         # 事件时间线
    - time: datetime
      event: string
      source: string
```

---

#### Step 5: 影响评估
**目的**: 评估故障影响范围和程度

**前置条件**: Step 3 完成

**工具调用**:
```yaml
tool: assess_impact
params:
  fault_id: "${step3.diagnosis_id}"
  scope: "full"                     # 完整评估
timeout: 15s
retry: 1
```

**预期输出**:
```yaml
output:
  impact_summary:
    severity: string                # minor|moderate|major|critical
    load_loss_mw: float             # 负荷损失(MW)
    affected_users: integer         # 影响用户数
    affected_equipment_count: integer
    estimated_duration: string      # 预计持续时间
  affected_areas:                   # 受影响区域
    - region: string
      impact_level: string
      affected_loads: array
  supply_reliability:
    pre_fault: float
    current: float
    degradation: float
  restoration_priority: string      # 恢复优先级
```

**影响级别判定**:
```python
severity_rules = {
    "critical": load_loss > 10 or affected_users > 10000,
    "major": load_loss > 5 or affected_users > 5000,
    "moderate": load_loss > 1 or affected_users > 1000,
    "minor": True  # 默认
}
```

---

### PHASE 3: 方案决策 (DISPOSAL)

---

#### Step 6: 方案生成
**目的**: 生成候选处置方案

**前置条件**: Step 3, Step 5 完成

**工具调用**:
```yaml
tool: generate_plans
params:
  diagnosis_result: "${step3}"
  impact_assessment: "${step5}"
  constraints:
    max_switching_ops: 10           # 最大操作数
    max_outage_duration: "30m"      # 最大停电时长
    avoid_equipment: []             # 避免操作的设备
    priority_loads: []              # 优先恢复负荷
  plan_count: 3                     # 生成方案数量
  include_emergency: true           # 包含应急方案
timeout: 30s
retry: 1
```

**预期输出**:
```yaml
output:
  plans:
    - plan_id: string
      plan_name: string
      plan_type: string             # standard|emergency|temporary
      priority: integer
      confidence: float
      risk_level: string
      procedures: array
      total_estimated_time: string
      expected_outcome: string
      pros: array
      cons: array
  recommended_plan: string
  recommendation_reason: string
```

**紧急模式调整** (urgency = critical):
```yaml
constraints:
  max_switching_ops: 5              # 减少操作数
  prioritize_speed: true            # 优先速度
  plan_count: 2                     # 减少方案数
```

---

#### Step 7: 方案评估
**目的**: 评估方案可行性和安全性

**前置条件**: Step 6 完成

**工具调用序列**:
```yaml
# 对每个候选方案执行评估
for plan_id in step6.plan_ids:
  - tool: evaluate_plan
    params:
      plan_id: "${plan_id}"
      evaluation_dimensions:
        - feasibility
        - safety
        - effectiveness
        - efficiency
    timeout: 10s

  - tool: assess_safety
    params:
      plan_id: "${plan_id}"
      check_items:
        - five_prevention     # 五防校核
        - n1_security         # N-1安全
        - protection_coordination
        - personnel_safety
    timeout: 10s
```

**预期输出**:
```yaml
output:
  evaluations:
    - plan_id: string
      overall_score: float
      grade: string                 # A|B|C|D|F
      dimension_scores: object
      safety_level: string          # safe|acceptable|warning|dangerous
      risks: array
      approval_required: boolean
      approver_level: string
```

**输出卡片**: RiskAssessmentCard

**风险检查**:
```python
if any(plan.risk_level in ["high", "critical"]):
    requires_higher_approval = True
    approver_level = "调度长" if risk_level == "critical" else "值班负责人"
```

---

#### Step 8: 方案选择
**目的**: 选择最优方案

**前置条件**: Step 7 完成

**工具调用**:
```yaml
tool: select_best_plan
params:
  plan_ids: "${step6.plan_ids}"
  criteria:
    weights:
      safety: 0.40                  # 安全权重最高
      speed: 0.25                   # 速度次之
      reliability: 0.20             # 可靠性
      cost: 0.15                    # 成本
  evaluation_results: "${step7.evaluations}"
timeout: 5s
```

**预期输出**:
```yaml
output:
  selected_plan: string
  scores:
    plan_id_1: float
    plan_id_2: float
  selection_reason: string
  trade_offs: array
```

**输出卡片**: DisposalPlanCard (推荐方案)

---

### PHASE 4: 执行监控 (EXECUTION)

---

#### Step 9: 执行确认
**目的**: 获取用户确认执行

**前置条件**: Step 8 完成

**确认流程**:
```yaml
confirmation:
  type: user_confirmation
  message: |
    即将执行处置方案：${selected_plan.plan_name}

    ⚠️ 请确认以下信息：
    - 风险等级：${selected_plan.risk_level}
    - 预计耗时：${selected_plan.total_estimated_time}
    - 操作步骤：${selected_plan.procedures.length}步

    是否确认执行？

  options:
    - label: "确认执行"
      action: "execute"
      primary: true
    - label: "查看详情"
      action: "view_details"
    - label: "选择其他方案"
      action: "select_other"
    - label: "取消"
      action: "cancel"

  timeout: 300s                     # 5分钟超时
  on_timeout: "auto_cancel"
```

**审批要求**:
| 风险等级 | 审批要求 |
|---------|---------|
| low | 调度员确认即可 |
| medium | 值班负责人确认 |
| high | 调度长审批 |
| critical | 调度长审批 + 安全部门会签 |

---

#### Step 10: 执行监控
**目的**: 执行方案并实时监控进度

**前置条件**: Step 9 用户确认

**工具调用**:
```yaml
# 启动执行
tool: start_execution
params:
  plan_id: "${selected_plan.plan_id}"
  executor: "${current_user}"
  notes: "${user_notes}"
requires_confirmation: true
timeout: 30s
```

**持续监控**:
```yaml
# 循环监控执行进度
loop:
  condition: "execution.status in ['running', 'waiting_confirmation']"
  interval: 5s
  max_iterations: 1000

  tool: monitor_progress
  params:
    execution_id: "${execution_id}"
    include_logs: true
```

**预期输出**: ExecutionProgressCard (实时更新)

**步骤确认处理**:
```python
if step.requires_confirmation:
    # 生成步骤确认请求
    confirmation = {
        "step": step.number,
        "action": step.action,
        "risk_note": step.safety_note,
        "checklist": step.preconditions
    }
    await user_confirmation(confirmation)
```

**异常处理流程**:
```yaml
on_exception:
  - action: pause_execution
    immediate: true

  - action: evaluate_exception
    params:
      exception: "${exception}"
      current_step: "${current_step}"

  - action: present_options
    options:
      - label: "重试当前步骤"
        action: "retry"
        condition: "exception.retryable"
      - label: "跳过当前步骤"
        action: "skip"
        condition: "step.skippable"
        requires_confirmation: true
      - label: "回滚已执行步骤"
        action: "rollback"
        condition: "rollback_available"
      - label: "终止执行"
        action: "abort"
        requires_confirmation: true
```

---

#### Step 11: 完成验证
**目的**: 验证处置效果

**前置条件**: Step 10 执行完成

**工具调用**:
```yaml
tool: verify_completion
params:
  execution_id: "${execution_id}"
  verification_items:
    - system_state                  # 系统状态恢复
    - load_restored                 # 负荷恢复
    - alarms_cleared                # 告警清除
    - protection_normal             # 保护正常
timeout: 30s
```

**预期输出**:
```yaml
output:
  verification_passed: boolean
  verification_results:
    - item: string
      expected: object
      actual: object
      passed: boolean
      notes: string
  final_status: string              # success|partial|failed
  completion_time: datetime
  summary: string
  follow_up_actions: array
```

**验证失败处理**:
```python
if not verification_passed:
    # 分析失败原因
    failed_items = [r for r in results if not r.passed]

    # 生成补救建议
    remediation = generate_remediation(failed_items)

    # 请求人工确认
    await notify_operator({
        "message": "部分验证项未通过",
        "failed_items": failed_items,
        "remediation": remediation
    })
```

---

### PHASE 5: 总结归档 (REVIEW)

---

#### Step 12: 生成报告
**目的**: 生成故障分析报告

**前置条件**: Step 11 完成

**工具调用**:
```yaml
tool: generate_report
params:
  fault_id: "${step3.diagnosis_id}"
  include_sections:
    - summary                       # 概要
    - timeline                      # 时间线
    - diagnosis                     # 诊断详情
    - disposal                      # 处置过程
    - verification                  # 验证结果
    - lessons_learned               # 经验教训
  format: "markdown"
timeout: 30s
```

**输出卡片**: FaultReportCard

---

#### Step 13: 案例归档
**目的**: 将案例归档到知识库

**前置条件**: Step 12 完成

**工具调用**:
```yaml
tool: archive_case
params:
  fault_id: "${step3.diagnosis_id}"
  report_id: "${step12.report_id}"
  tags:
    - fault_type: "${step3.fault_type}"
    - equipment_type: "${affected_equipment.type}"
    - voltage_level: "${affected_equipment.voltage_level}"
  searchable: true
timeout: 10s
```

</execution_steps>

## 输出卡片序列

<output_cards>
```
诊断阶段:
├── 1. AlarmClusterCard     - 告警聚类展示
└── 2. DiagnosisCard        - 诊断结果

决策阶段:
├── 3. RiskAssessmentCard   - 风险评估
└── 4. DisposalPlanCard     - 处置方案 (带执行按钮)

执行阶段:
└── 5. ExecutionProgressCard - 执行进度 (实时更新)

总结阶段:
└── 6. FaultReportCard      - 故障报告
```
</output_cards>

## 后续动作建议

<follow_up_actions>
| 优先级 | 动作 | 触发条件 | 描述 |
|-------|------|---------|------|
| P0 | 验证故障恢复 | 执行完成 | 确认系统恢复正常运行 |
| P1 | 生成故障报告 | 验证通过 | 生成完整故障分析报告 |
| P1 | 更新案例库 | 报告生成 | 将案例归档供后续参考 |
| P2 | 安排设备检修 | 诊断为设备故障 | 制定检修计划 |
| P2 | 通知相关人员 | 影响范围大 | 通知运维人员和管理层 |
| P3 | 趋势分析 | 类似故障频发 | 分析是否存在系统性问题 |
</follow_up_actions>

## 异常处理策略

<exception_handling>

### 诊断置信度低
```yaml
condition: confidence < 0.7
actions:
  - 展示所有可能原因及置信度
  - 高亮关键不确定因素
  - 请求人工补充信息
  - 提供进一步诊断建议
ui_hint: "显示多假设对比卡片"
```

### 无可行方案
```yaml
condition: plans.length == 0
actions:
  - 说明约束条件导致无方案
  - 建议放宽约束条件
  - 提供应急处置建议
  - 建议联系上级调度
ui_hint: "显示约束条件说明和建议"
```

### 执行步骤失败
```yaml
condition: step.status == "failed"
actions:
  - 立即暂停执行
  - 显示失败原因和影响
  - 评估是否可重试
  - 提供重试/跳过/终止选项
  - 记录异常日志
ui_hint: "显示执行异常卡片，包含处理选项"
```

### 风险超标
```yaml
condition: risk_level in ["high", "critical"]
actions:
  - 禁止自动执行
  - 详细展示风险点
  - 要求更高级别审批
  - 提供降级方案选项
ui_hint: "高亮风险提示，显示审批流程"
```

### 执行超时
```yaml
condition: execution_time > max_time * 1.5
actions:
  - 暂停执行
  - 分析超时原因
  - 评估当前状态
  - 请求人工决策
ui_hint: "显示超时警告，提供继续/终止选项"
```

</exception_handling>

## 紧急模式 (Critical Mode)

<emergency_mode>
当 `urgency = critical` 时，启用紧急模式：

### 流程简化
```yaml
simplified_steps:
  # 合并步骤
  - "Step 1+2" → "快速告警分析"     # 简化聚类和关联
  - "Step 3+4" → "快速诊断"         # 跳过详细根因追溯
  - "Step 6+7+8" → "快速方案选择"   # 直接选择最快方案

  # 跳过步骤
  - skip: "Step 12, 13"              # 延迟生成报告和归档

target_completion: "< 2分钟"         # 目标完成时间
```

### 确认简化
```yaml
confirmation:
  mode: "streamlined"
  only_critical_steps: true          # 仅确认关键步骤
  auto_approve_low_risk: true        # 自动批准低风险操作
  timeout: 60s                       # 缩短超时时间
```

### 通知机制
```yaml
notifications:
  - type: "sms"
    recipients: ["值班调度员", "调度长"]
    message: "紧急故障处置已启动"

  - type: "broadcast"
    channel: "调度大厅"
    message: "紧急故障处置进行中"
```

### 恢复常规模式
```yaml
post_emergency:
  - 补充详细诊断分析
  - 生成完整故障报告
  - 案例归档
  - 复盘总结
```
</emergency_mode>

## 质量检查清单

<quality_checklist>
### 数据采集阶段
- [ ] 告警采集完整
- [ ] 聚类结果合理
- [ ] 关联关系正确

### 诊断分析阶段
- [ ] 故障类型识别准确
- [ ] 根因分析有据可依
- [ ] 影响评估全面
- [ ] 置信度标注合理

### 方案决策阶段
- [ ] 方案可执行
- [ ] 安全校核通过
- [ ] 风险评估完整
- [ ] 选择依据充分

### 执行监控阶段
- [ ] 确认流程完整
- [ ] 进度监控实时
- [ ] 异常处理及时
- [ ] 验证结果准确

### 总结归档阶段
- [ ] 报告内容完整
- [ ] 案例正确归档
- [ ] 经验教训提炼
</quality_checklist>

---
*Playbook Version: 2.0 | Last Updated: 2024-01*
