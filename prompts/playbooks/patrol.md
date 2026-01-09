# 设备巡检Playbook

## 基本信息
- **Playbook ID**: patrol_standard
- **名称**: 标准设备巡检流程
- **适用模块**: ISDP/autopilot, GMCP
- **风险级别**: low

## 触发条件
- 用户请求巡检某区域/设备
- 定时巡检任务触发
- 快捷按钮"启动巡检"

## 输入参数
```json
{
  "scope": {
    "regions": ["区域列表"],
    "equipment_types": ["设备类型"],
    "equipment_ids": ["指定设备ID"]
  },
  "focus_areas": ["alarms", "equipment_health", "load_balance"],
  "time_range": {"start": "", "end": ""},
  "config": {
    "depth": "quick|standard|comprehensive",
    "parallel_workers": 5
  }
}
```

## 执行步骤

### Step 1: 范围确认 (DATA_FETCH)
**目的**: 确定巡检范围和设备清单

**工具调用**:
```json
{
  "tool": "query_topology",
  "params": {
    "region": "{scope.regions}",
    "equipment_type": "{scope.equipment_types}"
  }
}
```

**预期输出**: 设备清单、拓扑关系

**失败处理**: 缩小范围重试

---

### Step 2: 数据采集 (DATA_FETCH)
**目的**: 获取设备实时运行数据

**工具调用**:
```json
{
  "tool": "fetch_realtime_data",
  "params": {
    "equipment_ids": "{step1.equipment_ids}",
    "metrics": ["voltage", "current", "power", "temperature"]
  }
}
```

**预期输出**: 设备量测数据

**并行**: 可与告警查询并行

---

### Step 3: 告警查询 (DATA_FETCH)
**目的**: 获取当前活动告警

**工具调用**:
```json
{
  "tool": "fetch_alarms",
  "params": {
    "equipment_ids": "{step1.equipment_ids}",
    "status": "active",
    "time_range": "{time_range}"
  }
}
```

**预期输出**: 告警列表

**并行**: 可与数据采集并行

---

### Step 4: 异常检测 (DIAGNOSIS)
**目的**: 分析数据异常

**工具调用**:
```json
{
  "tool": "detect_anomaly",
  "params": {
    "data": "{step2.data}",
    "thresholds": "default"
  }
}
```

**预期输出**: 异常点列表、严重程度

---

### Step 5: 健康评估 (HYPOTHESIS)
**目的**: 综合评估设备健康状态

**推理任务**: 基于以下信息评估设备健康:
- 实时数据与历史基线对比
- 告警数量和级别
- 异常检测结果
- 设备运行年限

**输出**: 健康评分(0-100)、风险等级

---

### Step 6: 报告生成 (REVIEW)
**目的**: 生成巡检报告

**工具调用**:
```json
{
  "tool": "generate_cruise_report",
  "params": {
    "scope": "{scope}",
    "findings": "{step4.anomalies}",
    "health_assessment": "{step5.assessment}",
    "alarms": "{step3.alarms}"
  }
}
```

**预期输出**: 结构化巡检报告

---

## 输出卡片

### 主卡片: CruiseReportCard
```json
{
  "card_type": "cruise_report",
  "content": {
    "cruise_id": "生成的巡检ID",
    "scope": "{scope}",
    "summary": {
      "total_checks": 100,
      "passed": 95,
      "warnings": 3,
      "critical": 2
    },
    "findings": []
  }
}
```

### 附加卡片 (如有异常)
- AnomalyCard: 异常详情
- AlarmClusterCard: 告警聚类

## 后续动作建议
- 对发现的问题生成工单
- 对高风险设备安排详细检查
- 导出报告存档

## 异常处理

### 数据获取失败
1. 记录失败的设备
2. 继续其他设备的巡检
3. 在报告中标注数据缺失

### 范围过大
1. 提示用户范围过大
2. 建议分批执行
3. 提供快速巡检选项

### 网络超时
1. 自动重试(最多3次)
2. 降低并行度
3. 返回部分结果
