# 报告生成Playbook

<playbook_identity>
```
╔══════════════════════════════════════════════════════════════════════╗
║                       智能报告生成流程 Playbook                         ║
╠══════════════════════════════════════════════════════════════════════╣
║  Playbook ID  │ report_generation                                    ║
║  名称         │ 智能报告生成流程                                       ║
║  适用模块     │ 跨模块通用 (GMCP/ISDP/FCDS)                           ║
║  风险级别     │ LOW ✅                                                ║
║  版本         │ v2.0                                                  ║
╚══════════════════════════════════════════════════════════════════════╝
```
</playbook_identity>

## 触发条件

<triggers>
| 触发类型 | 条件描述 | 优先级 |
|---------|---------|-------|
| 用户触发 | 用户请求生成报告 | P1 |
| 自动触发 | 任务完成后自动生成 | P2 |
| 定时触发 | 定时报告任务（日报、周报） | P2 |
| 快捷入口 | 点击"生成日报"/"导出报告" | P1 |
| 联动触发 | 故障处置/巡检完成后 | P2 |
</triggers>

## 输入参数Schema

<input_schema>
```yaml
report_input:
  type: object
  required: [report_type]
  properties:
    report_type:
      type: string
      enum: [daily, weekly, monthly, fault, cruise, analysis, custom]
      description: "报告类型"

    scope:
      type: object
      properties:
        regions:
          type: array
          items: { type: string }
          description: "区域范围"
        time_range:
          type: object
          properties:
            start: { type: string, format: datetime }
            end: { type: string, format: datetime }
          description: "时间范围"
        modules:
          type: array
          items:
            type: string
            enum: [GMCP, ISDP, FCDS]
          default: [GMCP, ISDP, FCDS]
          description: "涉及模块"

    include_sections:
      type: array
      items:
        type: string
        enum: [summary, alarms, operations, faults, load_analysis, equipment_status, recommendations, appendix]
      default: [summary, alarms, operations, recommendations]
      description: "报告章节"

    format:
      type: string
      enum: [markdown, pdf, docx, html]
      default: markdown
      description: "输出格式"

    context:
      type: object
      properties:
        fault_id:
          type: string
          description: "关联故障ID"
        cruise_id:
          type: string
          description: "关联巡检ID"
        custom_title:
          type: string
          description: "自定义标题"

    recipients:
      type: array
      items: { type: string }
      description: "报告接收人"

    options:
      type: object
      properties:
        include_charts:
          type: boolean
          default: true
        include_raw_data:
          type: boolean
          default: false
        language:
          type: string
          default: "zh-CN"
```
</input_schema>

## 报告类型详解

<report_types>

### 日报 (daily)
```yaml
daily_report:
  period: "前一天 00:00 - 24:00"
  sections:
    - summary      # 运行概述
    - alarms       # 告警分析
    - operations   # 重要操作
    - load_analysis # 负荷分析
  focus:
    - 告警处理情况
    - 重要操作记录
    - 负荷峰谷情况
    - 异常事件
  recipients: ["值班调度员", "值班长"]
  auto_generate: "每日 08:00"
```

### 周报 (weekly)
```yaml
weekly_report:
  period: "前一周（周一至周日）"
  sections:
    - summary
    - alarms
    - operations
    - faults
    - equipment_status
    - recommendations
  focus:
    - 周度趋势分析
    - 问题汇总
    - 设备状态变化
    - 下周计划
  recipients: ["调度部门", "运维部门"]
  auto_generate: "每周一 09:00"
```

### 月报 (monthly)
```yaml
monthly_report:
  period: "上一自然月"
  sections:
    - summary
    - alarms
    - operations
    - faults
    - load_analysis
    - equipment_status
    - recommendations
    - appendix
  focus:
    - 月度运行统计
    - 同比环比分析
    - 关键指标完成情况
    - 改进建议
  recipients: ["部门领导", "技术负责人"]
  auto_generate: "每月1日 10:00"
```

### 故障报告 (fault)
```yaml
fault_report:
  period: "故障全过程"
  sections:
    - summary        # 故障概述
    - timeline       # 事件时间线
    - diagnosis      # 诊断分析
    - disposal       # 处置过程
    - impact         # 影响评估
    - lessons_learned # 经验教训
  focus:
    - 故障经过
    - 诊断分析
    - 处置评估
    - 改进建议
  recipients: ["相关责任人", "技术组"]
  required_context: "fault_id"
```

### 巡检报告 (cruise)
```yaml
cruise_report:
  period: "巡检时段"
  sections:
    - summary
    - equipment_status
    - alarms
    - findings
    - recommendations
  focus:
    - 检查结果
    - 发现问题
    - 设备健康
    - 建议措施
  recipients: ["运维人员", "值班人员"]
  required_context: "cruise_id"
```

