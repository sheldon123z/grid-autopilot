# 风险评估Playbook

<playbook_metadata>
playbook_id: risk_assessment
name: 操作风险评估流程
version: 2.0
module: ISDP/risk-check
risk_level: medium
timeout: 180000
author: Grid AutoPilot Team
</playbook_metadata>

## 概述

本Playbook定义了完整的操作风险评估流程，包括潮流计算、N-1安全分析、稳定性校核等多维度评估，确保电网操作的安全可靠。

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        风险评估流程总览                                      │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌──────────┐   │
│   │  DATA_FETCH │───▶│  ANALYSIS   │───▶│ VALIDATION  │───▶│  REVIEW  │   │
│   │  数据获取   │    │  分析计算   │    │  安全校核   │    │ 结果输出 │   │
│   └─────────────┘    └─────────────┘    └─────────────┘    └──────────┘   │
│         │                  │                  │                  │         │
│         ▼                  ▼                  ▼                  ▼         │
│   ┌───────────┐    ┌─────────────┐    ┌─────────────┐    ┌───────────┐   │
│   │・运行状态  │    │・潮流计算   │    │・安全校核   │    │・风险报告  │   │
│   │・拓扑结构  │    │・N-1分析    │    │・稳定性评估 │    │・缓解措施  │   │
│   │・保护配置  │    │・短路计算   │    │・综合评分   │    │・审批建议  │   │
│   └───────────┘    └─────────────┘    └─────────────┘    └───────────┘   │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 触发条件

<trigger_conditions>
### 自动触发场景
| 场景 | 触发条件 | 评估深度 |
|------|----------|----------|
| 计划提交 | 调度计划提交前 | standard |
| 操作审批 | 操作票生成后 | standard |
| 方案评估 | 处置方案生成后 | comprehensive |
| 定时评估 | 每日安全校核 | quick |

### 用户触发场景
| 场景 | 触发方式 | 优先级 |
|------|----------|--------|
| 主动评估 | 用户请求风险评估 | normal |
| 场景分析 | What-if场景模拟 | normal |
| 快速检查 | 快捷按钮"风险评估" | normal |

### 触发意图识别关键词
```yaml
keywords:
  primary:
    - 风险评估
    - 风险分析
    - 安全校核
    - 潮流计算
    - N-1分析
  secondary:
    - 是否安全
    - 能否执行
    - 有什么风险
    - 影响评估
  exclusion:
    - 故障诊断
    - 告警处理
```
</trigger_conditions>

---

## 输入参数Schema

<input_schema>
```yaml
RiskAssessmentInput:
  type: object
  required:
    - assessment_type
    - target
  properties:
    assessment_type:
      type: string
      enum: [operation, plan, scenario]
      description: |
        评估类型:
        - operation: 单一操作评估
        - plan: 调度计划评估
        - scenario: What-if场景评估

    target:
      type: object
      description: 评估目标，根据assessment_type有不同结构
      oneOf:
        - $ref: '#/OperationTarget'
        - $ref: '#/PlanTarget'
        - $ref: '#/ScenarioTarget'

    detail_level:
      type: string
      enum: [quick, standard, comprehensive]
      default: standard
      description: |
        评估深度:
        - quick: 快速评估，仅基础潮流计算（<30s）
        - standard: 标准评估，潮流+N-1分析（<120s）
        - comprehensive: 全面评估，含稳定性分析（<300s）

    constraints:
      type: array
      description: 评估约束条件
      items:
        type: object
        properties:
          type:
            type: string
            enum: [time_window, equipment_limit, load_limit]
          value:
            type: object

    context:
      type: object
      description: 上下文信息
      properties:
        triggered_by:
          type: string
          description: 触发来源（plan_id/ticket_id/user）
        priority:
          type: string
          enum: [low, normal, high, urgent]

OperationTarget:
  type: object
  required:
    - equipment_id
    - operation_type
  properties:
    equipment_id:
      type: string
      description: 目标设备ID
    operation_type:
      type: string
      enum: [switch_off, switch_on, isolate, restore, maintenance]
    scheduled_time:
      type: string
      format: datetime
    duration:
      type: number
      description: 预计持续时间（分钟）

PlanTarget:
  type: object
  required:
    - plan_id
  properties:
    plan_id:
      type: string
      description: 调度计划ID
    validate_all_steps:
      type: boolean
      default: true
      description: 是否校验所有步骤

ScenarioTarget:
  type: object
  required:
    - changes
  properties:
    description:
      type: string
      description: 场景描述
    changes:
      type: array
      description: 预期的系统变更
      items:
        type: object
        properties:
          equipment_id:
            type: string
          change_type:
            type: string
            enum: [status_change, load_change, generation_change]
          before_value: {}
          after_value: {}
    base_case:
      type: string
      enum: [current, historical, custom]
      default: current
```
</input_schema>

---

## 执行步骤

