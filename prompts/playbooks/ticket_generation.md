# 票据生成Playbook

<playbook_identity>
```
╔══════════════════════════════════════════════════════════════════════╗
║                       操作票据生成流程 Playbook                         ║
╠══════════════════════════════════════════════════════════════════════╣
║  Playbook ID  │ ticket_generation                                    ║
║  名称         │ 操作票据生成流程                                       ║
║  适用模块     │ ISDP/ticket-gen                                       ║
║  风险级别     │ MEDIUM ⚠️                                             ║
║  版本         │ v2.0                                                  ║
╚══════════════════════════════════════════════════════════════════════╝
```
</playbook_identity>

## 触发条件

<triggers>
| 触发类型 | 条件描述 | 优先级 |
|---------|---------|-------|
| 用户触发 | 用户请求生成票据 | P1 |
| 联动触发 | 处置方案执行前需票据 | P0 |
| 快捷入口 | 点击"生成操作票"/"生成工作票" | P1 |
| 计划触发 | 计划任务需要票据 | P2 |
| 审批触发 | 审批流程要求票据 | P1 |
</triggers>

## 输入参数Schema

<input_schema>
```yaml
ticket_input:
  type: object
  required: [ticket_type, equipment_id]
  properties:
    ticket_type:
      type: string
      enum: [operation, switching, work]
      description: |
        票据类型:
        - operation: 操作票（单一设备状态变更）
        - switching: 倒闸票（多开关操作序列）
        - work: 工作票（检修、试验等工作）

    equipment_id:
      type: string
      description: "主要设备ID"

    operation_type:
      type: string
      description: "操作类型"
      examples:
        - "断路器分闸"
        - "隔离开关合闸"
        - "接地刀闸操作"
        - "保护投退"

    work_content:
      type: string
      description: "工作内容（工作票必填）"

    context:
      type: object
      properties:
        plan_id:
          type: string
          description: "关联计划ID"
        fault_id:
          type: string
          description: "关联故障ID"
        disposal_plan_id:
          type: string
          description: "关联处置方案ID"

    constraints:
      type: object
      properties:
        must_include_steps:
          type: array
          description: "必须包含的步骤"
        forbidden_operations:
          type: array
          description: "禁止的操作"
        time_window:
          type: object
          description: "操作时间窗口"

    personnel:
      type: object
      properties:
        operator:
          type: string
          description: "操作人"
        supervisor:
          type: string
          description: "监护人"
        work_leader:
          type: string
          description: "工作负责人（工作票）"
```
</input_schema>

## 票据类型详解

<ticket_types>

### 操作票 (operation)
```yaml
operation_ticket:
  scope: "单一设备的状态变更操作"
  content:
    - 操作步骤序列
    - 安全措施
    - 监护要求
    - 恢复步骤（可选）
  approval: "值班负责人"
  validity: "当班有效"
  examples:
    - "110kV开关分闸操作"
    - "保护装置投入/退出"
    - "电压互感器二次回路操作"
```

### 倒闸票 (switching)
```yaml
switching_ticket:
  scope: "涉及多个开关的操作序列"
  content:
    - 倒闸操作顺序
    - 操作条件检查
    - 安全联锁要求
    - 恢复步骤
  approval: "调度员"
  validity: "指定时间段"
  examples:
    - "母线倒闸操作"
    - "线路带电作业的倒闸"
    - "变压器停送电"
```

### 工作票 (work)
```yaml
work_ticket:
  scope: "检修、试验等工作"
  content:
    - 工作范围
    - 安全措施（组织+技术）
    - 工作人员
    - 工作时间
    - 危险点分析
  approval: "工作负责人 + 运维负责人"
  validity: "工作期间"
  types:
    - "第一种工作票（高压设备）"
    - "第二种工作票（一般工作）"
```

</ticket_types>

## 执行流程图

