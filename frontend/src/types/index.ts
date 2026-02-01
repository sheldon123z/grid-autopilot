// ============================================
// Grid AutoPilot - Comprehensive Type Definitions
// ============================================

// ============================================
// Common Types
// ============================================

export type TaskStatus = "pending" | "running" | "completed" | "failed" | "awaiting_approval" | "cancelled";
export type RiskLevel = "low" | "medium" | "high" | "critical";
export type AgentType = "scheduling" | "diagnosis" | "decision" | "execution";
export * from "./execution";
export type AlarmSeverity = "critical" | "major" | "minor" | "warning" | "info";
export type ServiceStatus = "online" | "offline" | "degraded" | "unknown";
export type Platform = "gmcp" | "isdp" | "fcds";

// Model Forge types
export * from "./modelForge";

export interface TimeRange {
  start: string;
  end: string;
}

export interface Pagination {
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
}

export interface ApiResponse<T> {
  data: T;
  success: boolean;
  message?: string;
  timestamp: string;
}

export interface PaginatedResponse<T> extends ApiResponse<T[]> {
  pagination: Pagination;
}

// ============================================
// Service Health & Status
// ============================================

export interface ServiceHealth {
  id: string;
  name: string;
  platform: Platform;
  status: ServiceStatus;
  uptime: number;
  lastCheck: string;
  responseTime: number;
  errorRate: number;
  version: string;
  endpoint: string;
  metrics?: ServiceMetrics;
}

export interface ServiceMetrics {
  requestsPerSecond: number;
  avgLatency: number;
  p99Latency: number;
  errorCount: number;
  activeConnections: number;
  memoryUsage: number;
  cpuUsage: number;
}

export interface SystemMetrics {
  activeAgents: number;
  pendingTasks: number;
  completedToday: number;
  alertCount: number;
  systemHealth: number;
  avgResponseTime: number;
  servicesOnline: number;
  servicesTotal: number;
}

// ============================================
// GMCP Platform Types
// ============================================

// Data Ingestion
export interface DataSource {
  id: string;
  name: string;
  type: "scada" | "pmu" | "ems" | "dms" | "oms";
  protocol: "iec104" | "iec61850" | "dnp3" | "modbus";
  status: "active" | "inactive" | "error";
  endpoint: string;
  lastDataTime: string;
  dataPointsPerSecond: number;
  errorCount: number;
  config: Record<string, unknown>;
}

// Time Series
export interface TimeSeriesData {
  deviceId: string;
  measurementType: string;
  timestamps: string[];
  values: number[];
  unit: string;
}

export interface TimeSeriesAnalysis {
  features: StatisticalFeatures;
  anomalies: AnomalyResult[];
  trend: TrendInfo;
}

export interface StatisticalFeatures {
  mean: number;
  std: number;
  min: number;
  max: number;
  skewness: number;
  kurtosis: number;
  percentiles: Record<string, number>;
}

export interface AnomalyResult {
  timestamp: string;
  value: number;
  score: number;
  type: "spike" | "dip" | "drift" | "pattern";
  severity: AlarmSeverity;
}

export interface TrendInfo {
  direction: "up" | "down" | "stable";
  slope: number;
  confidence: number;
}

// Topology
export interface TopologyNode {
  id: string;
  type: "substation" | "busbar" | "transformer" | "line" | "switch" | "load" | "generator";
  name: string;
  voltageLevel: string;
  status: "normal" | "fault" | "maintenance" | "unknown";
  position: { x: number; y: number };
  properties: Record<string, unknown>;
}

export interface TopologyEdge {
  id: string;
  source: string;
  target: string;
  type: "connected" | "protected_by" | "controlled_by" | "feeds";
  status: "closed" | "open" | "unknown";
  properties: Record<string, unknown>;
}

export interface TopologyGraph {
  nodes: TopologyNode[];
  edges: TopologyEdge[];
  timestamp: string;
}

// Knowledge Graph
export interface KnowledgeEntity {
  id: string;
  type: string;
  name: string;
  properties: Record<string, unknown>;
  createdAt: string;
  updatedAt: string;
}