<execution_flow>
```
                          风险评估执行流程
    ═══════════════════════════════════════════════════════════════

    ┌──────────────────────────────────────────────────────────────┐
    │ Step 1: DATA_FETCH - 基础信息获取                            │
    ├──────────────────────────────────────────────────────────────┤
    │ 1.1 获取实时运行数据 ──────────────────────────────────────▶ │
    │ 1.2 获取拓扑结构 ─────────────────────────────────────────▶  │
    │ 1.3 获取保护配置（comprehensive模式）──────────────────────▶ │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 2: ANALYSIS - 潮流计算                                  │
    ├──────────────────────────────────────────────────────────────┤
    │ 计算操作后的潮流分布，检查电压、热稳定约束                   │
    │ ・收敛状态 ・节点电压 ・支路潮流 ・网损 ・越限信息            │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 3: ANALYSIS - N-1安全分析（standard/comprehensive）     │
    ├──────────────────────────────────────────────────────────────┤
    │ 分析单一故障下的安全裕度                                     │
    │ ・N-1通过率 ・关键故障集 ・裕度分析 ・薄弱环节               │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 4: ANALYSIS - 短路电流计算（comprehensive）             │
    ├──────────────────────────────────────────────────────────────┤
    │ 计算短路电流，校验开断容量                                   │
    │ ・三相短路电流 ・单相接地电流 ・开关开断裕度                  │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 5: VALIDATION - 综合安全校核                            │
    ├──────────────────────────────────────────────────────────────┤
    │ 综合所有分析结果进行安全检查                                 │
    │ ・电压校核 ・热稳定校核 ・动态稳定校核 ・保护配合校核        │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 6: HYPOTHESIS - 风险综合评估                            │
    ├──────────────────────────────────────────────────────────────┤
    │ 综合评估风险等级，生成缓解措施建议                           │
    │ ・综合风险等级 ・风险因素列表 ・缓解措施 ・审批建议           │
    └──────────────────────────────────────────────────────────────┘
                                │
                                ▼
    ┌──────────────────────────────────────────────────────────────┐
    │ Step 7: REVIEW - 生成评估报告                                │
    ├──────────────────────────────────────────────────────────────┤
    │ 生成可视化评估报告卡片                                       │
    │ ・RiskAssessmentCard ・DataDisplayCard ・TopologyViewCard    │
    └──────────────────────────────────────────────────────────────┘
```
</execution_flow>

---

### Step 1: 基础信息获取 (DATA_FETCH)

<step id="1" phase="DATA_FETCH" parallel="true">
**目的**: 获取评估所需的基础数据

**并行工具调用**:

#### 1.1 获取实时运行数据
```yaml
tool: fetch_realtime_data
params:
  equipment_ids: ${affected_equipment_ids}
  metrics:
    - voltage
    - current
    - power
    - load_rate
    - status
timeout: 15000
retry:
  max_attempts: 2
  backoff: linear

expected_output:
  type: array
  items:
    equipment_id: string
    metrics:
      voltage: {value: number, unit: "kV", quality: string}
      current: {value: number, unit: "A", quality: string}
      power: {value: number, unit: "MW", quality: string}
      load_rate: {value: number, unit: "%", quality: string}
      status: {value: string, quality: string}
    timestamp: datetime
```

#### 1.2 获取拓扑结构
```yaml
tool: query_topology
params:
  equipment_id: ${target.equipment_id}
  depth: 3  # 扩展到3层关联设备
  include_attributes:
    - voltage_level
    - switch_status
    - protection_zone
timeout: 10000

expected_output:
  nodes: array<TopologyNode>
  edges: array<TopologyEdge>
  affected_equipment: array<string>
  supply_paths: array<SupplyPath>
```

#### 1.3 获取保护配置（comprehensive模式）
```yaml
condition: detail_level == "comprehensive"
tool: fetch_protection_settings
params:
  equipment_ids: ${topology_result.affected_equipment}
  include:
    - main_protection
    - backup_protection
    - reclosing_settings
timeout: 10000

expected_output:
  protection_zones: array<ProtectionZone>
  relay_settings: array<RelaySetting>
```

**异常处理**:
```yaml
exceptions:
  - error: "数据获取超时"
    action:
      - 使用最近有效缓存数据
      - 标注数据时间戳
      - 降低评估置信度5%

  - error: "设备不存在"
    action:
      - 记录无效设备ID
      - 跳过该设备继续评估
      - 在结果中标注数据不完整

  - error: "拓扑数据缺失"
    action:
      - 使用简化拓扑模型
      - 限制分析范围到直接关联设备
      - 警告结果可能不完整
```
</step>

---

### Step 2: 潮流计算 (ANALYSIS)

<step id="2" phase="ANALYSIS" critical="true">
**目的**: 计算操作后的潮流分布，检查电压、热稳定约束

