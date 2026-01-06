// ============================================
// Grid AutoPilot - API Client
// ============================================

import type {
  ServiceHealth,
  DataSource,
  TimeSeriesData,
  TimeSeriesAnalysis,
  TopologyGraph,
  KnowledgeEntity,
  KnowledgeRelation,
  KnowledgeQueryResult,
  ConsistencyCheckResult,
  LLMTemplate,
  ChatMessage,
  ChatCompletion,
  SchedulingPlan,
  SearchResult,
  RAGResponse,
  RiskAssessment,
  PowerFlowResult,
  ContingencyResult,
  TicketTemplate,
  GeneratedTicket,
  Alarm,
  AlarmGroup,
  CEPPattern,
  CEPMatch,
  FaultDiagnosis,
  FaultLocation,
  SituationStatus,
  Decision,
  DecisionExplanation,
} from "../types";

// ============================================
// Configuration
// ============================================

const API_BASE = "/api";
const DEFAULT_TIMEOUT = 30000;

// ============================================
// HTTP Client
// ============================================

interface RequestConfig extends RequestInit {
  timeout?: number;
  params?: Record<string, string | number | boolean | undefined>;
}

class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    public data?: unknown
  ) {
    super(`API Error: ${status} ${statusText}`);
    this.name = "ApiError";
  }
}

async function request<T>(
  endpoint: string,
  config: RequestConfig = {}
): Promise<T> {
  const { timeout = DEFAULT_TIMEOUT, params, ...fetchConfig } = config;

  // Build URL with query params
  let url = `${API_BASE}${endpoint}`;
  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        searchParams.append(key, String(value));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += `?${queryString}`;
    }
  }

  // Create abort controller for timeout
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      ...fetchConfig,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...fetchConfig.headers,
      },
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      const errorData = await response.json().catch(() => null);
      throw new ApiError(response.status, response.statusText, errorData);
    }

    return response.json();
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error("Request timeout");
    }
    throw error;
  }
}

// ============================================
// Service Health API
// ============================================

export const healthApi = {
  getAll: () => request<ServiceHealth[]>("/health/services"),
  getService: (serviceId: string) =>
    request<ServiceHealth>(`/health/services/${serviceId}`),
  checkService: (serviceId: string) =>
    request<{ status: string; latency: number }>(`/health/check/${serviceId}`),
};

// ============================================
// GMCP API - Data Ingestion
// ============================================

