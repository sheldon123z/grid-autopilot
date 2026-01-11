/**
 * Quick Actions Configuration
 * 定义各模块的快捷操作按钮配置
 */

export interface QuickAction {
  id: string;
  label: string;
  labelEn: string;
  icon: string;
  description: string;
  module: string;
  subModule?: string;
  flow: string;
  defaultParams?: Record<string, unknown>;
  requiresConfirmation?: boolean;
  riskLevel?: 'low' | 'medium' | 'high' | 'critical';
}

// 通用快捷操作
export const commonActions: QuickAction[] = [
  {
    id: 'fetch_latest_data',
    label: '获取最新数据',
    labelEn: 'Fetch Latest Data',
    icon: 'refresh-cw',
    description: '获取最近1小时的数据更新',
    module: 'common',
    flow: 'data_fetch_flow',
    defaultParams: { time_range: 'last_1h' },
    riskLevel: 'low',
  },
  {
    id: 'view_active_alarms',
    label: '查看当前告警',
    labelEn: 'View Active Alarms',
    icon: 'bell',
    description: '查看所有未确认的活动告警',
    module: 'common',
    flow: 'alarm_query_flow',
    defaultParams: { status: 'active' },
    riskLevel: 'low',
  },
  {
    id: 'generate_daily_report',
    label: '生成日报',
    labelEn: 'Generate Daily Report',
    icon: 'file-text',
    description: '生成今日运行日报',
    module: 'common',
    flow: 'daily_report_flow',
    defaultParams: { date: 'today' },
    riskLevel: 'low',
  },
  {
    id: 'search_knowledge',
    label: '搜索知识库',
    labelEn: 'Search Knowledge',
    icon: 'search',
    description: '在知识库中搜索相关内容',
    module: 'common',
    flow: 'knowledge_search_flow',
    riskLevel: 'low',
  },
  {
    id: 'view_task_status',
    label: '查看任务状态',
    labelEn: 'View Task Status',
    icon: 'list-checks',
    description: '查看当前任务执行状态',
    module: 'common',
    flow: 'task_status_flow',
    riskLevel: 'low',
  },
];