**工具调用**:
```yaml
tool: run_power_flow
params:
  scenario:
    base_case: ${context.base_case || "current"}
    changes: ${target.changes}
    calculation_mode: "AC"  # 交流潮流
  options:
    max_iterations: 100
    convergence_threshold: 0.0001
    flat_start: false
    distributed_slack: true
  output_options:
    include_losses: true
    include_sensitivity: ${detail_level != "quick"}
timeout: 30000
retry:
  max_attempts: 3
  backoff: exponential

expected_output:
  converged: boolean
  iterations: number
  mismatch: number

  bus_results:
    - bus_id: string
      voltage_pu: number
      voltage_kv: number
      angle_deg: number
      p_gen_mw: number
      q_gen_mvar: number
      p_load_mw: number
      q_load_mvar: number

  branch_results:
    - branch_id: string
      from_bus: string
      to_bus: string
      p_from_mw: number
      q_from_mvar: number
      p_to_mw: number
      q_to_mvar: number
      loading_percent: number
      losses_mw: number
      losses_mvar: number

  violations:
    voltage:
      - bus_id: string
        voltage_pu: number
        limit_type: "over|under"
        limit_value: number
        deviation: number
    thermal:
      - branch_id: string
        loading_percent: number
        rating_mva: number
        overload_percent: number

  system_summary:
    total_generation_mw: number
    total_load_mw: number
    total_losses_mw: number
    loss_percent: number
    max_loading_percent: number
    min_voltage_pu: number
    max_voltage_pu: number
```

**结果分析**:
```yaml
analysis_rules:
  convergence_check:
    - if: not converged
      then:
        flag: "CRITICAL"
        message: "潮流计算不收敛，无法评估"
        action: "尝试调整计算参数或简化模型"

  voltage_check:
    - if: min_voltage_pu < 0.95
      then:
        flag: "WARNING"
        message: "存在低电压节点"
    - if: max_voltage_pu > 1.05
      then:
        flag: "WARNING"
        message: "存在高电压节点"

  thermal_check:
    - if: any(loading_percent > 100)
      then:
        flag: "CRITICAL"
        message: "存在过载线路"
    - if: any(loading_percent > 80)
      then:
        flag: "WARNING"
        message: "部分线路负载较高"
```

**异常处理**:
```yaml
exceptions:
  - error: "潮流不收敛"
    severity: critical
    actions:
      1. 检查网络连通性
      2. 检查发电负荷平衡
      3. 尝试调整计算参数:
         - 增大迭代次数到200
         - 放宽收敛阈值到0.001
         - 使用平启动
      4. 若仍不收敛:
         - 标记为需人工判断
         - 提供可能原因分析:
           a. 数据问题（负荷过大、发电不足）
           b. 网络孤岛
           c. 电压异常
         - 建议简化场景重新评估

  - error: "计算超时"
    severity: high
    actions:
      1. 减少计算节点范围
      2. 使用直流潮流近似
      3. 返回部分结果并标注
```
</step>

---

### Step 3: N-1安全分析 (ANALYSIS)

<step id="3" phase="ANALYSIS" condition="detail_level in ['standard', 'comprehensive']">
**目的**: 分析单一故障下的安全裕度

**工具调用**:
```yaml
tool: run_contingency
params:
  base_case: ${step2.scenario}
  contingency_selection:
    mode: ${detail_level == "comprehensive" ? "full" : "auto_select"}
    auto_criteria:
      - high_loading_branches  # 负载率>60%的支路
      - critical_generators    # 大容量机组
      - tie_lines             # 联络线
    max_contingencies: ${detail_level == "comprehensive" ? 500 : 100}

  analysis_options:
    check_voltage: true
    check_thermal: true
    check_transient: ${detail_level == "comprehensive"}
    parallel_execution: true

  thresholds:
    voltage_low: 0.90
    voltage_high: 1.10
    thermal_limit: 100  # 百分比

timeout: 120000
retry:
  max_attempts: 2

expected_output:
  summary:
    total_analyzed: number
    n1_passed: number
    n1_failed: number
    pass_rate: number
    analysis_time_seconds: number

  results:
    - contingency_id: string
      description: string
      element_outage: string
      severity_index: number
      passed: boolean
      violations:
        - type: "voltage|thermal|transient"
          element: string
          value: number
          limit: number
          severity: string

  critical_contingencies:
    - contingency_id: string
      description: string
      severity_rank: number
      impact:
        load_loss_mw: number
        affected_buses: number
      worst_violation:
        type: string
        element: string
        value: number

  weak_points:
    - element: string
      type: string
      frequency: number  # 在多少故障场景中出现问题
      recommendation: string
```

**结果分析**:
```yaml
n1_analysis_rules:
  pass_rate_check:
    - if: pass_rate < 0.90
      then:
        risk_level: "critical"
        message: "N-1通过率过低，系统安全裕度不足"
    - if: pass_rate < 0.95
      then:
        risk_level: "high"
        message: "N-1通过率较低，存在安全隐患"
    - if: pass_rate < 0.98
      then:
        risk_level: "medium"
        message: "N-1通过率一般，建议关注薄弱环节"

  critical_check:
    - if: any(severity_index > 0.8)
      then:
        flag: "CRITICAL"
        action: "识别并标记高风险故障场景"
```