<flow_diagram>
```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                           票据生成执行流程                                      ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                               ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 1: 信息采集 (DATA_FETCH)                    │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 1: 设备信息] ──▶ [Step 2: 规程检索] ──▶ [Step 3: 案例检索]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    equipment_info          regulations            similar_cases         │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 2: 票据生成 (DISPOSAL)                      │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 4: 生成草稿] ──▶ [Step 5: 五防校核] ──▶ [Step 6: 风险评估]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    ticket_draft          safety_check_result      risk_assessment       │  ║
║  │                                                                         │  ║
║  │   ┌──────────────────────────────────────────────────────────────┐      │  ║
║  │   │  五防校核: passed ? ──▶ 继续 : 标注问题并警告                  │      │  ║
║  │   └──────────────────────────────────────────────────────────────┘      │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 3: 确认审批 (CONFIRMATION)                  │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 7: 用户确认] ──▶ [Step 8: 提交审批] ──▶ [END]                   │  ║
║  │          │                      │                                       │  ║
║  │          ▼                      ▼                                       │  ║
║  │   TicketDraftCard         approval_result                               │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```
</flow_diagram>

## 执行步骤详解

<execution_steps>

### PHASE 1: 信息采集 (DATA_FETCH)

---

#### Step 1: 设备信息查询
**目的**: 获取设备详细信息和拓扑关系

**工具调用**:
```yaml
tool: query_topology
params:
  equipment_id: "${input.equipment_id}"
  depth: 2
  include:
    - equipment_info
    - connected_devices
    - protection_devices
    - safety_interlocks
    - operation_history
timeout: 15s
retry: 2
```

**预期输出**:
```yaml
output:
  equipment:
    id: string
    name: string
    type: string
    voltage_level: string
    location: string
    status: string
    manufacturer: string
    commission_date: datetime
  connected_devices:
    upstream: array
    downstream: array
    parallel: array
  protection_devices:
    - device_id: string
      type: string
      settings: object
  safety_interlocks:
    - interlock_id: string
      type: string
      condition: string
  recent_operations:
    - operation_id: string
      type: string
      time: datetime
      result: string
```

---

#### Step 2: 规程检索
**目的**: 检索相关操作规程和技术标准

**工具调用**:
```yaml
tool: search_regulations
params:
  keywords:
    - "${input.operation_type}"
    - "${step1.equipment.type}"
    - "${step1.equipment.voltage_level}"
  regulation_types:
    - operation_procedure
    - safety_regulation
    - technical_standard
  equipment_type: "${step1.equipment.type}"
timeout: 20s
retry: 1
```

**预期输出**:
```yaml
output:
  regulations:
    - regulation_id: string
      title: string
      type: string
      version: string
      relevant_sections:
        - section_id: string
          title: string
          content: string
          requirements: array
      key_points:
        - point: string
          mandatory: boolean
  safety_requirements:
    - requirement: string
      source: string
      mandatory: boolean
  standard_procedures:
    - procedure_id: string
      steps: array
```

---

#### Step 3: 案例检索
**目的**: 查找历史类似操作案例

**工具调用**:
```yaml
tool: search_cases
params:
  equipment_type: "${step1.equipment.type}"
  operation_type: "${input.operation_type}"
  voltage_level: "${step1.equipment.voltage_level}"
  top_k: 5
  include_success: true
  include_failures: true  # 包含失败案例以避免
timeout: 20s
retry: 1
```

**预期输出**:
```yaml
output:
  similar_cases:
    - case_id: string
      similarity: float
      operation_type: string
      equipment: string
      date: datetime
      result: string  # success|partial|failed
      key_steps: array
      lessons_learned: array
  best_practices:
    - practice: string
      source: string
  common_issues:
    - issue: string
      prevention: string
```

---

### PHASE 2: 票据生成 (DISPOSAL)

---

#### Step 4: 生成票据草稿
**目的**: 根据收集的信息生成票据草稿

**工具调用** (根据票据类型选择):

**操作票**:
```yaml
tool: generate_operation_ticket
params:
  equipment_id: "${input.equipment_id}"
  operation_type: "${input.operation_type}"
  equipment_info: "${step1.equipment}"
  regulations: "${step2.regulations}"
  reference_cases: "${step3.similar_cases}"
  personnel: "${input.personnel}"
  constraints: "${input.constraints}"
timeout: 30s
```