### 分析报告 (analysis)
```yaml
analysis_report:
  period: "自定义"
  sections: "用户定义"
  focus:
    - 专项分析
    - 深度研究
    - 数据挖掘
  recipients: ["技术人员", "专家组"]
  customizable: true
```

</report_types>

## 执行流程图

<flow_diagram>
```
╔═══════════════════════════════════════════════════════════════════════════════╗
║                           报告生成执行流程                                      ║
╠═══════════════════════════════════════════════════════════════════════════════╣
║                                                                               ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 1: 数据收集 (DATA_FETCH)                    │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   ┌─────────────────────────────────────────────────────────────┐       │  ║
║  │   │                    并行数据收集任务                          │       │  ║
║  │   ├─────────────────────────────────────────────────────────────┤       │  ║
║  │   │  [告警数据]  [运行数据]  [操作记录]  [故障数据]  [设备状态]  │       │  ║
║  │   │      │           │          │           │           │       │       │  ║
║  │   │      └───────────┴────┬─────┴───────────┴───────────┘       │       │  ║
║  │   │                       ▼                                      │       │  ║
║  │   │                  raw_data_set                                │       │  ║
║  │   └─────────────────────────────────────────────────────────────┘       │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 2: 数据分析 (DIAGNOSIS)                     │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 2: 趋势分析] ──▶ [Step 3: 异常识别] ──▶ [Step 4: 知识关联]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    trend_analysis         anomaly_events         related_knowledge      │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                    │                                          ║
║                                    ▼                                          ║
║  ┌─────────────────────────────────────────────────────────────────────────┐  ║
║  │                        PHASE 3: 报告生成 (REVIEW)                        │  ║
║  ├─────────────────────────────────────────────────────────────────────────┤  ║
║  │                                                                         │  ║
║  │   [Step 5: 内容生成] ──▶ [Step 6: 图表生成] ──▶ [Step 7: 格式输出]      │  ║
║  │          │                      │                      │                │  ║
║  │          ▼                      ▼                      ▼                │  ║
║  │    report_content          chart_data            ReportCard             │  ║
║  │                                                                         │  ║
║  └─────────────────────────────────────────────────────────────────────────┘  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```
</flow_diagram>

## 执行步骤详解

<execution_steps>

### PHASE 1: 数据收集 (DATA_FETCH)

---

#### Step 1: 并行数据收集
**目的**: 收集报告所需的各类数据

**并行执行**: 是

**1a. 告警数据**:
```yaml
tool: fetch_alarms
params:
  time_range: "${input.scope.time_range}"
  region: "${input.scope.regions}"
  include_resolved: true
  group_by: [level, type, equipment]
timeout: 30s
```

**1b. 运行数据**:
```yaml
tool: fetch_historical_data
params:
  time_range: "${input.scope.time_range}"
  metrics: [load, voltage, frequency, power_factor]
  aggregation: [hourly, daily]
  include_statistics: true
timeout: 60s
```

**1c. 操作记录**:
```yaml
tool: search_documents
params:
  doc_type: "operation_log"
  time_range: "${input.scope.time_range}"
  include_metadata: true
timeout: 30s
```

**1d. 故障数据** (如包含faults章节):
```yaml
tool: fetch_fault_records
params:
  time_range: "${input.scope.time_range}"
  include_resolution: true
timeout: 30s
```

**1e. 设备状态** (如包含equipment_status章节):
```yaml
tool: fetch_equipment_status
params:
  region: "${input.scope.regions}"
  include_changes: true
  time_range: "${input.scope.time_range}"
timeout: 30s
```

**预期输出**:
```yaml
output:
  raw_data:
    alarms:
      total: integer
      by_level: object
      by_type: object
      details: array
    operations:
      total: integer
      by_type: object
      significant: array
    load_data:
      peak: object
      valley: object
      average: float
      time_series: array
    faults:
      total: integer
      resolved: integer
      details: array
    equipment:
      total: integer
      status_distribution: object
      changes: array
  data_coverage: float
  missing_data: array
```

---

### PHASE 2: 数据分析 (DIAGNOSIS)

---

#### Step 2: 趋势分析
**目的**: 分析数据变化趋势

**工具调用**:
```yaml
tool: analyze_trend
params:
  data: "${step1.raw_data}"
  metrics:
    - load_peak
    - alarm_count
    - operation_count
    - equipment_availability
  analysis_types:
    - trend_direction
    - change_rate
    - comparison  # 同比/环比
timeout: 30s
```