**异常处理**:
```yaml
exceptions:
  - error: "N-1计算超时"
    severity: medium
    actions:
      1. 减少故障集规模（取Top 50关键故障）
      2. 返回已完成的分析结果
      3. 标注未完成的故障分析:
         - 已分析: X个
         - 未分析: Y个
         - 建议后续补充分析
      4. 基于已有结果给出初步评估

  - error: "部分场景不收敛"
    severity: low
    actions:
      1. 记录不收敛场景
      2. 标记为潜在高风险
      3. 继续其他场景分析
```
</step>

---

### Step 4: 短路电流计算 (ANALYSIS)

<step id="4" phase="ANALYSIS" condition="detail_level == 'comprehensive'">
**目的**: 计算短路电流，校验开断容量

**工具调用**:
```yaml
tool: run_short_circuit
params:
  scenario: ${step2.scenario}
  fault_locations: ${topology_result.affected_equipment}
  fault_types:
    - three_phase      # 三相短路
    - single_phase     # 单相接地
  calculation_standard: "IEC60909"

  output_options:
    include_contributions: true  # 短路电流贡献
    include_dc_component: true   # 直流分量

timeout: 60000

expected_output:
  fault_results:
    - fault_location: string
      fault_type: string
      fault_current_ka:
        initial: number      # 初始短路电流
        peak: number         # 冲击电流
        breaking: number     # 开断电流
        steady_state: number # 稳态短路电流
      contributions:
        - source: string
          current_ka: number
          percentage: number

  breaker_check:
    - breaker_id: string
      rated_breaking_ka: number
      calculated_breaking_ka: number
      margin_percent: number
      adequate: boolean

  summary:
    max_fault_current_ka: number
    max_fault_location: string
    breakers_inadequate: array<string>
```

**异常处理**:
```yaml
exceptions:
  - error: "短路计算不收敛"
    action:
      - 使用简化模型估算
      - 标注为估算值
      - 建议人工复核
```
</step>

---

### Step 5: 综合安全校核 (VALIDATION)

<step id="5" phase="VALIDATION" critical="true">
**目的**: 综合所有分析结果进行安全检查

**工具调用**:
```yaml
tool: check_safety
params:
  operation: ${target}
  analysis_results:
    power_flow: ${step2.result}
    contingency: ${step3.result || null}
    short_circuit: ${step4.result || null}

  check_items:
    - voltage_stability      # 电压稳定性
    - thermal_stability      # 热稳定性
    - transient_stability    # 暂态稳定性（comprehensive）
    - frequency_stability    # 频率稳定性
    - protection_coordination # 保护配合

  standards:
    - regulation: "DL/T 755"    # 电力系统安全稳定导则
    - regulation: "GB/T 33599"  # 电网运行风险预警规程

timeout: 30000

expected_output:
  overall_safe: boolean
  safety_score: number  # 0-100

  check_results:
    voltage_stability:
      passed: boolean
      margin_percent: number
      critical_buses: array<string>
      recommendation: string

    thermal_stability:
      passed: boolean
      margin_percent: number
      critical_branches: array<string>
      recommendation: string

    transient_stability:
      passed: boolean
      critical_clearing_time: number
      stability_margin: number
      recommendation: string

    frequency_stability:
      passed: boolean
      frequency_deviation: number
      recommendation: string

    protection_coordination:
      passed: boolean
      issues: array<ProtectionIssue>
      recommendation: string

  warnings:
    - category: string
      severity: string
      message: string
      affected_equipment: array<string>

  compliance:
    - regulation: string
      compliant: boolean
      violations: array<string>
```
</step>

---

### Step 6: 风险综合评估 (HYPOTHESIS)

<step id="6" phase="HYPOTHESIS">
**目的**: 综合评估风险等级，生成缓解措施建议

**工具调用**:
```yaml
tool: assess_risk
params:
  operation: ${target}
  analysis_results:
    power_flow: ${step2.result}
    contingency: ${step3.result || null}
    short_circuit: ${step4.result || null}
    safety_check: ${step5.result}

  risk_model:
    method: "weighted_scoring"
    weights:
      voltage_risk: 0.25
      thermal_risk: 0.25
      stability_risk: 0.20
      n1_risk: 0.20
      protection_risk: 0.10

timeout: 15000

expected_output:
  risk_level: enum["low", "medium", "high", "critical"]
  risk_score: number  # 0-100, 越低越安全
  confidence: number  # 评估置信度

  risk_factors:
    - factor_id: string
      category: enum["overload", "voltage", "stability", "protection", "n1"]
      factor: string
      level: enum["high", "medium", "low"]
      description: string
      affected_equipment: array<string>
      probability: number
      impact: number
      risk_value: number  # probability * impact

  mitigation_measures:
    - measure_id: string
      measure: string
      target_risk_factor: string
      effect: string
      feasibility: enum["high", "medium", "low"]
      implementation_time: string
      cost_level: enum["low", "medium", "high"]
      expected_risk_reduction: number

  approval_requirement:
    required: boolean
    level: enum["auto", "operator", "dispatcher", "chief_dispatcher"]
    reason: string

  assessment_summary:
    key_findings: array<string>
    major_concerns: array<string>
    overall_recommendation: string
```