**倒闸票**:
```yaml
tool: generate_switching_ticket
params:
  equipment_id: "${input.equipment_id}"
  switching_sequence: "auto_generate"
  equipment_info: "${step1}"
  topology: "${step1.connected_devices}"
  regulations: "${step2.regulations}"
  reference_cases: "${step3.similar_cases}"
  constraints: "${input.constraints}"
timeout: 45s
```

**工作票**:
```yaml
tool: generate_work_ticket
params:
  work_content: "${input.work_content}"
  location: "${step1.equipment.location}"
  equipment_info: "${step1}"
  regulations: "${step2.regulations}"
  personnel: "${input.personnel}"
  time_window: "${input.constraints.time_window}"
timeout: 30s
```

**预期输出**:
```yaml
output:
  ticket_draft:
    ticket_number: string
    ticket_type: string
    version: string
    equipment:
      id: string
      name: string
      location: string
    operations:
      - step: integer
        action: string
        equipment: string
        precondition: string
        safety_note: string
        verification: string
    safety_measures:
      - measure: string
        category: string  # organizational|technical
        mandatory: boolean
    personnel:
      operator: string
      supervisor: string
      work_leader: string  # 工作票
    time:
      planned_start: datetime
      planned_end: datetime
    notes: array
    warnings: array
```

---

#### Step 5: 五防校核
**目的**: 执行五防闭锁校核

**工具调用**:
```yaml
tool: check_five_prevention
params:
  ticket: "${step4.ticket_draft}"
  operations: "${step4.ticket_draft.operations}"
  equipment: "${step1.equipment}"
  topology: "${step1.connected_devices}"
timeout: 20s
```

**五防校核项目**:
```yaml
five_prevention_checks:
  - name: "防止误分、误合断路器"
    check_id: "FP01"
    description: "验证断路器操作条件"

  - name: "防止带负荷分、合隔离开关"
    check_id: "FP02"
    description: "验证负荷状态"

  - name: "防止带电挂（合）接地线（接地开关）"
    check_id: "FP03"
    description: "验证带电状态"

  - name: "防止带接地线（接地开关）合断路器（隔离开关）"
    check_id: "FP04"
    description: "验证接地状态"

  - name: "防止误入带电间隔"
    check_id: "FP05"
    description: "验证进入条件"
```

**预期输出**:
```yaml
output:
  safety_check_result:
    passed: boolean
    checks:
      - check_id: string
        name: string
        result: string  # passed|warning|failed
        details: string
        recommendations: array
    warnings: array
    blockers: array
    overall_safety_level: string  # safe|conditional|unsafe
```

**校核失败处理**:
```python
if not safety_check_result.passed:
    # 标注问题步骤
    for check in safety_check_result.checks:
        if check.result == "failed":
            ticket_draft.operations[check.step].warning = check.details

    # 生成警告信息
    warning_message = "五防校核未通过，请检查以下问题："
    for blocker in safety_check_result.blockers:
        warning_message += f"\n- {blocker}"

    # 请求人工确认
    require_confirmation = True
```

---

#### Step 6: 风险评估
**目的**: 评估操作风险

**工具调用**:
```yaml
tool: assess_risk
params:
  operation:
    equipment_id: "${input.equipment_id}"
    operation_type: "${input.operation_type}"
    steps: "${step4.ticket_draft.operations}"
  context:
    current_load: "fetch"
    weather: "fetch"
    related_work: "fetch"
  include_mitigation: true
timeout: 20s
```

**预期输出**:
```yaml
output:
  risk_assessment:
    overall_risk_level: string  # low|medium|high|critical
    risk_score: float
    risk_factors:
      - factor: string
        level: string
        description: string
        mitigation: string
    operational_risks:
      - risk: string
        probability: string
        impact: string
    environmental_risks:
      - risk: string
        current_status: string
    approval_required: boolean
    approver_level: string
    mitigation_measures:
      - measure: string
        effectiveness: string
```

**输出卡片**: RiskAssessmentCard (如风险等级 >= medium)

---

### PHASE 3: 确认审批 (CONFIRMATION)

---

#### Step 7: 用户确认
**目的**: 用户审核票据内容

