/**
 * Mock Data Generator for Unimplemented Services
 *
 * Provides realistic mock responses for services that are planned but not yet implemented
 */

import type {
  // GMCP Types
  DataSource,
  TimeSeriesData,
  TimeSeriesAnalysis,
  TopologyGraph,
  KnowledgeEntity,
  KnowledgeRelation,
  ConsistencyCheckResult,

  // ISDP Types
  SchedulingPlan,
  SearchResult,
  RAGResponse,
  RiskAssessment,
  PowerFlowResult,
  ContingencyResult,
  TicketTemplate,
  GeneratedTicket,

  // FCDS Types
  Alarm,
  AlarmGroup,
  CEPPattern,
  CEPMatch,
  FaultDiagnosis,
  FaultLocation,
  SituationStatus,
  Decision,
  DecisionExplanation,
} from '../types';

// ============================================
// GMCP Mock Data
// ============================================

export const mockDataSources: DataSource[] = [
  {
    id: 'ds-1',
    name: 'SCADA系统A',
    type: 'scada',
    protocol: 'iec104',
    status: 'active',
    endpoint: 'scada-a.example.com',
    lastDataTime: '2026-01-23T10:00:00Z',
    dataPointsPerSecond: 1500,
    errorCount: 0,
    config: { scanInterval: 1000, timeout: 5000 },
  },
  {
    id: 'ds-2',
    name: 'PMU设备集1',
    type: 'pmu',
    protocol: 'iec61850',
    status: 'active',
    endpoint: 'pmu-1.example.com',
    lastDataTime: '2026-01-23T10:00:00Z',
    dataPointsPerSecond: 500,
    errorCount: 0,
    config: { scanInterval: 500, timeout: 3000 },
  },
  {
    id: 'ds-3',
    name: 'OMS系统',
    type: 'oms',
    protocol: 'modbus',
    status: 'inactive',
    endpoint: 'oms.example.com',
    lastDataTime: '2026-01-23T09:55:00Z',
    dataPointsPerSecond: 0,
    errorCount: 5,
    config: { scanInterval: 5000, timeout: 10000 },
  },
];

export const mockTimeSeriesAnalysis: TimeSeriesAnalysis = {
  features: {
    mean: 125.5,
    std: 15.2,
    min: 95.0,
    max: 180.0,
    skewness: 0.32,
    kurtosis: 2.8,
    percentiles: {
      p25: 110.0,
      p50: 125.0,
      p75: 140.0,
      p90: 155.0,
      p95: 165.0,
      p99: 175.0,
    },
  },
  anomalies: [
    {
      timestamp: '2026-01-23T09:15:00Z',
      value: 180.0,
      score: 2.8,
      type: 'spike',
      severity: 'major',
    },
    {
      timestamp: '2026-01-23T10:30:00Z',
      value: 85.0,
      score: 2.5,
      type: 'dip',
      severity: 'major',
    },
  ],
  trend: {
    direction: 'stable',
    slope: 0.02,
    confidence: 0.85,
  },
};

export const mockTopologyGraph: TopologyGraph = {
  nodes: [
    {
      id: 'sub-001',
      type: 'substation',
      name: '220kV变电站A',
      voltageLevel: '220kV',
      status: 'normal',
      position: { x: 100, y: 100 },
      properties: { capacity: 500, region: '华东' },
    },
    {
      id: 'bus-001',
      type: 'busbar',
      name: '母线1',
      voltageLevel: '220kV',
      status: 'normal',
      position: { x: 150, y: 100 },
      properties: { capacity: 300, voltage: 220 },
    },
    {
      id: 'trans-001',
      type: 'transformer',
      name: '主变1',
      voltageLevel: '220kV',
      status: 'normal',
      position: { x: 125, y: 150 },
      properties: { capacity: 180, ratio: '220/110' },
    },
  ],
  edges: [
    {
      id: 'edge-001',
      source: 'sub-001',
      target: 'bus-001',
      type: 'connected',
      status: 'closed',
      properties: { length: 0.5, ratedCurrent: 500 },
    },
    {
      id: 'edge-002',
      source: 'bus-001',
      target: 'trans-001',
      type: 'feeds',
      status: 'closed',
      properties: { length: 0.2, ratedCurrent: 400 },
    },
  ],
  timestamp: '2026-01-23T11:00:00Z',
};