**风险评分模型**:
```yaml
risk_scoring:
  voltage_risk:
    excellent: {range: [0.97, 1.03], score: 0}
    good: {range: [0.95, 1.05], score: 20}
    acceptable: {range: [0.93, 1.07], score: 50}
    marginal: {range: [0.90, 1.10], score: 80}
    unacceptable: {outside: [0.90, 1.10], score: 100}

  thermal_risk:
    excellent: {max_loading: 60, score: 0}
    good: {max_loading: 75, score: 20}
    acceptable: {max_loading: 85, score: 50}
    marginal: {max_loading: 95, score: 80}
    unacceptable: {max_loading: 100+, score: 100}

  n1_risk:
    excellent: {pass_rate: 1.00, score: 0}
    good: {pass_rate: 0.98, score: 20}
    acceptable: {pass_rate: 0.95, score: 50}
    marginal: {pass_rate: 0.90, score: 80}
    unacceptable: {pass_rate: 0.90-, score: 100}
```
</step>

---

### Step 7: 生成评估报告 (REVIEW)

<step id="7" phase="REVIEW">
**目的**: 生成可视化评估报告卡片

**输出生成**:
```yaml
output_cards:
  primary: RiskAssessmentCard
  secondary:
    - condition: has_power_flow_details
      card: DataDisplayCard
      content: 潮流计算详情
    - condition: has_topology_impact
      card: TopologyViewCard
      content: 影响范围可视化
    - condition: has_n1_details
      card: DataDisplayCard
      content: N-1分析详情

summary_template: |
  ## 风险评估结果

  **评估对象**: ${target.description}
  **评估时间**: ${current_time}
  **评估深度**: ${detail_level}

  ### 综合评估
  - **风险等级**: ${risk_level}
  - **风险评分**: ${risk_score}/100
  - **评估置信度**: ${confidence}%

  ### 主要发现
  ${key_findings}

  ### 风险因素
  ${risk_factors_summary}

  ### 缓解建议
  ${mitigation_summary}

  ### 审批要求
  ${approval_requirement}

next_actions:
  low_risk:
    - {action: "proceed", label: "继续执行", primary: true}
    - {action: "view_details", label: "查看详情"}

  medium_risk:
    - {action: "apply_mitigation", label: "应用缓解措施", primary: true}
    - {action: "proceed_with_caution", label: "谨慎继续"}
    - {action: "view_details", label: "查看详情"}

  high_risk:
    - {action: "request_approval", label: "申请审批", primary: true}
    - {action: "modify_plan", label: "修改方案"}
    - {action: "view_details", label: "查看详情"}

  critical_risk:
    - {action: "abort", label: "终止操作", primary: true}
    - {action: "escalate", label: "上报处理"}
    - {action: "request_expert", label: "请求专家支持"}
```
</step>

---

## 输出卡片Schema

<output_cards>
### 主卡片: RiskAssessmentCard

```yaml
RiskAssessmentCard:
  card_type: risk_assessment
  card_id: uuid
  title: 风险评估报告

  content:
    # 基本信息
    assessment_id: string
    assessment_type: enum[operation, plan, scenario]
    assessed_at: datetime

    # 综合评估
    overall_risk: enum[low, medium, high, critical]
    risk_score: number  # 0-100
    confidence: number  # 评估置信度

    # 评估目标摘要
    target_summary:
      equipment_name: string
      operation_type: string
      scheduled_time: datetime

    # 风险因素
    risk_factors:
      - factor_id: string
        factor: string
        category: enum[overload, voltage, stability, protection]
        level: enum[high, medium, low]
        description: string
        affected_equipment: array<string>
        probability: number
        impact: number

    # 潮流计算结果
    power_flow_result:
      converged: boolean
      iterations: number
      max_load_rate: number
      max_load_equipment: string
      min_voltage: number
      min_voltage_bus: string
      voltage_violations: array<VoltageViolation>
      thermal_violations: array<ThermalViolation>
      loss_mw: number

    # N-1分析结果
    contingency_result:
      analyzed_count: number
      n1_pass: boolean
      pass_rate: number
      critical_contingencies:
        - contingency_id: string
          description: string
          violation_type: string
          severity: string

    # 缓解措施
    mitigation_measures:
      - measure_id: string
        measure: string
        effect: string
        feasibility: enum[high, medium, low]
        cost: string
        implementation_time: string

    # 审批要求
    approval_required: boolean
    approval_level: enum[auto, operator, dispatcher, chief_dispatcher]
    approval_reason: string

  # 可用操作
  actions:
    - label: "申请审批"
      action: request_approval
      visible: approval_required
      primary: true
    - label: "查看详情"
      action: view_details
    - label: "调整方案"
      action: modify_plan
      visible: risk_score > 50
    - label: "应用缓解措施"
      action: apply_mitigation
      visible: mitigation_measures.length > 0
    - label: "导出报告"
      action: export_report
    - label: "重新评估"
      action: reassess

  # 展开详情
  expandable: true
  expand_sections:
    - id: power_flow_details
      title: 潮流计算详情
    - id: n1_details
      title: N-1分析详情
    - id: risk_factors_details
      title: 风险因素详情

  # 元数据
  metadata:
    triggered_by: string
    detail_level: enum[quick, standard, comprehensive]
    calculation_time_ms: number
    data_timestamp: datetime
```