**确认流程**:
```yaml
confirmation:
  type: user_review
  display: TicketDraftCard
  review_items:
    - ticket_content: "票据内容审核"
    - safety_measures: "安全措施确认"
    - personnel: "人员信息确认"
    - time: "时间安排确认"

  options:
    - label: "确认无误"
      action: "approve"
      primary: true
    - label: "编辑修改"
      action: "edit"
    - label: "重新生成"
      action: "regenerate"
    - label: "取消"
      action: "cancel"

  timeout: 600s  # 10分钟
  on_timeout: "save_draft"
```

**输出卡片**: TicketDraftCard

---

#### Step 8: 提交审批
**目的**: 提交票据进入审批流程

**执行条件**: Step 7 用户确认通过

**工具调用**:
```yaml
tool: submit_ticket_approval
params:
  ticket: "${step4.ticket_draft}"
  risk_assessment: "${step6.risk_assessment}"
  safety_check: "${step5.safety_check_result}"
  submitter: "${current_user}"
  priority: "${determined_priority}"
timeout: 10s
```

**审批流程**:
```yaml
approval_workflow:
  operation_ticket:
    levels:
      - level: 1
        approver: "值班负责人"
        condition: "risk_level <= medium"
      - level: 2
        approver: "调度员"
        condition: "risk_level == high"

  switching_ticket:
    levels:
      - level: 1
        approver: "调度员"
        condition: "always"
      - level: 2
        approver: "调度长"
        condition: "risk_level == critical"

  work_ticket:
    levels:
      - level: 1
        approver: "工作负责人"
        condition: "always"
      - level: 2
        approver: "运维负责人"
        condition: "always"
      - level: 3
        approver: "安全部门"
        condition: "work_type == high_risk"
```

**预期输出**:
```yaml
output:
  approval_result:
    ticket_id: string
    status: string  # submitted|pending|approved|rejected
    submitted_at: datetime
    approval_chain:
      - level: integer
        approver: string
        status: string
        expected_by: datetime
    next_step: string
```

</execution_steps>

## 输出卡片

<output_cards>

### 主卡片: TicketDraftCard
```json
{
  "card_type": "ticket_draft",
  "card_id": "UUID",
  "priority": 1,
  "content": {
    "ticket_number": "OP-20240115-001",
    "ticket_type": "operation",
    "ticket_type_name": "操作票",
    "status": "draft",
    "equipment": {
      "id": "CB-110kV-YG-01",
      "name": "110kV阳光线断路器",
      "location": "阳光变电站110kV配电室"
    },
    "operation_summary": "110kV阳光线断路器分闸操作",
    "operations": [
      {
        "step": 1,
        "action": "确认110kV阳光线保护装置在运行位",
        "equipment": "保护装置",
        "precondition": "无",
        "verification": "指示灯状态",
        "safety_note": "核对保护压板位置"
      },
      {
        "step": 2,
        "action": "在控制屏上分开110kV阳光线断路器",
        "equipment": "CB-110kV-YG-01",
        "precondition": "步骤1完成",
        "verification": "红灯熄灭，绿灯亮",
        "safety_note": "观察电流变化"
      },
      {
        "step": 3,
        "action": "检查断路器实际位置",
        "equipment": "CB-110kV-YG-01",
        "precondition": "步骤2完成",
        "verification": "机构指示'分'",
        "safety_note": "现场确认"
      }
    ],
    "safety_measures": [
      {
        "measure": "操作前确认相关保护在运行状态",
        "category": "technical",
        "mandatory": true
      },
      {
        "measure": "设置安全围栏和警示标志",
        "category": "organizational",
        "mandatory": true
      }
    ],
    "personnel": {
      "operator": "张三",
      "supervisor": "李四"
    },
    "time": {
      "planned_start": "2024-01-15T10:00:00+08:00",
      "planned_end": "2024-01-15T10:30:00+08:00",
      "estimated_duration": "30分钟"
    },
    "safety_check": {
      "passed": true,
      "checks_summary": "五防校核全部通过"
    },
    "risk_assessment": {
      "level": "low",
      "score": 25,
      "key_risks": []
    },
    "validators": [
      {
        "item": "操作序列",
        "status": "valid",
        "message": "操作序列符合规程"
      },
      {
        "item": "安全措施",
        "status": "valid",
        "message": "安全措施完整"
      }
    ],
    "warnings": [],
    "notes": [
      "本次操作为计划性操作",
      "请在操作前再次确认设备状态"
    ],
    "generated_at": "2024-01-15T09:30:00+08:00",
    "generated_by": "GridPilot AI"
  },
  "visualization": {
    "type": "ticket_form",
    "sections": ["header", "operations", "safety", "personnel"]
  },
  "actions": [
    {"label": "提交审批", "action": "submit_ticket", "icon": "send", "primary": true},
    {"label": "编辑票据", "action": "edit_ticket", "icon": "edit"},
    {"label": "下载PDF", "action": "download_pdf", "icon": "download"},
    {"label": "打印预览", "action": "print_preview", "icon": "print"}
  ]
}
```