export const mockKnowledgeEntities: KnowledgeEntity[] = [
  {
    id: 'entity-001',
    type: 'Substation',
    name: '220kV变电站A',
    properties: {
      voltageLevel: '220kV',
      capacity: 500,
      region: '华东',
      status: '运行中',
    },
    createdAt: '2026-01-01T00:00:00Z',
    updatedAt: '2026-01-23T10:00:00Z',
  },
  {
    id: 'entity-002',
    type: 'Transformer',
    name: '主变1',
    properties: {
      capacity: 180,
      voltageRatio: '220/110',
      manufacturer: '西门子',
      year: 2018,
    },
    createdAt: '2026-01-01T00:00:00Z',
    updatedAt: '2026-01-23T10:00:00Z',
  },
];

export const mockKnowledgeRelations: KnowledgeRelation[] = [
  {
    id: 'relation-001',
    sourceId: 'entity-001',
    targetId: 'entity-002',
    type: 'feeds',
    properties: { capacity: 180, ratedCurrent: 400 },
  },
];

export const mockConsistencyCheck: ConsistencyCheckResult = {
  isConsistent: true,
  discrepancies: [],
  checkedAt: '2026-01-23T11:00:00Z',
  confidence: 0.95,
};

// ============================================
// ISDP Mock Data
// ============================================

export const mockSchedulingPlans: SchedulingPlan[] = [
  {
    id: 'plan-001',
    name: '220kV变电站检修计划',
    tasks: [
      {
        id: 'task-001',
        name: '主变1停电检修',
        description: '对主变1进行年度检修',
        status: 'pending',
        priority: 1,
        createdAt: '2026-01-23T08:00:00Z',
        scheduledAt: '2026-01-25T08:00:00Z',
        estimatedDuration: 7200,
        affectedEquipment: ['trans-001'],
        riskLevel: 'high',
        aiConfidence: 0.85,
        requiresApproval: true,
        constraints: [],
        steps: [],
      },
    ],
    createdAt: '2026-01-23T08:00:00Z',
    status: 'draft',
    totalDuration: 7200,
    riskAssessment: {
      id: 'risk-001',
      overallRisk: 'high',
      score: 7.5,
      factors: [
        {
          name: '停电范围',
          category: 'operational',
          level: 'high',
          score: 8.0,
          description: '影响3个配变，约5000户用户',
        },
        {
          name: '安全裕度',
          category: 'safety',
          level: 'medium',
          score: 6.0,
          description: '满足N-1安全准则',
        },
      ],
      recommendations: [
        '建议安排在负荷低谷时段',
        '需要提前通知受影响用户',
        '做好应急电源准备',
      ],
      checkedAt: '2026-01-23T11:00:00Z',
    },
  },
];

export const mockSearchResults: SearchResult[] = [
  {
    id: 'result-001',
    content: '220kV变电站检修需要提前3天向调度部门申请，并提交检修方案。',
    score: 0.95,
    source: '调度规程',
    metadata: { category: '检修管理', version: '2023-01' },
  },
  {
    id: 'result-002',
    content: '主变检修时间一般不超过48小时，如需延长需重新审批。',
    score: 0.88,
    source: '检修导则',
    metadata: { category: '检修时间', version: '2022-05' },
  },
];

export const mockRAGResponse: RAGResponse = {
  answer: '根据检修规程，220kV变电站检修需要提前3天向调度部门申请，并提交检修方案。主变检修时间一般不超过48小时，如需延长需重新审批。建议在负荷低谷时段安排检修。',
  sources: mockSearchResults,
  confidence: 0.92,
};

export const mockPowerFlowResult: PowerFlowResult = {
  converged: true,
  iterations: 15,
  maxMismatch: 0.0012,
  busResults: [
    {
      busId: 'bus-001',
      voltage: 1.02,
      angle: -5.2,
      pLoad: 150.5,
      qLoad: 25.3,
      pGen: 0,
      qGen: 0,
    },
  ],
  branchResults: [
    {
      branchId: 'line-001',
      fromBus: 'bus-001',
      toBus: 'bus-002',
      pFlow: 120.5,
      qFlow: 15.3,
      loading: 0.65,
    },
  ],
};