### 风险等级视觉指示

```yaml
risk_level_display:
  low:
    color: "#22c55e"  # 绿色
    icon: "check-circle"
    badge: "低风险"
    description: "可安全执行"

  medium:
    color: "#eab308"  # 黄色
    icon: "alert-triangle"
    badge: "中风险"
    description: "建议采取缓解措施"

  high:
    color: "#f97316"  # 橙色
    icon: "alert-circle"
    badge: "高风险"
    description: "需审批后执行"

  critical:
    color: "#ef4444"  # 红色
    icon: "x-circle"
    badge: "临界风险"
    description: "建议重新制定方案"
```
</output_cards>

---

## 风险等级判定标准

<risk_classification>
```
┌─────────────────────────────────────────────────────────────────────────┐
│                         风险等级判定矩阵                                │
├─────────┬────────────────────────────────────────────┬─────────────────┤
│  等级   │                  判定条件                   │    审批要求     │
├─────────┼────────────────────────────────────────────┼─────────────────┤
│   LOW   │ ・潮流收敛，无越限                          │    自动通过     │
│  (低)   │ ・N-1通过率 = 100%                         │                 │
│         │ ・所有安全校核通过                          │                 │
│         │ ・风险评分 < 30                             │                 │
├─────────┼────────────────────────────────────────────┼─────────────────┤
│ MEDIUM  │ ・潮流收敛，轻微越限（<5%）                 │   值班负责人    │
│  (中)   │ ・N-1通过率 ≥ 95%                          │                 │
│         │ ・安全校核基本通过                          │                 │
│         │ ・风险评分 30-60                            │                 │
├─────────┼────────────────────────────────────────────┼─────────────────┤
│  HIGH   │ ・存在明显越限（5-10%）                     │    调度员      │
│  (高)   │ ・N-1通过率 90-95%                         │                 │
│         │ ・存在安全校核警告                          │                 │
│         │ ・风险评分 60-80                            │                 │
├─────────┼────────────────────────────────────────────┼─────────────────┤
│CRITICAL │ ・严重越限（>10%）或不收敛                  │    调度长      │
│ (临界)  │ ・N-1通过率 < 90%                          │                 │
│         │ ・存在安全校核失败                          │                 │
│         │ ・风险评分 > 80                             │                 │
└─────────┴────────────────────────────────────────────┴─────────────────┘
```

### 详细判定规则

```yaml
risk_determination_rules:
  # 优先级从高到低
  critical_conditions:  # 任一条件满足即为临界风险
    - power_flow_not_converged: true
    - voltage_violation_percent: "> 10%"
    - thermal_violation_percent: "> 10%"
    - n1_pass_rate: "< 0.90"
    - transient_stability_failed: true
    - any_safety_check_failed: true
    - risk_score: "> 80"

  high_conditions:  # 任一条件满足即为高风险
    - voltage_violation_percent: "5% ~ 10%"
    - thermal_violation_percent: "5% ~ 10%"
    - n1_pass_rate: "0.90 ~ 0.95"
    - safety_check_warnings: "> 2"
    - risk_score: "60 ~ 80"

  medium_conditions:  # 任一条件满足即为中风险
    - voltage_violation_percent: "< 5%"
    - thermal_violation_percent: "< 5%"
    - n1_pass_rate: "0.95 ~ 1.00"
    - safety_check_warnings: "1 ~ 2"
    - risk_score: "30 ~ 60"

  low_conditions:  # 所有条件满足才为低风险
    - power_flow_converged: true
    - no_violations: true
    - n1_pass_rate: "= 1.00"
    - all_safety_checks_passed: true
    - risk_score: "< 30"
```
</risk_classification>

---

## 后续动作建议

<action_recommendations>
```yaml
risk_based_actions:
  low:
    recommendation: "可直接执行"
    actions:
      - label: "确认执行"
        action: proceed
        primary: true
      - label: "记录备案"
        action: log_assessment
    auto_proceed: true

  medium:
    recommendation: "建议采取缓解措施后执行"
    actions:
      - label: "应用缓解措施"
        action: apply_mitigation
        primary: true
      - label: "接受风险继续"
        action: proceed_with_risk
        requires_confirmation: true
      - label: "调整方案"
        action: modify_plan
    auto_proceed: false

  high:
    recommendation: "必须审批后执行"
    actions:
      - label: "提交审批"
        action: request_approval
        primary: true
      - label: "调整方案"
        action: modify_plan
      - label: "请求专家支持"
        action: request_expert
    auto_proceed: false
    requires_approval: true

  critical:
    recommendation: "强烈建议重新制定方案"
    actions:
      - label: "终止当前方案"
        action: abort
        primary: true
        style: danger
      - label: "重新规划"
        action: replan
      - label: "上报处理"
        action: escalate
      - label: "紧急审批"
        action: emergency_approval
        requires_justification: true
    auto_proceed: false
    block_execution: true
```
</action_recommendations>