export interface KnowledgeRelation {
  id: string;
  sourceId: string;
  targetId: string;
  type: string;
  properties: Record<string, unknown>;
}

export interface KnowledgeQueryResult {
  entities: KnowledgeEntity[];
  relations: KnowledgeRelation[];
  executionTime: number;
}

// Consistency Check
export interface ConsistencyCheckResult {
  isConsistent: boolean;
  discrepancies: Discrepancy[];
  checkedAt: string;
  confidence: number;
}

export interface Discrepancy {
  id: string;
  type: "topology_mismatch" | "state_mismatch" | "missing_entity" | "orphan_relation";
  severity: AlarmSeverity;
  description: string;
  affectedEntities: string[];
  suggestedFix?: string;
}

// ============================================
// ISDP Platform Types
// ============================================

// LLM Engine
export interface LLMTemplate {
  name: string;
  description: string;
  template: string;
  variables: string[];
  category: "diagnosis" | "scheduling" | "ticket" | "general";
}

export interface TokenUsage {
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
}

export interface ChatMessage {
  role: "system" | "user" | "assistant";
  content: string;
  timestamp?: string;
  usage?: TokenUsage;
}

export interface ChatCompletion {
  id: string;
  choices: Array<{
    message: ChatMessage;
    finishReason: string;
  }>;
  usage: {
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  };
}

// Scheduling
export interface SchedulingTask {
  id: string;
  name: string;
  description: string;
  status: TaskStatus;
  priority: number;
  createdAt: string;
  scheduledAt?: string;
  estimatedDuration: number;
  affectedEquipment: string[];
  riskLevel: RiskLevel;
  aiConfidence: number;
  requiresApproval: boolean;
  constraints?: SchedulingConstraint[];
  steps?: SchedulingStep[];
}

export interface SchedulingConstraint {
  id: string;
  type: "time" | "resource" | "safety" | "dependency";
  description: string;
  satisfied: boolean;
}

export interface SchedulingStep {
  id: string;
  order: number;
  action: string;
  target: string;
  status: TaskStatus;
  startTime?: string;
  endTime?: string;
}

export interface SchedulingPlan {
  id: string;
  name: string;
  tasks: SchedulingTask[];
  createdAt: string;
  status: "draft" | "pending" | "approved" | "executing" | "completed" | "cancelled";
  totalDuration: number;
  riskAssessment: RiskAssessment;
}

// Retrieval / RAG
export interface SearchResult {
  id: string;
  content: string;
  score: number;
  source: string;
  metadata: Record<string, unknown>;
}

export interface RAGResponse {
  answer: string;
  sources: SearchResult[];
  confidence: number;
}

// Risk Check
export interface RiskAssessment {
  id: string;
  overallRisk: RiskLevel;
  score: number;
  factors: RiskFactor[];
  recommendations: string[];
  checkedAt: string;
}

export interface RiskFactor {
  name: string;
  category: "safety" | "operational" | "equipment" | "environmental";
  level: RiskLevel;
  score: number;
  description: string;
}

export interface PowerFlowResult {
  converged: boolean;
  iterations: number;
  maxMismatch: number;
  busResults: BusResult[];
  branchResults: BranchResult[];
}

export interface BusResult {
  busId: string;
  voltage: number;
  angle: number;
  pLoad: number;
  qLoad: number;
  pGen: number;
  qGen: number;
}

export interface BranchResult {
  branchId: string;
  fromBus: string;
  toBus: string;
  pFlow: number;
  qFlow: number;
  loading: number;
}

export interface ContingencyResult {
  contingencyId: string;
  description: string;
  severity: RiskLevel;
  violations: Violation[];
  loadingChanges: LoadingChange[];
}

export interface Violation {
  type: "voltage" | "thermal" | "stability";
  element: string;
  value: number;
  limit: number;
  severity: AlarmSeverity;
}

export interface LoadingChange {
  branchId: string;
  beforeLoading: number;
  afterLoading: number;
  change: number;
}

