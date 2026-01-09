# 票据生成Playbook

## 基本信息
- **Playbook ID**: ticket_generation
- **名称**: 操作票据生成流程
- **适用模块**: ISDP/ticket-gen
- **风险级别**: medium

## 触发条件
- 用户请求生成票据
- 处置方案执行前需票据
- 快捷按钮"生成操作票"/"生成工作票"

## 输入参数
```json
{
  "ticket_type": "operation|switching|work",
  "equipment_id": "设备ID",
  "operation_type": "操作类型",
  "work_content": "工作内容(工作票)",
  "context": {
    "plan_id": "关联计划ID",
    "fault_id": "关联故障ID"
  }
}
```

## 执行步骤

### Step 1: 设备信息查询 (DATA_FETCH)
**目的**: 获取设备详细信息

**工具调用**:
```json
{
  "tool": "query_topology",
  "params": {
    "equipment_id": "{equipment_id}",
    "depth": 1
  }
}
```

**预期输出**: 设备台账、关联设备、拓扑关系

---

### Step 2: 规程检索 (DATA_FETCH)
**目的**: 检索相关操作规程

**工具调用**:
```json
{
  "tool": "search_regulations",
  "params": {
    "keywords": ["{operation_type}", "{equipment_type}"],
    "equipment_type": "{step1.equipment_type}"
  }
}
```

**预期输出**: 相关规程条款

---

### Step 3: 案例检索 (HYPOTHESIS)
**目的**: 查找历史类似操作案例

**工具调用**:
```json
{
  "tool": "search_cases",
  "params": {
    "equipment_type": "{step1.equipment_type}",
    "operation_type": "{operation_type}",
    "top_k": 3
  }
}
```

**预期输出**: 历史案例参考

---

### Step 4: 票据生成 (DISPOSAL)
**目的**: 生成票据草稿

**工具调用** (根据ticket_type选择):

操作票:
```json
{
  "tool": "generate_operation_ticket",
  "params": {
    "equipment_id": "{equipment_id}",
    "operation_type": "{operation_type}",
    "equipment_info": "{step1}",
    "regulations": "{step2}",
    "reference_cases": "{step3}"
  }
}
```

倒闸票:
```json
{
  "tool": "generate_switching_ticket",
  "params": {
    "equipment_id": "{equipment_id}",
    "switching_sequence": "auto_generate",
    "equipment_info": "{step1}",
    "regulations": "{step2}"
  }
}
```

工作票:
```json
{
  "tool": "generate_work_ticket",
  "params": {
    "work_content": "{work_content}",
    "location": "{step1.location}",
    "equipment_info": "{step1}",
    "regulations": "{step2}"
  }
}
```

**预期输出**: 票据草稿

---

### Step 5: 票据校验 (VALIDATION)
**目的**: 校验票据完整性和合规性

**工具调用**:
```json
{
  "tool": "validate_ticket",
  "params": {
    "ticket": "{step4.ticket}",
    "regulations": "{step2}"
  }
}
```

**预期输出**: 校验结果、警告信息

---

### Step 6: 风险校核 (VALIDATION)
**目的**: 评估操作风险

**工具调用**:
```json
{
  "tool": "assess_risk",
  "params": {
    "operation": {
      "equipment_id": "{equipment_id}",
      "operation_type": "{operation_type}",
      "steps": "{step4.ticket.operations}"
    }
  }
}
```

**预期输出**: 风险评估结果

**需确认**: 是（如果风险等级为high）

---

### Step 7: 用户确认 (CONFIRMATION)
**目的**: 用户审核票据内容

**输出卡片**: TicketDraftCard

**等待**: 用户确认或修改

---

## 输出卡片

### 主卡片: TicketDraftCard
```json
{
  "card_type": "ticket_draft",
  "content": {
    "ticket_type": "{ticket_type}",
    "ticket_number": "自动生成",
    "equipment": "{equipment_name}",
    "operations": [],
    "validators": [],
    "warnings": [],
    "generated_at": "timestamp"
  },
  "actions": [
    {"label": "提交审批", "action": "submit_ticket"},
    {"label": "编辑票据", "action": "edit_ticket"},
    {"label": "下载PDF", "action": "download_pdf"}
  ]
}
```

### 附加卡片
- RiskAssessmentCard: 风险评估结果

## 后续动作建议
- 提交审批流程
- 打印票据
- 关联到任务

## 异常处理

### 规程缺失
1. 提示缺少相关规程
2. 使用通用操作模板
3. 标注需人工补充的条款

### 校验失败
1. 列出校验失败项
2. 提供修改建议
3. 支持逐项修正

### 设备信息不完整
1. 标注缺失字段
2. 提供默认值建议
3. 引导用户补充

## 票据类型说明

### 操作票 (operation)
- 适用: 单一设备的状态变更操作
- 内容: 操作步骤、安全措施、监护要求
- 审批: 值班负责人

### 倒闸票 (switching)
- 适用: 涉及多个开关的操作序列
- 内容: 倒闸操作顺序、操作条件、恢复步骤
- 审批: 调度员

### 工作票 (work)
- 适用: 检修、试验等工作
- 内容: 工作范围、安全措施、工作人员
- 审批: 工作负责人 + 运维负责人