export const mockContingencyResults: ContingencyResult[] = [
  {
    contingencyId: 'cont-001',
    description: '线路001断开',
    severity: 'high',
    violations: [
      {
        type: 'thermal',
        element: 'line-002',
        value: 1.15,
        limit: 1.0,
        severity: 'major',
      },
    ],
    loadingChanges: [
      {
        branchId: 'line-002',
        beforeLoading: 0.55,
        afterLoading: 1.15,
        change: 0.6,
      },
    ],
  },
];

export const mockRiskAssessment: RiskAssessment = {
  id: 'risk-001',
  overallRisk: 'high',
  score: 7.5,
  factors: [
    {
      name: '停电范围',
      category: 'operational',
      level: 'high',
      score: 8.0,
      description: '影响3个配变，约5000户用户',
    },
    {
      name: '安全裕度',
      category: 'safety',
      level: 'medium',
      score: 6.0,
      description: '满足N-1安全准则',
    },
  ],
  recommendations: [
    '建议安排在负荷低谷时段',
    '需要提前通知受影响用户',
    '做好应急电源准备',
  ],
  checkedAt: '2026-01-23T11:00:00Z',
};

export const mockTicketTemplates: TicketTemplate[] = [
  {
    type: 'work_ticket',
    name: '标准工作票',
    description: '常规检修工作票模板',
    fields: [
      {
        name: 'work_type',
        type: 'select',
        required: true,
        options: ['检修', '维护', '改造'],
        validation: 'must be one of: 检修, 维护, 改造',
      },
      {
        name: 'equipment',
        type: 'text',
        required: true,
        validation: 'required',
      },
    ],
  },
  {
    type: 'switching_order',
    name: '倒闸操作票',
    description: '倒闸操作指令模板',
    fields: [
      {
        name: 'operation_steps',
        type: 'multiselect',
        required: true,
        options: ['合闸', '分闸', '验电', '挂地线'],
        validation: 'at least one step required',
      },
    ],
  },
];

export const mockGeneratedTicket: GeneratedTicket = {
  id: 'ticket-001',
  type: 'work_ticket',
  title: '220kV变电站主变1检修工作票',
  content: `# 220kV变电站主变1检修工作票

## 工作内容
1. 主变1停电操作
2. 主变1检修
3. 主变1送电操作

## 安全措施
1. 工作前验电
2. 挂接地线
3. 设专人监护

## 工作时间
开始时间：2026-01-25 08:00
结束时间：2026-01-27 18:00

## 工作人员
工作负责人：张三
工作班成员：李四、王五

## 备注
按照《电力安全工作规程》执行`,
  status: 'draft',
  createdAt: '2026-01-23T08:00:00Z',
  createdBy: 'user-001',
  metadata: {
    equipment: 'trans-001',
    location: 'sub-001',
    estimatedHours: 48,
  },
};

// ============================================
// FCDS Mock Data
// ============================================

export const mockAlarms: Alarm[] = [
  {
    id: 'alarm-001',
    deviceId: 'device-001',
    deviceName: '220kV变电站A主变1',
    alarmType: '过载',
    severity: 'major',
    description: '主变1负载率105%，持续15分钟',
    timestamp: '2026-01-23T10:30:00Z',
    acknowledged: false,
    resolved: false,
    correlationId: 'corr-001',
    metadata: {
      currentValue: 189,
      ratedValue: 180,
      duration: 900,
    },
  },
  {
    id: 'alarm-002',
    deviceId: 'device-002',
    deviceName: '110kV线路001',
    alarmType: '越限',
    severity: 'warning',
    description: '线路001电压115.5kV，超出上限115kV',
    timestamp: '2026-01-23T10:25:00Z',
    acknowledged: false,
    resolved: false,
    correlationId: 'corr-001',
    metadata: {
      currentValue: 115.5,
      upperLimit: 115.0,
    },
  },
  {
    id: 'alarm-003',
    deviceId: 'device-003',
    deviceName: '35kV配电房A',
    alarmType: '通信异常',
    severity: 'minor',
    description: '与配电房A通信中断',
    timestamp: '2026-01-23T10:20:00Z',
    acknowledged: true,
    acknowledgedBy: 'user-002',
    acknowledgedAt: '2026-01-23T10:25:00Z',
    resolved: false,
    correlationId: 'corr-002',
    metadata: {
      lastSuccessful: '2026-01-23T10:15:00Z',
      retryCount: 3,
    },
  },
];