// GMCP模块快捷操作
export const gmcpActions: Record<string, QuickAction[]> = {
  'data-ingestion': [
    {
      id: 'gmcp_ingestion_status',
      label: '数据接入状态',
      labelEn: 'Ingestion Status',
      icon: 'database',
      description: '查看各数据源的接入状态和数据质量',
      module: 'GMCP',
      subModule: 'data-ingestion',
      flow: 'ingestion_status_flow',
      riskLevel: 'low',
    },
  ],
  'time-series': [
    {
      id: 'gmcp_trend_analysis',
      label: '趋势分析',
      labelEn: 'Trend Analysis',
      icon: 'trending-up',
      description: '分析设备参数的变化趋势',
      module: 'GMCP',
      subModule: 'time-series',
      flow: 'trend_analysis_flow',
      riskLevel: 'low',
    },
    {
      id: 'gmcp_anomaly_detection',
      label: '异常检测',
      labelEn: 'Anomaly Detection',
      icon: 'alert-triangle',
      description: '检测数据异常点',
      module: 'GMCP',
      subModule: 'time-series',
      flow: 'anomaly_detection_flow',
      riskLevel: 'low',
    },
  ],
  vision: [
    {
      id: 'gmcp_vision_recognition',
      label: '图像识别',
      labelEn: 'Image Recognition',
      icon: 'camera',
      description: '识别上传的设备图片',
      module: 'GMCP',
      subModule: 'vision',
      flow: 'vision_recognition_flow',
      riskLevel: 'low',
    },
    {
      id: 'gmcp_defect_detection',
      label: '缺陷检测',
      labelEn: 'Defect Detection',
      icon: 'scan',
      description: '检测设备缺陷',
      module: 'GMCP',
      subModule: 'vision',
      flow: 'defect_detection_flow',
      riskLevel: 'low',
    },
  ],
  nlp: [
    {
      id: 'gmcp_text_analysis',
      label: '文本分析',
      labelEn: 'Text Analysis',
      icon: 'file-text',
      description: '分析缺陷文本',
      module: 'GMCP',
      subModule: 'nlp',
      flow: 'text_analysis_flow',
      riskLevel: 'low',
    },
  ],
  topology: [
    {
      id: 'gmcp_topology_query',
      label: '拓扑查询',
      labelEn: 'Topology Query',
      icon: 'network',
      description: '查询设备拓扑关系',
      module: 'GMCP',
      subModule: 'topology',
      flow: 'topology_query_flow',
      riskLevel: 'low',
    },
    {
      id: 'gmcp_path_trace',
      label: '路径追溯',
      labelEn: 'Path Trace',
      icon: 'git-branch',
      description: '追溯设备间电气路径',
      module: 'GMCP',
      subModule: 'topology',
      flow: 'path_trace_flow',
      riskLevel: 'low',
    },
  ],
  consistency: [
    {
      id: 'gmcp_consistency_check',
      label: '图实校验',
      labelEn: 'Consistency Check',
      icon: 'check-circle',
      description: '执行图模一致性校验',
      module: 'GMCP',
      subModule: 'consistency',
      flow: 'consistency_check_flow',
      riskLevel: 'low',
    },
  ],
  knowledge: [
    {
      id: 'gmcp_regulation_query',
      label: '规程查询',
      labelEn: 'Regulation Query',
      icon: 'book',
      description: '查询操作规程',
      module: 'GMCP',
      subModule: 'knowledge',
      flow: 'regulation_query_flow',
      riskLevel: 'low',
    },
    {
      id: 'gmcp_case_search',
      label: '案例搜索',
      labelEn: 'Case Search',
      icon: 'folder-search',
      description: '搜索历史案例',
      module: 'GMCP',
      subModule: 'knowledge',
      flow: 'case_search_flow',
      riskLevel: 'low',
    },
  ],
  'digital-twin': [
    {
      id: 'gmcp_twin_status',
      label: '孪生状态',
      labelEn: 'Twin Status',
      icon: 'box',
      description: '查看数字孪生状态',
      module: 'GMCP',
      subModule: 'digital-twin',
      flow: 'twin_status_flow',
      riskLevel: 'low',
    },
    {
      id: 'gmcp_scenario_simulation',
      label: '场景仿真',
      labelEn: 'Scenario Simulation',
      icon: 'play-circle',
      description: '执行场景仿真分析',
      module: 'GMCP',
      subModule: 'digital-twin',
      flow: 'scenario_simulation_flow',
      riskLevel: 'medium',
    },
  ],
};