**预期输出**:
```yaml
output:
  trend_analysis:
    load:
      trend: string
      peak_time: datetime
      valley_time: datetime
      change_rate: float
      comparison:
        vs_yesterday: float
        vs_last_week: float
    alarms:
      trend: string
      hot_spots: array
      comparison: object
    operations:
      trend: string
      patterns: array
```

---

#### Step 3: 异常识别
**目的**: 识别报告期内的异常事件

**工具调用**:
```yaml
tool: detect_anomaly
params:
  data: "${step1.raw_data}"
  time_range: "${input.scope.time_range}"
  detection_scope:
    - load_anomaly
    - voltage_anomaly
    - alarm_surge
    - unusual_operations
timeout: 30s
```

**预期输出**:
```yaml
output:
  anomaly_events:
    - event_id: string
      type: string
      severity: string
      time: datetime
      description: string
      impact: string
      resolution: string
  event_count: integer
  most_significant: array
```

---

#### Step 4: 知识关联
**目的**: 关联相关知识和建议

**工具调用**:
```yaml
tool: search_cases
params:
  keywords: "${step3.anomaly_types}"
  top_k: 5
  include_recommendations: true
timeout: 20s
```

**预期输出**:
```yaml
output:
  related_knowledge:
    cases:
      - case_id: string
        relevance: float
        summary: string
        lessons: array
    recommendations:
      - recommendation: string
        source: string
        priority: string
```

---

### PHASE 3: 报告生成 (REVIEW)

---

#### Step 5: 内容生成
**目的**: 生成报告文本内容

**生成规则**:
```yaml
content_generation:
  # 根据报告类型选择模板
  template_selection:
    daily: "daily_report_template"
    weekly: "weekly_report_template"
    fault: "fault_report_template"
    cruise: "cruise_report_template"

  # 内容结构
  structure:
    header:
      - title
      - period
      - generated_at
      - scope

    body:
      sections: "${input.include_sections}"

    footer:
      - generator_info
      - disclaimer

  # 写作风格
  style:
    tone: "professional"
    language: "${input.options.language}"
    emphasis: "key_findings"
```

**报告模板结构**:
```markdown
# {report_type}报告

## 报告信息
- 报告周期: {period}
- 生成时间: {generated_at}
- 报告范围: {scope}

## 1. 概述
- 整体运行状况
- 关键指标摘要
- 重要事件概要

## 2. 告警分析
### 2.1 告警统计
- 告警总数及分布
- 告警趋势

### 2.2 重点告警
- 关键告警详情
- 处理情况

## 3. 运行情况
### 3.1 负荷分析
- 负荷趋势
- 峰谷情况

### 3.2 电压质量
- 电压统计
- 越限情况

### 3.3 设备状态
- 设备运行统计
- 状态变化

## 4. 重要事件
### 4.1 故障事件
- 故障概况
- 处理情况

### 4.2 重要操作
- 操作统计
- 关键操作

## 5. 问题与建议
### 5.1 发现的问题
- 问题列表
- 影响分析

### 5.2 改进建议
- 具体建议
- 实施建议

## 6. 附录
- 详细数据表
- 趋势图表
- 原始数据（可选）
```

---

#### Step 6: 图表生成
**目的**: 生成报告配图

**执行条件**: `options.include_charts == true`

**图表类型**:
```yaml
charts:
  load_trend:
    type: "line"
    title: "负荷趋势图"
    data: "${trend_analysis.load.time_series}"

  alarm_distribution:
    type: "pie"
    title: "告警级别分布"
    data: "${raw_data.alarms.by_level}"

  operation_statistics:
    type: "bar"
    title: "操作类型统计"
    data: "${raw_data.operations.by_type}"

  equipment_status:
    type: "donut"
    title: "设备状态分布"
    data: "${raw_data.equipment.status_distribution}"

  comparison:
    type: "comparison_bar"
    title: "同比/环比分析"
    data: "${trend_analysis.comparison}"
```

---

#### Step 7: 格式输出
**目的**: 按指定格式输出报告

**格式处理**:
```yaml
format_handling:
  markdown:
    action: "direct_output"
    encoding: "UTF-8"

  pdf:
    tool: "generate_pdf"
    params:
      content: "${report_content}"
      charts: "${chart_data}"
      template: "official_template"
      page_size: "A4"
      header_footer: true

  docx:
    tool: "generate_docx"
    params:
      content: "${report_content}"
      template: "word_template"
      charts: "${chart_data}"

  html:
    tool: "generate_html"
    params:
      content: "${report_content}"
      charts: "${chart_data}"
      interactive: true
```

**输出卡片**: ReportCard

</execution_steps>

## 输出卡片

