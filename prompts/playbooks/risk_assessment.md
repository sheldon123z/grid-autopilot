# 风险评估Playbook

## 基本信息
- **Playbook ID**: risk_assessment
- **名称**: 操作风险评估流程
- **适用模块**: ISDP/risk-check
- **风险级别**: medium

## 触发条件
- 用户请求风险评估
- 计划提交前自动触发
- 快捷按钮"风险评估"

## 输入参数
```json
{
  "assessment_type": "operation|plan|scenario",
  "target": {
    "operation": {
      "equipment_id": "设备ID",
      "operation_type": "操作类型"
    },
    "plan": {
      "plan_id": "计划ID"
    },
    "scenario": {
      "description": "场景描述",
      "changes": []
    }
  },
  "detail_level": "quick|standard|comprehensive"
}
```

## 执行步骤

### Step 1: 基础信息获取 (DATA_FETCH)
**目的**: 获取评估所需的基础数据

**工具调用**:
```json
{
  "tool": "fetch_realtime_data",
  "params": {
    "equipment_ids": "{affected_equipment_ids}",
    "metrics": ["load", "voltage", "status"]
  }
}
```

**预期输出**: 当前运行状态

---

### Step 2: 拓扑分析 (DATA_FETCH)
**目的**: 分析影响范围

**工具调用**:
```json
{
  "tool": "query_topology",
  "params": {
    "equipment_id": "{equipment_id}",
    "depth": 3
  }
}
```

**预期输出**: 关联设备、供电路径

---

### Step 3: 潮流计算 (DIAGNOSIS)
**目的**: 计算操作后的潮流分布

**工具调用**:
```json
{
  "tool": "run_power_flow",
  "params": {
    "scenario": {
      "base_case": "current",
      "changes": "{target.changes}"
    }
  }
}
```

**预期输出**:
- 收敛状态
- 节点电压
- 支路潮流
- 越限信息

---

### Step 4: N-1分析 (DIAGNOSIS)
**目的**: 分析单一故障下的安全裕度

**工具调用** (detail_level >= standard):
```json
{
  "tool": "run_contingency",
  "params": {
    "scenario": "{step3.scenario}",
    "contingencies": "auto_select"
  }
}
```

**预期输出**:
- N-1通过率
- 关键故障集
- 裕度分析

---

### Step 5: 安全校核 (VALIDATION)
**目的**: 综合安全检查

**工具调用**:
```json
{
  "tool": "check_safety",
  "params": {
    "operation": "{target}",
    "power_flow_result": "{step3}",
    "contingency_result": "{step4}"
  }
}
```

**预期输出**: 安全校核结果

---

### Step 6: 风险评估 (HYPOTHESIS)
**目的**: 综合评估风险等级

**工具调用**:
```json
{
  "tool": "assess_risk",
  "params": {
    "operation": "{target}",
    "analysis_results": {
      "power_flow": "{step3}",
      "contingency": "{step4}",
      "safety_check": "{step5}"
    }
  }
}
```

**预期输出**:
- 综合风险等级
- 风险因素列表
- 缓解措施建议

---

### Step 7: 结果展示 (REVIEW)
**目的**: 生成评估报告卡片

**输出卡片**: RiskAssessmentCard

---

## 输出卡片

### 主卡片: RiskAssessmentCard
```json
{
  "card_type": "risk_assessment",
  "content": {
    "overall_risk": "low|medium|high|critical",
    "score": 75,
    "assessment_type": "{assessment_type}",
    "risk_factors": [
      {
        "factor": "负载率过高",
        "level": "high",
        "description": "XX线路负载率将达到92%",
        "affected_equipment": ["line_001"]
      }
    ],
    "power_flow_result": {
      "converged": true,
      "max_load_rate": 0.92,
      "voltage_violations": [],
      "thermal_violations": ["line_001"]
    },
    "contingency_result": {
      "n1_pass": false,
      "pass_rate": 0.95,
      "critical_contingencies": [
        {"contingency": "line_002 trip", "violation": "overload"}
      ]
    },
    "mitigation_measures": [
      {
        "measure": "调整XX发电机出力",
        "effect": "降低线路负载率10%",
        "feasibility": "high"
      }
    ],
    "approval_required": true,
    "approval_level": "调度长"
  },
  "actions": [
    {"label": "申请审批", "action": "request_approval"},
    {"label": "查看详情", "action": "view_details"},
    {"label": "调整方案", "action": "modify_plan"},
    {"label": "导出报告", "action": "export_report"}
  ]
}
```

### 附加卡片
- DataDisplayCard: 潮流计算详情
- TopologyViewCard: 影响范围可视化

## 风险等级判定标准

| 等级 | 条件 | 审批要求 |
|------|------|---------|
| low | 无越限、N-1全通过 | 自动通过 |
| medium | 轻微越限、N-1通过率>95% | 值班负责人 |
| high | 明显越限、N-1通过率>90% | 调度员 |
| critical | 严重越限、N-1通过率<90% | 调度长 |

## 后续动作建议
- 低风险: 可直接执行
- 中风险: 建议采取缓解措施后执行
- 高风险: 必须审批后执行
- 临界: 建议重新制定方案

## 异常处理

### 潮流不收敛
1. 说明可能原因（数据问题、网络孤岛等）
2. 尝试调整计算参数重试
3. 提供简化计算选项
4. 标注为需人工判断

### N-1计算超时
1. 减少故障集规模
2. 返回部分结果
3. 标注未完成的故障分析

### 数据缺失
1. 使用历史数据替代
2. 标注使用了替代数据
3. 建议确认数据后重新评估