// ISDP模块快捷操作
export const isdpActions: Record<string, QuickAction[]> = {
  scheduling: [
    {
      id: 'isdp_generate_plan',
      label: '生成计划',
      labelEn: 'Generate Plan',
      icon: 'calendar',
      description: '生成调度计划',
      module: 'ISDP',
      subModule: 'scheduling',
      flow: 'plan_generation_flow',
      requiresConfirmation: true,
      riskLevel: 'medium',
    },
    {
      id: 'isdp_plan_validation',
      label: '计划校核',
      labelEn: 'Plan Validation',
      icon: 'check-square',
      description: '校核现有计划',
      module: 'ISDP',
      subModule: 'scheduling',
      flow: 'plan_validation_flow',
      riskLevel: 'low',
    },
  ],
  'risk-check': [
    {
      id: 'isdp_risk_assessment',
      label: '风险评估',
      labelEn: 'Risk Assessment',
      icon: 'shield-alert',
      description: '评估操作风险',
      module: 'ISDP',
      subModule: 'risk-check',
      flow: 'risk_assessment_flow',
      riskLevel: 'low',
    },
    {
      id: 'isdp_power_flow',
      label: '潮流计算',
      labelEn: 'Power Flow',
      icon: 'zap',
      description: '执行潮流计算',
      module: 'ISDP',
      subModule: 'risk-check',
      flow: 'power_flow_flow',
      riskLevel: 'low',
    },
    {
      id: 'isdp_contingency_analysis',
      label: 'N-1分析',
      labelEn: 'N-1 Analysis',
      icon: 'git-merge',
      description: '执行N-1故障分析',
      module: 'ISDP',
      subModule: 'risk-check',
      flow: 'contingency_analysis_flow',
      riskLevel: 'low',
    },
  ],
  'ticket-gen': [
    {
      id: 'isdp_operation_ticket',
      label: '生成操作票',
      labelEn: 'Generate Operation Ticket',
      icon: 'ticket',
      description: '生成操作票',
      module: 'ISDP',
      subModule: 'ticket-gen',
      flow: 'operation_ticket_flow',
      requiresConfirmation: true,
      riskLevel: 'medium',
    },
    {
      id: 'isdp_work_ticket',
      label: '生成工作票',
      labelEn: 'Generate Work Ticket',
      icon: 'clipboard',
      description: '生成工作票',
      module: 'ISDP',
      subModule: 'ticket-gen',
      flow: 'work_ticket_flow',
      requiresConfirmation: true,
      riskLevel: 'medium',
    },
    {
      id: 'isdp_switching_ticket',
      label: '生成倒闸票',
      labelEn: 'Generate Switching Ticket',
      icon: 'toggle-right',
      description: '生成倒闸操作票',
      module: 'ISDP',
      subModule: 'ticket-gen',
      flow: 'switching_ticket_flow',
      requiresConfirmation: true,
      riskLevel: 'high',
    },
  ],
  retrieval: [
    {
      id: 'isdp_case_retrieval',
      label: '案例检索',
      labelEn: 'Case Retrieval',
      icon: 'search',
      description: '检索历史案例',
      module: 'ISDP',
      subModule: 'retrieval',
      flow: 'case_retrieval_flow',
      riskLevel: 'low',
    },
    {
      id: 'isdp_document_search',
      label: '文档搜索',
      labelEn: 'Document Search',
      icon: 'file-search',
      description: '搜索技术文档',
      module: 'ISDP',
      subModule: 'retrieval',
      flow: 'document_search_flow',
      riskLevel: 'low',
    },
  ],
  autopilot: [
    {
      id: 'isdp_cruise_start',
      label: '启动巡检',
      labelEn: 'Start Cruise',
      icon: 'play',
      description: '启动自主巡检',
      module: 'ISDP',
      subModule: 'autopilot',
      flow: 'cruise_start_flow',
      requiresConfirmation: true,
      riskLevel: 'low',
    },
    {
      id: 'isdp_cruise_report',
      label: '巡检报告',
      labelEn: 'Cruise Report',
      icon: 'file-check',
      description: '生成巡检报告',
      module: 'ISDP',
      subModule: 'autopilot',
      flow: 'cruise_report_flow',
      riskLevel: 'low',
    },
  ],
  'task-graph': [
    {
      id: 'isdp_task_decompose',
      label: '任务分解',
      labelEn: 'Task Decompose',
      icon: 'git-branch',
      description: '分解复杂任务',
      module: 'ISDP',
      subModule: 'task-graph',
      flow: 'task_decompose_flow',
      riskLevel: 'low',
    },
  ],
};