export const mockAlarmGroups: AlarmGroup[] = [
  {
    id: 'group-001',
    alarms: [mockAlarms[0], mockAlarms[1]],
    pattern: '设备过载',
    rootCause: '主变1过载导致相关线路电压异常',
    severity: 'major',
    createdAt: '2026-01-23T10:30:00Z',
    status: 'active',
  },
  {
    id: 'group-002',
    alarms: [mockAlarms[2]],
    pattern: '通信异常',
    rootCause: '配电房A通信链路故障',
    severity: 'minor',
    createdAt: '2026-01-23T10:20:00Z',
    status: 'investigating',
  },
];

export const mockCEPPatterns: CEPPattern[] = [
  {
    id: 'pattern-001',
    name: '设备过载模式',
    description: '主变负载率>100%持续10分钟以上',
    pattern: 'alarms where alarmType="overload" and duration>600',
    enabled: true,
    matchCount: 15,
    lastMatch: '2026-01-23T10:30:00Z',
  },
  {
    id: 'pattern-002',
    name: '级联故障模式',
    description: '同一区域内多个设备连续故障',
    pattern: 'alarms where severity in ["major", "critical"] within 5 minutes',
    enabled: true,
    matchCount: 3,
    lastMatch: '2026-01-22T15:30:00Z',
  },
];

export const mockCEPMatches: CEPMatch[] = [
  {
    id: 'match-001',
    patternId: 'pattern-001',
    patternName: '设备过载模式',
    matchedAlarms: ['alarm-001'],
    outputEvent: {
      type: 'overload_detected',
      message: '检测到主变1过载',
      confidence: 0.95,
    },
    timestamp: '2026-01-23T10:30:00Z',
  },
];

export const mockFaultDiagnosis: FaultDiagnosis = {
  id: 'diag-001',
  faultType: '主变过载',
  location: '220kV变电站A',
  severity: 'high',
  detectedAt: '2026-01-23T10:30:00Z',
  affectedArea: ['主变1', '110kV母线', '相关10kV线路'],
  rootCause: '主变1长期运行接近满载，加上近期负荷增长导致过载',
  confidence: 0.88,
  suggestedActions: [
    '立即转移部分负荷至相邻变电站',
    '考虑临时增容措施',
    '规划主变扩容或新增主变',
  ],
  status: 'diagnosed',
  diagnosticChain: [
    {
      step: 1,
      analysis: '主变1负载率105%持续15分钟，判断为过载故障',
      evidence: ['alarm-001', '主变1历史负载数据'],
      confidence: 0.95,
      timestamp: '2026-01-23T10:35:00Z',
    },
    {
      step: 2,
      analysis: '关联的110kV线路001电压越限，分析为过载引起的电压异常',
      evidence: ['alarm-002', '拓扑连接关系'],
      confidence: 0.90,
      timestamp: '2026-01-23T10:40:00Z',
    },
    {
      step: 3,
      analysis: '结合历史数据，确定根因为长期高负荷运行',
      evidence: ['主变1过去3个月负载数据', '负荷预测数据'],
      confidence: 0.88,
      timestamp: '2026-01-23T10:45:00Z',
    },
  ],
};

export const mockFaultLocations: FaultLocation[] = [
  {
    elementId: 'trans-001',
    elementType: 'Transformer',
    probability: 0.85,
    evidence: [
      '负载率105%持续15分钟',
      '历史运行记录显示长期高负荷',
      '相关线路电压异常',
    ],
  },
  {
    elementId: 'line-001',
    elementType: 'TransmissionLine',
    probability: 0.45,
    evidence: [
      '线路负载率85%',
      '线路温度正常',
    ],
  },
];

export const mockSituationStatus: SituationStatus = {
  timestamp: '2026-01-23T11:00:00Z',
  overallHealth: 85,
  riskLevel: 'medium',
  activeAlarms: 23,
  criticalElements: ['trans-001', 'line-003'],
  predictions: [
    {
      timeHorizon: '1小时',
      riskLevel: 'medium',
      probability: 0.75,
      affectedAreas: ['220kV变电站A'],
      suggestedActions: ['监控主变1负载', '准备负荷转移方案'],
    },
    {
      timeHorizon: '4小时',
      riskLevel: 'high',
      probability: 0.85,
      affectedAreas: ['220kV变电站A', '110kV供电区域'],
      suggestedActions: ['考虑提前实施负荷转移', '联系备用电源'],
    },
  ],
};