---

## 异常处理策略

<exception_handling>
### 潮流不收敛

```yaml
exception: power_flow_not_converged
severity: critical
diagnostic_steps:
  1. 检查网络连通性:
     tool: check_network_connectivity
     action: 识别孤岛

  2. 检查发电负荷平衡:
     tool: check_generation_load_balance
     action: 识别有功/无功不平衡

  3. 检查数据质量:
     tool: validate_input_data
     action: 识别异常数据点

recovery_actions:
  - action: 调整计算参数
    params:
      max_iterations: 200
      convergence_threshold: 0.001
      use_flat_start: true

  - action: 使用直流潮流近似
    condition: AC潮流失败
    note: 结果精度降低

  - action: 简化网络模型
    condition: 仍然失败
    method: 等值替代远端网络

user_notification:
  message: |
    潮流计算不收敛，可能原因：
    1. 网络存在孤岛
    2. 发电与负荷严重不平衡
    3. 数据存在异常

    建议：请确认数据后重新评估，或联系调度员协助分析。

  actions:
    - label: "查看详情"
      action: view_convergence_details
    - label: "人工判断"
      action: manual_assessment
    - label: "重新评估"
      action: reassess
```

### N-1计算超时

```yaml
exception: n1_analysis_timeout
severity: medium
timeout_threshold: 120000  # 2分钟

recovery_actions:
  - action: 减少故障集规模
    method: |
      1. 筛选关键故障（负载率>70%的支路）
      2. 限制最大故障数为50
      3. 并行计算优化

  - action: 返回部分结果
    content:
      completed_count: number
      pending_count: number
      partial_pass_rate: number
      note: "基于已完成分析的初步结果"

  - action: 建议后续补充
    note: "完整N-1分析可在后台继续运行"

user_notification:
  message: |
    N-1分析未能在规定时间内完成。
    已完成: {completed_count} / {total_count}
    初步通过率: {partial_pass_rate}%

    结果仅供参考，建议在时间允许时进行完整分析。
```

### 数据缺失

```yaml
exception: data_missing
severity: varies  # 根据缺失数据类型

handling_by_type:
  realtime_data_missing:
    severity: high
    actions:
      - 使用最近有效数据（标注时间）
      - 降低评估置信度
      - 建议确认数据后重新评估

  topology_data_missing:
    severity: critical
    actions:
      - 使用简化拓扑模型
      - 限制分析范围
      - 警告结果可能不准确

  protection_data_missing:
    severity: medium
    actions:
      - 跳过保护配合校核
      - 标注该项未校核
      - 建议人工复核保护配置

data_age_policy:
  acceptable: "< 5 minutes"
  warning: "5-15 minutes"
  stale: "> 15 minutes"

  stale_data_handling:
    - 明确标注数据时间
    - 降低置信度10%
    - 建议刷新数据重新评估
```
</exception_handling>

---

## 评估深度配置

<assessment_depth>
```yaml
depth_configurations:
  quick:
    name: 快速评估
    timeout: 30000
    description: 仅基础潮流计算，快速给出初步结论

    enabled_steps:
      - step1_realtime_data: true
      - step1_topology: true
      - step1_protection: false
      - step2_power_flow: true
      - step3_n1_analysis: false
      - step4_short_circuit: false
      - step5_safety_check: basic
      - step6_risk_assess: simplified

    use_cases:
      - 初步可行性判断
      - 低风险操作快速确认
      - 批量操作筛选

  standard:
    name: 标准评估
    timeout: 120000
    description: 完整潮流计算和N-1分析

    enabled_steps:
      - step1_realtime_data: true
      - step1_topology: true
      - step1_protection: false
      - step2_power_flow: true
      - step3_n1_analysis: true
      - step4_short_circuit: false
      - step5_safety_check: standard
      - step6_risk_assess: full

    n1_config:
      max_contingencies: 100
      selection_mode: auto_select

    use_cases:
      - 常规操作评估
      - 计划审核
      - 操作票生成前校验

  comprehensive:
    name: 全面评估
    timeout: 300000
    description: 包含稳定性分析和短路计算的全面评估

    enabled_steps:
      - step1_realtime_data: true
      - step1_topology: true
      - step1_protection: true
      - step2_power_flow: true
      - step3_n1_analysis: true
      - step4_short_circuit: true
      - step5_safety_check: comprehensive
      - step6_risk_assess: full

    n1_config:
      max_contingencies: 500
      selection_mode: full
      include_transient: true

    use_cases:
      - 重大操作评估
      - 故障处置方案评估
      - 系统规划校验
      - 特殊运行方式分析
```
</assessment_depth>

---

## 质量检查清单