### 附加卡片: RiskAssessmentCard
```json
{
  "card_type": "risk_assessment",
  "card_id": "UUID",
  "priority": 2,
  "content": {
    "assessment_id": "RISK-20240115-001",
    "target": "110kV阳光线断路器分闸操作",
    "overall_risk": "low",
    "score": 25,
    "risk_factors": [],
    "safety_checks": {
      "five_prevention": {
        "passed": true,
        "details": "全部通过"
      }
    },
    "approval_required": false,
    "approver_level": "值班负责人"
  },
  "actions": [
    {"label": "查看详情", "action": "view_details"},
    {"label": "重新评估", "action": "reassess"}
  ]
}
```

</output_cards>

## 后续动作建议

<follow_up_actions>
| 优先级 | 动作 | 触发条件 | 描述 |
|-------|------|---------|------|
| P0 | 提交审批 | 票据确认完成 | 进入审批流程 |
| P1 | 打印票据 | 审批通过 | 打印纸质票据 |
| P1 | 关联任务 | 有关联计划 | 关联到执行任务 |
| P2 | 存档备查 | 执行完成 | 归档票据记录 |
</follow_up_actions>

## 异常处理策略

<exception_handling>

### 规程缺失
```yaml
condition: regulations.length == 0
actions:
  - 提示缺少相关规程
  - 使用通用操作模板
  - 标注需人工补充的条款
  - 建议联系技术部门
ui_hint: "显示规程缺失警告"
fallback: "use_generic_template"
```

### 五防校核失败
```yaml
condition: safety_check.passed == false
actions:
  - 高亮显示问题步骤
  - 详细说明校核失败原因
  - 提供修改建议
  - 要求人工确认后继续
ui_hint: "显示五防校核警告，需人工确认"
blocking: true
```

### 校验失败
```yaml
condition: validation.failed
actions:
  - 列出校验失败项
  - 提供修改建议
  - 支持逐项修正
  - 修正后自动重新校验
ui_hint: "显示校验失败项和修改建议"
```

### 设备信息不完整
```yaml
condition: equipment_info.incomplete
actions:
  - 标注缺失字段
  - 提供默认值建议
  - 引导用户补充
  - 使用部分信息继续
ui_hint: "显示信息补充表单"
```

### 案例检索为空
```yaml
condition: similar_cases.length == 0
actions:
  - 提示无历史案例
  - 使用规程标准流程
  - 建议更谨慎操作
  - 标注为首次操作
ui_hint: "提示无参考案例"
```

</exception_handling>

## 质量检查清单

<quality_checklist>
### 信息完整性
- [ ] 设备信息完整
- [ ] 规程检索成功
- [ ] 案例参考有效

### 票据内容
- [ ] 操作步骤完整
- [ ] 安全措施齐全
- [ ] 人员信息正确
- [ ] 时间安排合理

### 安全校核
- [ ] 五防校核通过
- [ ] 风险评估完成
- [ ] 无遗漏风险点

### 格式规范
- [ ] 符合票据格式
- [ ] 编号规范
- [ ] 可追溯性
</quality_checklist>

---
*Playbook Version: 2.0 | Last Updated: 2024-01*