export const mockDecision: Decision = {
  id: 'decision-001',
  type: 'fault_handling',
  description: '主变1过载处置方案',
  actions: [
    {
      id: 'action-001',
      order: 1,
      type: 'load_transfer',
      target: 'trans-001',
      description: '转移主变1约50MW负荷至220kV变电站B',
      parameters: {
        targetLoad: 130,
        transferAmount: 50,
      },
      status: 'pending',
      result: undefined,
    },
    {
      id: 'action-002',
      order: 2,
      type: 'load_shedding',
      target: '110kV_区域',
      description: '如负荷转移后仍过载，实施限电50MW',
      parameters: {
        sheddingAmount: 50,
        priority: 'non-essential_loads',
      },
      status: 'pending',
      result: undefined,
    },
    {
      id: 'action-003',
      order: 3,
      type: 'monitoring',
      target: 'trans-001',
      description: '持续监控主变1负载和温度',
      parameters: {
        monitoringInterval: 300,
        alarmThreshold: 95,
      },
      status: 'pending',
      result: undefined,
    },
  ],
  expectedOutcome: '将主变1负载率降至95%以下，消除过载告警',
  riskAssessment: mockRiskAssessment,
  confidence: 0.82,
  createdAt: '2026-01-23T11:00:00Z',
  status: 'proposed',
};

export const mockDecisionExplanation: DecisionExplanation = {
  id: 'decision-001',
  decisionId: 'decision-001',
  summary: '基于主变1过载故障诊断，建议采用负荷转移+限电的组合处置方案',
  reasoning: [
    {
      step: 1,
      description: '主变1过载105%，需要降低负荷',
      evidence: ['alarm-001', '主变1实时负载数据'],
      confidence: 0.95,
    },
    {
      step: 2,
      description: '分析相邻变电站容量，220kV变电站B有约60MW备用容量',
      evidence: ['变电站容量数据', '实时负荷监测'],
      confidence: 0.90,
    },
    {
      step: 3,
      description: '优先采用负荷转移至变电站B，不足部分考虑限电',
      evidence: ['负荷转移可行性分析', '限电方案评估'],
      confidence: 0.85,
    },
    {
      step: 4,
      description: '预计可以将主变1负载降至95%以下，满足安全运行要求',
      evidence: ['潮流计算结果', '安全校核结果'],
      confidence: 0.82,
    },
  ],
  factors: [
    {
      name: '安全性',
      impact: 'positive',
      weight: 0.4,
      description: '方案满足N-1安全准则',
    },
    {
      name: '经济性',
      impact: 'positive',
      weight: 0.3,
      description: '尽量减少停电范围和损失电量',
    },
    {
      name: '可操作性',
      impact: 'positive',
      weight: 0.3,
      description: '调度员操作简单，所需时间短',
    },
  ],
  alternatives: [
    {
      id: 'alt-001',
      description: '直接限电100MW',
      pros: ['操作简单', '立即可执行'],
      cons: ['影响范围大', '经济损失大'],
      score: 65,
    },
    {
      id: 'alt-002',
      description: '启用备用主变（如可用）',
      pros: ['恢复供电快', '不影响用户'],
      cons: ['备用主变需要冷启动', '启动时间长'],
      score: 70,
    },
  ],
  confidence: 0.82,
};

// ============================================
// Helper Functions
// ============================================

/**
 * Get mock response for a specific service and endpoint
 */