<quality_checklist>
```yaml
pre_execution_checks:
  - id: input_validation
    check: 输入参数完整性和有效性
    required: true

  - id: data_freshness
    check: 实时数据时效性（<5分钟）
    required: true

  - id: topology_consistency
    check: 拓扑数据一致性
    required: true

execution_checks:
  - id: power_flow_convergence
    check: 潮流计算收敛
    critical: true

  - id: all_equipment_covered
    check: 所有相关设备已纳入分析
    required: true

  - id: n1_completeness
    check: N-1分析覆盖关键故障
    required: standard/comprehensive

output_checks:
  - id: risk_factors_identified
    check: 风险因素已识别并量化
    required: true

  - id: mitigation_provided
    check: 提供可行缓解措施（中高风险）
    required: risk_level >= medium

  - id: approval_level_correct
    check: 审批级别与风险等级匹配
    required: true

  - id: output_card_complete
    check: 输出卡片字段完整
    required: true
```
</quality_checklist>

---

## Few-Shot示例

<examples>
### 示例1: 线路检修风险评估

**输入**:
```json
{
  "assessment_type": "operation",
  "target": {
    "equipment_id": "LINE-220-001",
    "operation_type": "maintenance",
    "scheduled_time": "2024-01-15T08:00:00Z",
    "duration": 480
  },
  "detail_level": "standard"
}
```

**执行过程**:
```
Step 1: 获取LINE-220-001及关联设备实时数据
        获取拓扑结构，识别影响范围

Step 2: 潮流计算 - 模拟线路停运后的潮流分布
        结果：收敛，最大负载率85%，无电压越限

Step 3: N-1分析 - 分析100个关键故障场景
        结果：通过率96%，4个场景存在轻微过载

Step 5: 安全校核 - 电压稳定性、热稳定性检查
        结果：通过，裕度充足

Step 6: 风险评估 - 综合评分
        结果：风险等级MEDIUM，评分45
```

**输出**:
```json
{
  "card_type": "risk_assessment",
  "content": {
    "overall_risk": "medium",
    "risk_score": 45,
    "confidence": 0.92,
    "risk_factors": [
      {
        "factor": "N-1存在轻微过载风险",
        "level": "medium",
        "description": "当LINE-220-002故障时，LINE-220-003负载率将达95%",
        "affected_equipment": ["LINE-220-003"]
      }
    ],
    "power_flow_result": {
      "converged": true,
      "max_load_rate": 0.85,
      "voltage_violations": [],
      "thermal_violations": []
    },
    "contingency_result": {
      "n1_pass": false,
      "pass_rate": 0.96,
      "critical_contingencies": [
        {"description": "LINE-220-002故障", "violation": "轻微过载"}
      ]
    },
    "mitigation_measures": [
      {
        "measure": "检修期间降低区域负荷5%",
        "effect": "消除N-1过载风险",
        "feasibility": "high"
      }
    ],
    "approval_required": true,
    "approval_level": "dispatcher"
  },
  "actions": [
    {"label": "申请审批", "action": "request_approval"},
    {"label": "应用缓解措施", "action": "apply_mitigation"},
    {"label": "查看详情", "action": "view_details"}
  ]
}
```

### 示例2: 紧急操作快速评估

**输入**:
```json
{
  "assessment_type": "operation",
  "target": {
    "equipment_id": "CB-110-023",
    "operation_type": "switch_off"
  },
  "detail_level": "quick",
  "context": {
    "triggered_by": "fault_disposal",
    "priority": "urgent"
  }
}
```

**执行过程**:
```
Step 1: 快速获取CB-110-023状态和简化拓扑

Step 2: 快速潮流计算
        结果：收敛，无越限

Step 5: 基础安全校核
        结果：通过

Step 6: 简化风险评估
        结果：风险等级LOW，评分15
```

**输出**:
```json
{
  "card_type": "risk_assessment",
  "content": {
    "overall_risk": "low",
    "risk_score": 15,
    "confidence": 0.85,
    "assessment_summary": "快速评估通过，可执行操作",
    "power_flow_result": {
      "converged": true,
      "max_load_rate": 0.65,
      "voltage_violations": [],
      "thermal_violations": []
    },
    "approval_required": false,
    "approval_level": "auto"
  },
  "actions": [
    {"label": "确认执行", "action": "proceed", "primary": true},
    {"label": "详细评估", "action": "detailed_assessment"}
  ]
}
```
</examples>

---

## 评估深度对比

<depth_comparison>
| 特性 | quick | standard | comprehensive |
|------|-------|----------|---------------|
| 预计耗时 | <30s | <120s | <300s |
| 潮流计算 | ✓ | ✓ | ✓ |
| N-1分析 | ✗ | ✓ (100个) | ✓ (500个) |
| 短路计算 | ✗ | ✗ | ✓ |
| 暂态稳定 | ✗ | ✗ | ✓ |
| 保护配合 | ✗ | 基础 | 完整 |
| 适用场景 | 快速筛选 | 常规操作 | 重大决策 |
| 置信度 | 75-85% | 85-95% | 95%+ |
</depth_comparison>