<output_cards>

### 主卡片: ReportCard
```json
{
  "card_type": "report",
  "card_id": "UUID",
  "priority": 2,
  "content": {
    "report_id": "RPT-20240115-001",
    "report_type": "daily",
    "title": "2024年1月14日调度日报",
    "generated_at": "2024-01-15T08:00:00+08:00",
    "period": {
      "start": "2024-01-14T00:00:00+08:00",
      "end": "2024-01-14T23:59:59+08:00"
    },
    "scope": {
      "regions": ["全网"],
      "modules": ["GMCP", "ISDP", "FCDS"]
    },
    "summary": {
      "overall_status": "正常",
      "key_metrics": {
        "total_alarms": 156,
        "critical_events": 2,
        "operations_count": 28,
        "avg_load_rate": 0.72,
        "peak_load": "3250MW @ 19:30"
      }
    },
    "highlights": [
      "XX变电站负荷创本月新高",
      "XX线路瞬时故障已恢复",
      "完成XX设备计划检修"
    ],
    "issues": [
      {
        "issue": "XX设备告警频繁",
        "severity": "medium",
        "status": "跟进中"
      }
    ],
    "recommendations": [
      "建议关注XX设备运行状态",
      "建议安排XX线路巡检"
    ],
    "statistics": {
      "alarm_summary": {
        "critical": 2,
        "major": 15,
        "minor": 45,
        "warning": 94
      },
      "load_summary": {
        "peak": 3250,
        "valley": 1850,
        "average": 2450
      }
    },
    "attachments": [
      {
        "name": "详细数据表",
        "type": "excel",
        "size": "125KB"
      },
      {
        "name": "趋势图表",
        "type": "image",
        "count": 4
      }
    ],
    "format": "markdown",
    "preview_url": "/reports/preview/RPT-20240115-001",
    "download_url": "/reports/download/RPT-20240115-001"
  },
  "visualization": {
    "type": "report_preview",
    "preview_sections": ["summary", "highlights"]
  },
  "actions": [
    {"label": "查看详情", "action": "view_full", "icon": "document", "primary": true},
    {"label": "下载报告", "action": "download", "icon": "download"},
    {"label": "发送邮件", "action": "send_email", "icon": "email"},
    {"label": "编辑报告", "action": "edit", "icon": "edit"},
    {"label": "导出PDF", "action": "export_pdf", "icon": "pdf"}
  ]
}
```

</output_cards>

## 后续动作建议

<follow_up_actions>
| 优先级 | 动作 | 触发条件 | 描述 |
|-------|------|---------|------|
| P1 | 发送给接收人 | 报告生成完成 | 按配置发送给相关人员 |
| P2 | 存档备查 | 报告生成完成 | 归档到报告库 |
| P2 | 创建跟进任务 | 报告包含问题 | 为问题创建工单 |
| P3 | 更新知识库 | 包含新发现 | 沉淀有价值信息 |
</follow_up_actions>

## 异常处理策略

<exception_handling>

### 数据不完整
```yaml
condition: data_coverage < 0.9
actions:
  - 标注数据缺失时段/来源
  - 使用可用数据生成报告
  - 在报告中说明数据限制
  - 建议补充数据后重新生成
ui_hint: "显示数据完整性警告"
```

### 生成超时
```yaml
condition: generation_timeout
actions:
  - 简化报告内容
  - 分段异步生成
  - 提供中间结果
  - 后台继续处理
ui_hint: "显示进度和预计完成时间"
fallback: "提供简化版报告"
```

### 格式转换失败
```yaml
condition: format_conversion_failed
actions:
  - 提供Markdown版本
  - 记录错误信息
  - 建议手动导出
  - 尝试备用转换工具
ui_hint: "显示格式转换失败，提供替代选项"
```

### 图表生成失败
```yaml
condition: chart_generation_failed
actions:
  - 使用表格替代
  - 提供原始数据
  - 标注图表缺失
  - 继续生成其他内容
ui_hint: "图表生成失败，使用数据表格替代"
```

</exception_handling>

## 质量检查清单

<quality_checklist>
### 数据完整性
- [ ] 数据覆盖率 > 95%
- [ ] 关键指标无缺失
- [ ] 时间范围正确

### 内容准确性
- [ ] 统计数据正确
- [ ] 趋势分析合理
- [ ] 结论有据可依

### 格式规范
- [ ] 结构清晰完整
- [ ] 图表正常显示
- [ ] 格式转换正确

### 可读性
- [ ] 语言专业清晰
- [ ] 重点突出
- [ ] 建议可操作
</quality_checklist>

---
*Playbook Version: 2.0 | Last Updated: 2024-01*