export function getMockResponse(
  service: string,
  endpoint: string
): any {
  const mockData: Record<string, any> = {
    // GMCP Services
    'dataIngestion.getSources': mockDataSources,
    'dataIngestion.getHealth': { status: 'healthy', uptime: 7200 },
    'dataIngestion.getMetrics': {
      totalDataPoints: 12500000,
      dataRate: 2000,
      errorRate: 0.001,
    },

    'timeSeries.analyze': mockTimeSeriesAnalysis,
    'timeSeries.detectAnomalies': { anomalies: mockTimeSeriesAnalysis.anomalies },
    'timeSeries.getConfig': { scanInterval: 1000, retentionDays: 30 },

    'topology.analyze': { nodes: 24, edges: 32, connected: true },
    'topology.getEmbeddings': {
      embeddings: [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
      dimensions: 3,
    },
    'topology.getNodeTypes': ['substation', 'busbar', 'transformer', 'line', 'switch'],

    'knowledge.getEntities': mockKnowledgeEntities,
    'knowledge.getRelations': mockKnowledgeRelations,
    'knowledge.getStats': { entityCount: 156, relationCount: 234 },
    'knowledge.getOntology': {
      nodeTypes: ['Substation', 'Transformer', 'Line', 'Switch'],
      relationTypes: ['feeds', 'connected', 'protected_by'],
    },

    'consistency.validate': mockConsistencyCheck,
    'consistency.getDiscrepancyTypes': [
      'topology_mismatch',
      'state_mismatch',
      'missing_entity',
      'orphan_relation',
    ],

    // ISDP Services
    'scheduling.getPlans': { plans: mockSchedulingPlans, total: 1 },
    'scheduling.validatePlan': { valid: true, violations: [] },
    'scheduling.getOperations': [
      '停电操作',
      '送电操作',
      '负荷转移',
      '限电操作',
    ],
    'scheduling.getConstraints': [
      { id: 'c001', name: 'N-1安全准则', description: '满足N-1安全准则' },
      { id: 'c002', name: '电压合格率', description: '电压合格率≥99%' },
    ],

    'retrieval.search': { results: mockSearchResults },
    'retrieval.rag': mockRAGResponse,
    'retrieval.getCollectionStats': { count: 156, size: 5242880 },

    'risk.powerFlow': mockPowerFlowResult,
    'risk.contingency': { results: mockContingencyResults },
    'risk.assess': mockRiskAssessment,
    'risk.safetyCheck': {
      passed: true,
      violations: [],
      report: '安全校核通过，满足所有安全要求',
    },
    'risk.getSafetyRules': [
      { id: 'sr001', name: 'N-1准则', description: '满足N-1安全准则' },
      { id: 'sr002', name: '电压合格率', description: '电压合格率≥99%' },
    ],

    'ticket.getTemplates': mockTicketTemplates,
    'ticket.generate': mockGeneratedTicket,
    'ticket.render': { content: mockGeneratedTicket.content, format: 'text' },
    'ticket.validate': { valid: true, errors: [] },
    'ticket.getValidationRules': [
      { id: 'vr001', name: '工作时间限制', description: '工作时间不超过48小时' },
      { id: 'vr002', name: '安全措施', description: '必须包含验电、接地等安全措施' },
    ],

    // FCDS Services
    'alarm.submit': mockAlarms[0],
    'alarm.getAggregated': mockAlarmGroups,
    'alarm.getCepPatterns': mockCEPPatterns,
    'alarm.getCepMatches': mockCEPMatches,

    'diagnosis.diagnose': mockFaultDiagnosis,
    'diagnosis.locate': { locations: mockFaultLocations },
    'diagnosis.getStatistics': {
      totalDiagnoses: 156,
      avgConfidence: 0.87,
      byType: {
        '主变故障': 45,
        '线路故障': 38,
        '开关故障': 22,
        '其他': 51,
      },
      byStatus: {
        detected: 23,
        diagnosed: 98,
        resolved: 35,
      },
    },

    'situation.evaluate': mockSituationStatus,
    'situation.getStatus': mockSituationStatus,
    'situation.predict': { predictions: mockSituationStatus.predictions },

    'decision.decide': mockDecision,
    'decision.validate': { valid: true, issues: [] },
    'decision.explain': mockDecisionExplanation,
  };

  const key = `${service}.${endpoint}`;
  return mockData[key] || {
    data: [],
    total: 0,
    message: `Mock response for ${key}`,
    serviceNotImplemented: true,
  };
}

/**
 * Get paginated mock data
 */
export function getPaginatedMockData(
  service: string,
  endpoint: string,
  page = 1,
  pageSize = 20
): any {
  const data = getMockResponse(service, endpoint);
  const allItems = Array.isArray(data) ? data : (data.data || data.results || []);

  const start = (page - 1) * pageSize;
  const end = start + pageSize;
  const paginatedItems = allItems.slice(start, end);

  return {
    items: paginatedItems,
    total: allItems.length,
    page,
    pageSize,
    totalPages: Math.ceil(allItems.length / pageSize),
  };
}