// Ticket Generation
export interface TicketTemplate {
  type: "work_ticket" | "switching_order" | "operation_ticket";
  name: string;
  description: string;
  fields: TicketField[];
}

export interface TicketField {
  name: string;
  type: "text" | "number" | "date" | "select" | "multiselect";
  required: boolean;
  options?: string[];
  validation?: string;
}

export interface GeneratedTicket {
  id: string;
  type: string;
  title: string;
  content: string;
  status: "draft" | "pending_review" | "approved" | "rejected" | "executed";
  createdAt: string;
  createdBy: string;
  approvedBy?: string;
  approvedAt?: string;
  metadata: Record<string, unknown>;
}

// ============================================
// FCDS Platform Types
// ============================================

// Alarm Fusion
export interface Alarm {
  id: string;
  deviceId: string;
  deviceName: string;
  alarmType: string;
  severity: AlarmSeverity;
  description: string;
  timestamp: string;
  acknowledged: boolean;
  acknowledgedBy?: string;
  acknowledgedAt?: string;
  resolved: boolean;
  resolvedAt?: string;
  correlationId?: string;
  metadata: Record<string, unknown>;
}

export interface AlarmGroup {
  id: string;
  alarms: Alarm[];
  pattern?: string;
  rootCause?: string;
  severity: AlarmSeverity;
  createdAt: string;
  status: "active" | "investigating" | "resolved";
}

export interface CEPPattern {
  id: string;
  name: string;
  description: string;
  pattern: string;
  enabled: boolean;
  matchCount: number;
  lastMatch?: string;
}

export interface CEPMatch {
  id: string;
  patternId: string;
  patternName: string;
  matchedAlarms: string[];
  outputEvent: Record<string, unknown>;
  timestamp: string;
}

// Diagnosis
export interface FaultDiagnosis {
  id: string;
  faultType: string;
  location: string;
  severity: RiskLevel;
  detectedAt: string;
  affectedArea: string[];
  rootCause: string;
  confidence: number;
  suggestedActions: string[];
  status: "detected" | "analyzing" | "diagnosed" | "resolved";
  diagnosticChain: DiagnosticStep[];
}

export interface DiagnosticStep {
  step: number;
  analysis: string;
  evidence: string[];
  confidence: number;
  timestamp: string;
}

export interface FaultLocation {
  elementId: string;
  elementType: string;
  probability: number;
  evidence: string[];
}

// Situation Awareness
export interface SituationStatus {
  timestamp: string;
  overallHealth: number;
  riskLevel: RiskLevel;
  activeAlarms: number;
  criticalElements: string[];
  predictions: SituationPrediction[];
}

export interface SituationPrediction {
  timeHorizon: string;
  riskLevel: RiskLevel;
  probability: number;
  affectedAreas: string[];
  suggestedActions: string[];
}

// Decision
export interface Decision {
  id: string;
  type: "fault_handling" | "load_shedding" | "restoration" | "switching";
  description: string;
  actions: DecisionAction[];
  expectedOutcome: string;
  riskAssessment: RiskAssessment;
  confidence: number;
  createdAt: string;
  status: "proposed" | "validated" | "approved" | "executing" | "completed" | "rejected";
}

export interface DecisionAction {
  id: string;
  order: number;
  type: string;
  target: string;
  description: string;
  parameters: Record<string, unknown>;
  status: TaskStatus;
  result?: string;
}

export interface DecisionExplanation {
  id: string;
  decisionId: string;
  summary: string;
  reasoning: ReasoningStep[];
  factors: DecisionFactor[];
  alternatives: Alternative[];
  confidence: number;
}

export interface ReasoningStep {
  step: number;
  description: string;
  evidence: string[];
  confidence: number;
}

export interface DecisionFactor {
  name: string;
  impact: "positive" | "negative" | "neutral";
  weight: number;
  description: string;
}

export interface Alternative {
  id: string;
  description: string;
  pros: string[];
  cons: string[];
  score: number;
}

// ============================================
// Agent Types
// ============================================

