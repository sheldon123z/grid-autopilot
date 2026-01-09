# 故障诊断处置Playbook

## 基本信息
- **Playbook ID**: fault_diagnosis_disposal
- **名称**: 故障诊断与处置全流程
- **适用模块**: FCDS
- **风险级别**: high

## 触发条件
- 收到关键/重大告警
- 用户请求诊断故障
- 快捷按钮"故障诊断"

## 输入参数
```json
{
  "alarm_ids": ["触发告警ID列表"],
  "equipment_id": "可选-指定设备",
  "symptoms": ["可选-故障症状描述"],
  "urgency": "normal|urgent|critical"
}
```

## 执行步骤

### Step 1: 告警汇聚 (DATA_FETCH)
**目的**: 收集并聚类相关告警

**工具调用**:
```json
{
  "tool": "cluster_alarms",
  "params": {
    "alarm_ids": "{alarm_ids}",
    "time_window": "30m"
  }
}
```

**预期输出**: 告警聚类结果

---

### Step 2: 告警关联 (DATA_FETCH)
**目的**: 分析告警间的关联关系

**工具调用**:
```json
{
  "tool": "correlate_alarms",
  "params": {
    "alarm_ids": "{step1.all_alarm_ids}"
  }
}
```

**预期输出**: 告警关联图、根源告警

---

### Step 3: 故障诊断 (DIAGNOSIS)
**目的**: 诊断故障类型和原因

**工具调用**:
```json
{
  "tool": "diagnose_fault",
  "params": {
    "alarm_cluster": "{step1.cluster}",
    "correlations": "{step2.correlations}",
    "symptoms": "{symptoms}"
  }
}
```

**预期输出**: 故障类型、可能原因、置信度

---

### Step 4: 根因追溯 (DIAGNOSIS)
**目的**: 追溯故障根本原因

**工具调用**:
```json
{
  "tool": "trace_root_cause",
  "params": {
    "fault_id": "{step3.fault_id}"
  }
}
```

**预期输出**: 根因分析结果、证据链

---

### Step 5: 影响评估 (HYPOTHESIS)
**目的**: 评估故障影响范围和程度

**工具调用**:
```json
{
  "tool": "assess_impact",
  "params": {
    "fault_id": "{step3.fault_id}"
  }
}
```

**预期输出**:
- 受影响设备列表
- 负荷损失估算
- 影响用户数
- 预计持续时间

---

### Step 6: 方案生成 (DISPOSAL)
**目的**: 生成处置方案

**工具调用**:
```json
{
  "tool": "generate_plans",
  "params": {
    "diagnosis_result": "{step3}",
    "impact_assessment": "{step5}",
    "constraints": {
      "max_switching_ops": 10,
      "avoid_equipment": []
    }
  }
}
```

**预期输出**: 多个候选处置方案

---

### Step 7: 方案评估 (VALIDATION)
**目的**: 评估方案可行性和安全性

**工具调用序列**:
```json
[
  {
    "tool": "evaluate_plan",
    "params": {"plan_id": "{plan_ids[0]}"}
  },
  {
    "tool": "assess_safety",
    "params": {"plan_id": "{plan_ids[0]}"}
  }
]
```

**预期输出**: 方案评分、风险评估

**需确认**: 是（如果风险等级为high或critical）

---

### Step 8: 方案选择 (DISPOSAL)
**目的**: 选择最优方案

**工具调用**:
```json
{
  "tool": "select_best_plan",
  "params": {
    "plan_ids": "{step6.plan_ids}",
    "criteria": ["safety", "speed", "reliability"]
  }
}
```

**预期输出**: 推荐方案及理由

---

### Step 9: 执行确认 (CONFIRMATION)
**目的**: 获取用户确认执行

**输出卡片**: DisposalPlanCard (带执行按钮)

**等待**: 用户确认

---

### Step 10: 执行监控 (REVIEW)
**目的**: 执行方案并监控进度

**工具调用**:
```json
{
  "tool": "start_execution",
  "params": {
    "plan_id": "{selected_plan_id}"
  }
}
```

**持续监控**:
```json
{
  "tool": "monitor_progress",
  "params": {
    "execution_id": "{execution_id}"
  },
  "interval": "5s"
}
```

**预期输出**: 执行进度、步骤状态

---

## 输出卡片

### 诊断阶段
1. **AlarmClusterCard**: 告警聚类展示
2. **DiagnosisCard**: 诊断结果

### 决策阶段
3. **DisposalPlanCard**: 处置方案
4. **RiskAssessmentCard**: 风险评估

### 执行阶段
5. **ExecutionProgressCard**: 执行进度

## 后续动作建议
- 验证故障恢复
- 生成故障报告
- 更新案例库
- 安排设备检修

## 异常处理

### 诊断置信度低
1. 提示可能原因列表
2. 建议人工确认
3. 提供进一步诊断的建议

### 无可行方案
1. 说明约束条件
2. 提供应急处置建议
3. 建议联系上级调度

### 执行步骤失败
1. 立即暂停执行
2. 显示失败原因
3. 提供重试/跳过/终止选项
4. 记录异常日志

### 风险超标
1. 禁止自动执行
2. 详细展示风险点
3. 要求更高级别审批
4. 提供降级方案

## 紧急模式

当urgency=critical时:
1. 跳过详细分析，使用快速诊断
2. 优先选择最快恢复方案
3. 简化确认流程（仅关键步骤确认）
4. 同步通知相关人员