// FCDS模块快捷操作
export const fcdsActions: Record<string, QuickAction[]> = {
  'alarm-fusion': [
    {
      id: 'fcds_alarm_fusion',
      label: '告警汇聚',
      labelEn: 'Alarm Fusion',
      icon: 'bell',
      description: '汇聚分析告警',
      module: 'FCDS',
      subModule: 'alarm-fusion',
      flow: 'alarm_fusion_flow',
      riskLevel: 'low',
    },
    {
      id: 'fcds_alarm_ack',
      label: '告警确认',
      labelEn: 'Alarm Acknowledge',
      icon: 'check',
      description: '批量确认告警',
      module: 'FCDS',
      subModule: 'alarm-fusion',
      flow: 'alarm_ack_flow',
      requiresConfirmation: true,
      riskLevel: 'low',
    },
  ],
  situation: [
    {
      id: 'fcds_situation_overview',
      label: '态势概览',
      labelEn: 'Situation Overview',
      icon: 'monitor',
      description: '查看运行态势',
      module: 'FCDS',
      subModule: 'situation',
      flow: 'situation_overview_flow',
      riskLevel: 'low',
    },
    {
      id: 'fcds_risk_warning',
      label: '风险预警',
      labelEn: 'Risk Warning',
      icon: 'alert-triangle',
      description: '查看风险预警',
      module: 'FCDS',
      subModule: 'situation',
      flow: 'risk_warning_flow',
      riskLevel: 'low',
    },
  ],
  diagnosis: [
    {
      id: 'fcds_fault_diagnosis',
      label: '故障诊断',
      labelEn: 'Fault Diagnosis',
      icon: 'search',
      description: '诊断故障原因',
      module: 'FCDS',
      subModule: 'diagnosis',
      flow: 'fault_diagnosis_flow',
      riskLevel: 'low',
    },
    {
      id: 'fcds_root_cause',
      label: '根因分析',
      labelEn: 'Root Cause Analysis',
      icon: 'git-branch',
      description: '分析故障根因',
      module: 'FCDS',
      subModule: 'diagnosis',
      flow: 'root_cause_flow',
      riskLevel: 'low',
    },
  ],
  decision: [
    {
      id: 'fcds_disposal_advice',
      label: '处置建议',
      labelEn: 'Disposal Advice',
      icon: 'lightbulb',
      description: '生成处置建议',
      module: 'FCDS',
      subModule: 'decision',
      flow: 'disposal_advice_flow',
      riskLevel: 'medium',
    },
    {
      id: 'fcds_plan_compare',
      label: '方案对比',
      labelEn: 'Plan Compare',
      icon: 'columns',
      description: '对比处置方案',
      module: 'FCDS',
      subModule: 'decision',
      flow: 'plan_compare_flow',
      riskLevel: 'low',
    },
  ],
  evaluation: [
    {
      id: 'fcds_plan_evaluation',
      label: '方案评估',
      labelEn: 'Plan Evaluation',
      icon: 'bar-chart',
      description: '评估方案效果',
      module: 'FCDS',
      subModule: 'evaluation',
      flow: 'plan_evaluation_flow',
      riskLevel: 'low',
    },
    {
      id: 'fcds_effect_simulation',
      label: '效果仿真',
      labelEn: 'Effect Simulation',
      icon: 'play-circle',
      description: '仿真方案效果',
      module: 'FCDS',
      subModule: 'evaluation',
      flow: 'effect_simulation_flow',
      riskLevel: 'low',
    },
  ],
  explanation: [
    {
      id: 'fcds_plan_explanation',
      label: '方案解释',
      labelEn: 'Plan Explanation',
      icon: 'info',
      description: '解释方案原理',
      module: 'FCDS',
      subModule: 'explanation',
      flow: 'plan_explanation_flow',
      riskLevel: 'low',
    },
  ],
  execution: [
    {
      id: 'fcds_execution_start',
      label: '开始执行',
      labelEn: 'Start Execution',
      icon: 'play',
      description: '启动方案执行',
      module: 'FCDS',
      subModule: 'execution',
      flow: 'execution_start_flow',
      requiresConfirmation: true,
      riskLevel: 'high',
    },
    {
      id: 'fcds_execution_monitor',
      label: '执行监控',
      labelEn: 'Execution Monitor',
      icon: 'activity',
      description: '监控执行进度',
      module: 'FCDS',
      subModule: 'execution',
      flow: 'execution_monitor_flow',
      riskLevel: 'low',
    },
  ],
};

// 获取模块的所有快捷操作
export function getModuleActions(module: string, subModule?: string): QuickAction[] {
  const moduleActions = {
    GMCP: gmcpActions,
    ISDP: isdpActions,
    FCDS: fcdsActions,
  }[module];

  if (!moduleActions) return [];

  if (subModule && moduleActions[subModule]) {
    return moduleActions[subModule];
  }

  // 返回该模块的所有操作
  return Object.values(moduleActions).flat();
}

// 获取所有快捷操作
export function getAllActions(): QuickAction[] {
  return [
    ...commonActions,
    ...Object.values(gmcpActions).flat(),
    ...Object.values(isdpActions).flat(),
    ...Object.values(fcdsActions).flat(),
  ];
}

// 根据ID获取快捷操作
export function getActionById(actionId: string): QuickAction | undefined {
  return getAllActions().find((action) => action.id === actionId);
}

// 获取需要确认的操作
export function getConfirmationRequiredActions(): QuickAction[] {
  return getAllActions().filter((action) => action.requiresConfirmation);
}

// 按风险等级分组
export function getActionsByRiskLevel(): Record<string, QuickAction[]> {
  const allActions = getAllActions();
  return {
    low: allActions.filter((a) => a.riskLevel === 'low'),
    medium: allActions.filter((a) => a.riskLevel === 'medium'),
    high: allActions.filter((a) => a.riskLevel === 'high'),
    critical: allActions.filter((a) => a.riskLevel === 'critical'),
  };
}