export interface AgentExecution {
  id: string;
  agentType: AgentType;
  taskId: string;
  status: "idle" | "thinking" | "executing" | "waiting" | "completed" | "error";
  currentStep: string;
  progress: number;
  startedAt: string;
  completedAt?: string;
  logs: AgentLog[];
  toolCalls: ToolCall[];
}

export interface AgentLog {
  timestamp: string;
  level: "info" | "warning" | "error" | "debug";
  message: string;
}

export interface ToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: unknown;
  status: "pending" | "running" | "success" | "failed";
  duration?: number;
  startedAt?: string;
  completedAt?: string;
}

export interface AgentSession {
  id: string;
  agentType: AgentType;
  status: "active" | "paused" | "completed" | "failed";
  startedAt: string;
  lastActivity: string;
  iterations: number;
  messages: ChatMessage[];
}

// ============================================
// WebSocket Message Types
// ============================================

export interface WSMessage<T = unknown> {
  type: string;
  data: T;
  timestamp: string;
}

export interface WSAlarmMessage extends WSMessage<Alarm> {
  type: "alarm";
}

export interface WSPatternMatchMessage extends WSMessage<CEPMatch> {
  type: "pattern_match";
}

export interface WSStormMessage extends WSMessage<{
  status: "started" | "ongoing" | "ended";
  alarmCount: number;
  durationSeconds: number;
  affectedDevices: string[];
}> {
  type: "storm";
}

export interface WSMetricsMessage extends WSMessage<ServiceMetrics> {
  type: "metrics";
}

// ============================================
// Navigation & Routing
// ============================================

export interface NavItem {
  id: string;
  label: string;
  labelZh: string;
  icon: string;
  path: string;
  platform?: Platform;
  children?: NavItem[];
  badge?: number;
  badgeType?: "info" | "warning" | "danger";
  /** Required permissions to view this nav item (user needs ANY of these) */
  requiredPermissions?: string[];
  /** Required permissions to view this nav item (user needs ALL of these) */
  requiredAllPermissions?: string[];
  /** Required roles to view this nav item */
  requiredRoles?: string[];
}

export interface Breadcrumb {
  label: string;
  path?: string;
}

// ============================================
// UI State Types
// ============================================

export interface FilterState {
  search: string;
  status: string[];
  severity: AlarmSeverity[];
  timeRange: TimeRange | null;
  platform: Platform[];
}

export interface SortState {
  field: string;
  direction: "asc" | "desc";
}

export interface TableState {
  filters: FilterState;
  sort: SortState;
  pagination: Omit<Pagination, "total" | "totalPages">;
}

// ============================================
// Re-export Digital Twin Types (excluding conflicting names)
// ============================================

// Note: TopologyEdge and WSMessage are NOT re-exported from digitalTwin.ts
// because they conflict with the main platform types defined above.
// Use DigitalTwinEdge and DigitalTwinWSMessage explicitly when needed.
export {
  // Equipment types
  type EquipmentType,
  type EquipmentStatus,
  type VoltageLevel,
  type Vector3,
  type EquipmentMeasurements,
  type EquipmentState,
  type PowerFlowData,
  // Digital Twin specific topology (renamed to avoid conflict)
  type DigitalTwinEdge,
  type DigitalTwinWSMessage,
  // Scenario types
  type ScenarioEventType,
  type ScenarioEvent,
  type Scenario,
  // View settings
  type ViewSettings,
  // Playback
  type PlaybackStatus,
  type PlaybackState,
  isPlaying,
  isPaused,
  isStopped,
  // WebSocket message subtypes (these don't conflict)
  type WSEquipmentUpdate,
  type WSPowerFlowUpdate,
  type WSTopologyChange,
  type WSFaultAlert,
  type WSScenarioEvent,
  type WSPlaybackUpdate,
  // API response types
  type DigitalTwinInitResponse,
  type ScenarioListResponse,
  type EquipmentDetailResponse,
  // Camera presets
  type CameraPreset,
  CAMERA_PRESETS,
  // Status colors
  STATUS_COLORS,
  VOLTAGE_COLORS,
  // Event injection
  type EventInjection,
} from "./digitalTwin";

// ============================================
// LLM Configuration Types
// ============================================

export * from "./llm";
