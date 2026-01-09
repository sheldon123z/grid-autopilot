# 报告生成Playbook

## 基本信息
- **Playbook ID**: report_generation
- **名称**: 智能报告生成流程
- **适用模块**: 跨模块通用
- **风险级别**: low

## 触发条件
- 用户请求生成报告
- 任务完成后自动生成
- 快捷按钮"生成日报"/"导出报告"

## 输入参数
```json
{
  "report_type": "daily|weekly|fault|cruise|analysis|custom",
  "scope": {
    "regions": ["区域"],
    "time_range": {"start": "", "end": ""},
    "modules": ["GMCP", "ISDP", "FCDS"]
  },
  "include_sections": [
    "summary",
    "alarms",
    "operations",
    "faults",
    "recommendations"
  ],
  "format": "markdown|pdf|docx",
  "context": {
    "fault_id": "关联故障ID",
    "cruise_id": "关联巡检ID"
  }
}
```

## 执行步骤

### Step 1: 数据收集 (DATA_FETCH)
**目的**: 收集报告所需数据

**并行工具调用**:

告警统计:
```json
{
  "tool": "fetch_alarms",
  "params": {
    "time_range": "{scope.time_range}",
    "region": "{scope.regions}"
  }
}
```

运行数据:
```json
{
  "tool": "fetch_historical_data",
  "params": {
    "time_range": "{scope.time_range}",
    "metrics": ["load", "voltage", "frequency"]
  }
}
```

操作记录:
```json
{
  "tool": "search_documents",
  "params": {
    "doc_type": "operation_log",
    "time_range": "{scope.time_range}"
  }
}
```

**预期输出**: 原始数据集

---

### Step 2: 数据分析 (DIAGNOSIS)
**目的**: 分析数据趋势和异常

**工具调用**:
```json
{
  "tool": "analyze_trend",
  "params": {
    "data": "{step1.historical_data}",
    "metrics": ["load_peak", "alarm_count", "operation_count"]
  }
}
```

**预期输出**: 趋势分析结果

---

### Step 3: 异常提取 (DIAGNOSIS)
**目的**: 识别报告期内的异常事件

**工具调用**:
```json
{
  "tool": "detect_anomaly",
  "params": {
    "data": "{step1.historical_data}",
    "time_range": "{scope.time_range}"
  }
}
```

**预期输出**: 异常事件列表

---

### Step 4: 知识关联 (HYPOTHESIS)
**目的**: 关联相关知识和建议

**工具调用**:
```json
{
  "tool": "search_cases",
  "params": {
    "keywords": "{step3.anomaly_types}",
    "top_k": 5
  }
}
```

**预期输出**: 相关案例和建议

---

### Step 5: 报告生成 (REVIEW)
**目的**: 生成结构化报告

**LLM任务**: 基于收集的数据生成报告

**报告结构**:
```markdown
# {report_type}报告

## 1. 概述
- 报告周期
- 关键指标摘要
- 整体评价

## 2. 告警分析
- 告警统计
- 重点告警
- 处理情况

## 3. 运行情况
- 负荷分析
- 电压质量
- 设备状态

## 4. 重要事件
- 故障事件
- 重要操作
- 检修工作

## 5. 问题与建议
- 发现的问题
- 改进建议
- 后续计划

## 6. 附录
- 详细数据表
- 趋势图表
```

---

### Step 6: 格式化输出 (REVIEW)
**目的**: 按指定格式输出

**根据format参数**:
- markdown: 直接输出
- pdf: 调用PDF生成工具
- docx: 调用Word生成工具

---

## 输出卡片

### 主卡片: ReportCard
```json
{
  "card_type": "report",
  "content": {
    "report_id": "报告ID",
    "report_type": "{report_type}",
    "title": "报告标题",
    "generated_at": "生成时间",
    "period": "{scope.time_range}",
    "summary": {
      "total_alarms": 150,
      "critical_events": 2,
      "operations_count": 25,
      "avg_load_rate": 0.72,
      "overall_status": "正常"
    },
    "highlights": [
      "XX变电站负荷创新高",
      "XX线路发生瞬时故障已恢复"
    ],
    "recommendations": [
      "建议关注XX设备运行状态",
      "建议安排XX线路巡检"
    ],
    "preview_url": "预览链接",
    "download_url": "下载链接"
  },
  "actions": [
    {"label": "查看详情", "action": "view_full"},
    {"label": "下载报告", "action": "download"},
    {"label": "发送邮件", "action": "send_email"},
    {"label": "编辑报告", "action": "edit"}
  ]
}
```

## 报告类型说明

### 日报 (daily)
- 周期: 前一天
- 重点: 告警处理、重要操作、负荷情况
- 接收人: 值班调度员

### 周报 (weekly)
- 周期: 前一周
- 重点: 趋势分析、问题汇总、下周计划
- 接收人: 调度部门

### 故障报告 (fault)
- 周期: 故障全过程
- 重点: 故障经过、诊断分析、处置评估
- 接收人: 相关责任人

### 巡检报告 (cruise)
- 周期: 巡检时段
- 重点: 检查结果、发现问题、建议
- 接收人: 运维人员

### 分析报告 (analysis)
- 周期: 自定义
- 重点: 专项分析、深度研究
- 接收人: 技术人员

## 后续动作建议
- 发送给相关人员
- 存档备查
- 创建后续任务

## 异常处理

### 数据不完整
1. 标注数据缺失时段
2. 使用可用数据生成报告
3. 在报告中说明数据限制

### 生成超时
1. 简化报告内容
2. 分段生成
3. 提供中间结果

### 格式转换失败
1. 提供Markdown版本
2. 记录错误信息
3. 建议手动导出