export const dataIngestionApi = {
  getSources: () =>
    request<DataSource[]>("/gmcp/data-ingestion/api/v1/sources"),
  getSource: (sourceId: string) =>
    request<DataSource>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}`),
  startSource: (sourceId: string) =>
    request<void>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}/start`, {
      method: "POST",
    }),
  stopSource: (sourceId: string) =>
    request<void>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}/stop`, {
      method: "POST",
    }),
  getHealth: () =>
    request<{ status: string; uptime: number }>("/gmcp/data-ingestion/health"),
  getMetrics: () =>
    request<Record<string, number>>("/gmcp/data-ingestion/metrics"),
};

// ============================================
// GMCP API - Time Series
// ============================================

export const timeSeriesApi = {
  analyze: (data: TimeSeriesData) =>
    request<TimeSeriesAnalysis>("/gmcp/time-series/api/v1/analyze", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  extractFeatures: (data: TimeSeriesData) =>
    request<{ features: Record<string, number> }>(
      "/gmcp/time-series/api/v1/features",
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    ),
  detectAnomalies: (data: TimeSeriesData) =>
    request<{ anomalies: TimeSeriesAnalysis["anomalies"] }>(
      "/gmcp/time-series/api/v1/anomalies",
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    ),
  getConfig: () =>
    request<Record<string, unknown>>("/gmcp/time-series/api/v1/config"),
};

// ============================================
// GMCP API - Topology
// ============================================

export const topologyApi = {
  analyze: (graph: TopologyGraph) =>
    request<{ analysis: Record<string, unknown> }>(
      "/gmcp/topology/api/v1/analyze",
      {
        method: "POST",
        body: JSON.stringify(graph),
      }
    ),
  getEmbeddings: (graph: TopologyGraph) =>
    request<{ embeddings: number[][] }>("/gmcp/topology/api/v1/embeddings", {
      method: "POST",
      body: JSON.stringify(graph),
    }),
  predictLinks: (graph: TopologyGraph) =>
    request<{ predictions: Array<{ source: string; target: string; probability: number }> }>(
      "/gmcp/topology/api/v1/predict-links",
      {
        method: "POST",
        body: JSON.stringify(graph),
      }
    ),
  getNodeTypes: () =>
    request<string[]>("/gmcp/topology/api/v1/node-types"),
};

// ============================================
// GMCP API - Knowledge Graph
// ============================================

export const knowledgeApi = {
  createEntity: (entity: Omit<KnowledgeEntity, "id" | "createdAt" | "updatedAt">) =>
    request<KnowledgeEntity>("/gmcp/knowledge/api/v1/entities", {
      method: "POST",
      body: JSON.stringify(entity),
    }),
  getEntity: (entityId: string) =>
    request<KnowledgeEntity>(`/gmcp/knowledge/api/v1/entities/${entityId}`),
  deleteEntity: (entityId: string) =>
    request<void>(`/gmcp/knowledge/api/v1/entities/${entityId}`, {
      method: "DELETE",
    }),
  createRelation: (relation: Omit<KnowledgeRelation, "id">) =>
    request<KnowledgeRelation>("/gmcp/knowledge/api/v1/relations", {
      method: "POST",
      body: JSON.stringify(relation),
    }),
  query: (cypherQuery: string) =>
    request<KnowledgeQueryResult>("/gmcp/knowledge/api/v1/query", {
      method: "POST",
      body: JSON.stringify({ query: cypherQuery }),
    }),
  reason: (params: { startEntity: string; goalEntity?: string; maxDepth?: number }) =>
    request<{ paths: Array<{ entities: string[]; relations: string[] }> }>(
      "/gmcp/knowledge/api/v1/reason",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    ),
  getOntology: () =>
    request<{ nodeTypes: string[]; relationTypes: string[] }>(
      "/gmcp/knowledge/api/v1/ontology"
    ),
  getStats: () =>
    request<{ entityCount: number; relationCount: number }>(
      "/gmcp/knowledge/api/v1/stats"
    ),
};

// ============================================
// GMCP API - Consistency
// ============================================

export const consistencyApi = {
  validate: (params: { topologyId: string; realTimeState: Record<string, unknown> }) =>
    request<ConsistencyCheckResult>("/gmcp/consistency/api/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  correct: (params: { discrepancyId: string; action: string }) =>
    request<{ success: boolean; message: string }>(
      "/gmcp/consistency/api/v1/correct",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    ),
  getDiscrepancyTypes: () =>
    request<string[]>("/gmcp/consistency/api/v1/discrepancy-types"),
};

// ============================================
// ISDP API - LLM Engine
// ============================================

export const llmApi = {
  chat: (params: { messages: ChatMessage[]; model?: string; stream?: boolean }) =>
    request<ChatCompletion>("/isdp/llm/v1/chat/completions", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  complete: (params: { prompt: string; model?: string; maxTokens?: number }) =>
    request<{ text: string }>("/isdp/llm/v1/completions", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  listModels: () =>
    request<{ models: Array<{ id: string; name: string }> }>("/isdp/llm/v1/models"),
  listTemplates: () =>
    request<LLMTemplate[]>("/isdp/llm/api/v1/templates"),
  getTemplate: (name: string) =>
    request<LLMTemplate>(`/isdp/llm/api/v1/templates/${name}`),
  renderTemplate: (params: { templateName: string; variables: Record<string, string> }) =>
    request<{ rendered: string }>("/isdp/llm/api/v1/templates/render", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  parseJson: (response: string) =>
    request<Record<string, unknown>>("/isdp/llm/api/v1/parse/json", {
      method: "POST",
      body: JSON.stringify({ response }),
    }),
};

// ============================================
// ISDP API - Scheduling
// ============================================

export const schedulingApi = {
  createSchedule: (params: {
    name: string;
    description: string;
    operations: Array<{ type: string; target: string; parameters: Record<string, unknown> }>;
    useAgent?: boolean;
  }) =>
    request<SchedulingPlan>("/isdp/scheduling/v1/schedule", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  validatePlan: (planId: string) =>
    request<{ valid: boolean; violations: string[] }>("/isdp/scheduling/v1/validate", {
      method: "POST",
      body: JSON.stringify({ planId }),
    }),
  listPlans: (params?: { page?: number; pageSize?: number; status?: string }) =>
    request<{ plans: SchedulingPlan[]; total: number }>("/isdp/scheduling/v1/plans", {
      params,
    }),
  getPlan: (planId: string) =>
    request<SchedulingPlan>(`/isdp/scheduling/v1/plans/${planId}`),
  deletePlan: (planId: string) =>
    request<void>(`/isdp/scheduling/v1/plans/${planId}`, { method: "DELETE" }),
  getOperations: () =>
    request<string[]>("/isdp/scheduling/v1/operations"),
  getConstraints: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/scheduling/v1/constraints"
    ),
  getAgentSession: (sessionId: string) =>
    request<{ session: Record<string, unknown> }>(
      `/isdp/scheduling/v1/agent/sessions/${sessionId}`
    ),
};

// ============================================
// ISDP API - Retrieval
// ============================================

export const retrievalApi = {
  index: (params: { content: string; metadata?: Record<string, unknown> }) =>
    request<{ id: string }>("/isdp/retrieval/v1/index", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  indexFile: (file: File, metadata?: Record<string, unknown>) => {
    const formData = new FormData();
    formData.append("file", file);
    if (metadata) {
      formData.append("metadata", JSON.stringify(metadata));
    }
    return request<{ id: string }>("/isdp/retrieval/v1/index/file", {
      method: "POST",
      body: formData,
      headers: {}, // Let browser set Content-Type for FormData
    });
  },
  search: (params: { query: string; topK?: number; collection?: string }) =>
    request<{ results: SearchResult[] }>("/isdp/retrieval/v1/search", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  rag: (params: { query: string; collection?: string; topK?: number }) =>
    request<RAGResponse>("/isdp/retrieval/v1/rag", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  getCollectionStats: (collectionName: string) =>
    request<{ count: number; size: number }>(
      `/isdp/retrieval/v1/collections/${collectionName}/stats`
    ),
};

// ============================================
// ISDP API - Risk Check
// ============================================

export const riskApi = {
  powerFlow: (params: { networkData: Record<string, unknown> }) =>
    request<PowerFlowResult>("/isdp/risk/v1/power-flow", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  contingency: (params: { networkData: Record<string, unknown>; contingencies: string[] }) =>
    request<{ results: ContingencyResult[] }>("/isdp/risk/v1/contingency", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  assess: (params: { planId?: string; operations?: Array<Record<string, unknown>> }) =>
    request<RiskAssessment>("/isdp/risk/v1/risk-assessment", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  safetyCheck: (params: { planId: string }) =>
    request<{ passed: boolean; violations: string[]; report: string }>(
      "/isdp/risk/v1/safety-check",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    ),
  getSafetyRules: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/risk/v1/safety-rules"
    ),
};

// ============================================
// ISDP API - Ticket Generation
// ============================================

export const ticketApi = {
  listTemplates: () =>
    request<TicketTemplate[]>("/isdp/ticket/v1/templates"),
  getTemplate: (type: string) =>
    request<TicketTemplate>(`/isdp/ticket/v1/templates/${type}`),
  generate: (params: {
    type: string;
    title: string;
    data: Record<string, unknown>;
  }) =>
    request<GeneratedTicket>("/isdp/ticket/v1/generate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  render: (params: { ticketId: string; format?: "pdf" | "html" | "text" }) =>
    request<{ content: string; format: string }>("/isdp/ticket/v1/render", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  validate: (params: { ticketId: string }) =>
    request<{ valid: boolean; errors: string[] }>("/isdp/ticket/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  getValidationRules: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/ticket/v1/validation/rules"
    ),
};

// ============================================
// FCDS API - Alarm Fusion
// ============================================

export const alarmApi = {
  submit: (alarm: Omit<Alarm, "id" | "timestamp">) =>
    request<Alarm>("/fcds/alarm/v1/alarms", {
      method: "POST",
      body: JSON.stringify(alarm),
    }),
  submitBatch: (alarms: Array<Omit<Alarm, "id" | "timestamp">>) =>
    request<Alarm[]>("/fcds/alarm/v1/alarms/batch", {
      method: "POST",
      body: JSON.stringify({ alarms }),
    }),
  correlate: (params: { alarmIds: string[] }) =>
    request<{ correlationId: string; relatedAlarms: string[] }>(
      "/fcds/alarm/v1/correlate",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    ),
  getAggregated: (params?: { status?: string; severity?: string }) =>
    request<AlarmGroup[]>("/fcds/alarm/v1/aggregated", { params }),
  getAggregatedGroup: (groupId: string) =>
    request<AlarmGroup>(`/fcds/alarm/v1/aggregated/${groupId}`),
  getCepPatterns: () =>
    request<CEPPattern[]>("/fcds/alarm/v1/cep/patterns"),
  getCepMatches: (params?: { patternId?: string; limit?: number }) =>
    request<CEPMatch[]>("/fcds/alarm/v1/cep/matches", { params }),
};

// ============================================
// FCDS API - Diagnosis
// ============================================

export const diagnosisApi = {
  diagnose: (params: { alarmIds: string[]; context?: Record<string, unknown> }) =>
    request<FaultDiagnosis>("/fcds/diagnosis/v1/diagnose", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  locate: (params: { faultType: string; affectedDevices: string[] }) =>
    request<{ locations: FaultLocation[] }>("/fcds/diagnosis/v1/locate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  getHistory: (params?: { page?: number; pageSize?: number; status?: string }) =>
    request<{ diagnoses: FaultDiagnosis[]; total: number }>(
      "/fcds/diagnosis/v1/history",
      { params }
    ),
  getStatistics: () =>
    request<{
      totalDiagnoses: number;
      avgConfidence: number;
      byType: Record<string, number>;
      byStatus: Record<string, number>;
    }>("/fcds/diagnosis/v1/statistics"),
  updateOutcome: (diagnosisId: string, outcome: { correct: boolean; notes?: string }) =>
    request<void>(`/fcds/diagnosis/v1/history/${diagnosisId}/outcome`, {
      method: "POST",
      body: JSON.stringify(outcome),
    }),
};

// ============================================
// FCDS API - Situation Awareness
// ============================================

export const situationApi = {
  evaluate: (params: { topologySnapshot: Record<string, unknown>; measurements: Record<string, number> }) =>
    request<SituationStatus>("/fcds/situation/v1/evaluate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  getStatus: () =>
    request<SituationStatus>("/fcds/situation/v1/status"),
  predict: (params: { timeHorizon: string; scenario?: string }) =>
    request<{ predictions: SituationStatus["predictions"] }>(
      "/fcds/situation/v1/predict",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    ),
};

// ============================================
// FCDS API - Decision
// ============================================

export const decisionApi = {
  decide: (params: {
    situationId: string;
    faultDiagnosisId?: string;
    constraints?: Record<string, unknown>;
  }) =>
    request<Decision>("/fcds/decision/v1/decide", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  validate: (params: { decisionId: string }) =>
    request<{ valid: boolean; issues: string[] }>("/fcds/decision/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  explain: (params: { decisionId: string; detail?: "brief" | "full" }) =>
    request<DecisionExplanation>("/fcds/decision/v1/explain", {
      method: "POST",
      body: JSON.stringify(params),
    }),
};

// ============================================
// Export all APIs
// ============================================

export const api = {
  health: healthApi,
  gmcp: {
    dataIngestion: dataIngestionApi,
    timeSeries: timeSeriesApi,
    topology: topologyApi,
    knowledge: knowledgeApi,
    consistency: consistencyApi,
  },
  isdp: {
    llm: llmApi,
    scheduling: schedulingApi,
    retrieval: retrievalApi,
    risk: riskApi,
    ticket: ticketApi,
  },
  fcds: {
    alarm: alarmApi,
    diagnosis: diagnosisApi,
    situation: situationApi,
    decision: decisionApi,
  },
};

export default api;
