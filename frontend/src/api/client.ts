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

// Import new HttpClient infrastructure
import { httpClient, ApiError } from "../core/http";
import { serviceAwareClient, isServiceAvailable, SERVICE_STATUS, serviceAwareRequest, type ServiceAwareRequestConfig } from "../core/http/serviceAwareClient";
import type { RequestConfig as HttpRequestConfig } from "../core/http";

// ============================================
// Configuration
// ============================================

const API_BASE = "/api";

// ============================================
// HTTP Client
// ============================================

// Legacy RequestConfig interface for backwards compatibility
interface RequestConfig extends RequestInit {
  timeout?: number;
  params?: Record<string, string | number | boolean | undefined>;
}

// Export ApiError for backwards compatibility
export { ApiError };

/**
 * Internal request function with service awareness
 * For most API calls, use service-aware client to handle unimplemented services gracefully
 */
async function request<T>(
  endpoint: string,
  config: RequestConfig = {},
  serviceKey?: string
): Promise<T> {
  const { timeout, params, method = "GET", body, headers, ...rest } = config;

  // Build service-aware config
  const httpConfig: ServiceAwareRequestConfig = {
    timeout,
    params: params as Record<string, string | number | boolean | undefined>,
    headers: headers as Record<string, string>,
    method: method as 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH',
    serviceKey,
    enableFallback: serviceKey ? !isServiceAvailable(serviceKey as keyof typeof SERVICE_STATUS) : false,
    ...rest,
  };

  // Parse body if needed
  if (body && method !== "GET" && method !== "DELETE") {
    httpConfig.body = typeof body === "string" ? JSON.parse(body) : body;
  }

  // Use service-aware client
  return serviceAwareRequest<T>(endpoint, httpConfig);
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
// GMCP API - Data Ingestion (NOT IMPLEMENTED)
// ============================================

export const dataIngestionApi = {
  getSources: () =>
    request<DataSource[]>("/gmcp/data-ingestion/api/v1/sources", {}, 'gmcpDataIngestion'),
  getSource: (sourceId: string) =>
    request<DataSource>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}`, {}, 'gmcpDataIngestion'),
  startSource: (sourceId: string) =>
    request<void>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}/start`, {
      method: "POST",
    }, 'gmcpDataIngestion'),
  stopSource: (sourceId: string) =>
    request<void>(`/gmcp/data-ingestion/api/v1/sources/${sourceId}/stop`, {
      method: "POST",
    }, 'gmcpDataIngestion'),
  getHealth: () =>
    request<{ status: string; uptime: number }>("/gmcp/data-ingestion/health", {}, 'gmcpDataIngestion'),
  getMetrics: () =>
    request<Record<string, number>>("/gmcp/data-ingestion/metrics", {}, 'gmcpDataIngestion'),
};

// ============================================
// GMCP API - Time Series (NOT IMPLEMENTED)
// ============================================

export const timeSeriesApi = {
  analyze: (data: TimeSeriesData) =>
    request<TimeSeriesAnalysis>("/gmcp/time-series/api/v1/analyze", {
      method: "POST",
      body: JSON.stringify(data),
    }, 'gmcpTimeSeries'),
  extractFeatures: (data: TimeSeriesData) =>
    request<{ features: Record<string, number> }>(
      "/gmcp/time-series/api/v1/features",
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    , 'gmcpTimeSeries'),
  detectAnomalies: (data: TimeSeriesData) =>
    request<{ anomalies: TimeSeriesAnalysis["anomalies"] }>(
      "/gmcp/time-series/api/v1/anomalies",
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    , 'gmcpTimeSeries'),
  getConfig: () =>
    request<Record<string, unknown>>("/gmcp/time-series/api/v1/config", {}, 'gmcpTimeSeries'),
};

// ============================================
// GMCP API - Topology (NOT IMPLEMENTED)
// ============================================

export const topologyApi = {
  analyze: (graph: TopologyGraph) =>
    request<{ analysis: Record<string, unknown> }>(
      "/gmcp/topology/api/v1/analyze",
      {
        method: "POST",
        body: JSON.stringify(graph),
      }
    , 'gmcpTopology'),
  getEmbeddings: (graph: TopologyGraph) =>
    request<{ embeddings: number[][] }>("/gmcp/topology/api/v1/embeddings", {
      method: "POST",
      body: JSON.stringify(graph),
    }, 'gmcpTopology'),
  predictLinks: (graph: TopologyGraph) =>
    request<{ predictions: Array<{ source: string; target: string; probability: number }> }>(
      "/gmcp/topology/api/v1/predict-links",
      {
        method: "POST",
        body: JSON.stringify(graph),
      }
    , 'gmcpTopology'),
  getNodeTypes: () =>
    request<string[]>("/gmcp/topology/api/v1/node-types", {}, 'gmcpTopology'),
};

// ============================================
// GMCP API - Knowledge Graph (NOT IMPLEMENTED)
// ============================================

export const knowledgeApi = {
  createEntity: (entity: Omit<KnowledgeEntity, "id" | "createdAt" | "updatedAt">) =>
    request<KnowledgeEntity>("/gmcp/knowledge/api/v1/entities", {
      method: "POST",
      body: JSON.stringify(entity),
    }, 'gmcpKnowledge'),
  getEntity: (entityId: string) =>
    request<KnowledgeEntity>(`/gmcp/knowledge/api/v1/entities/${entityId}`, {}, 'gmcpKnowledge'),
  deleteEntity: (entityId: string) =>
    request<void>(`/gmcp/knowledge/api/v1/entities/${entityId}`, {
      method: "DELETE",
    }, 'gmcpKnowledge'),
  createRelation: (relation: Omit<KnowledgeRelation, "id">) =>
    request<KnowledgeRelation>("/gmcp/knowledge/api/v1/relations", {
      method: "POST",
      body: JSON.stringify(relation),
    }, 'gmcpKnowledge'),
  query: (cypherQuery: string) =>
    request<KnowledgeQueryResult>("/gmcp/knowledge/api/v1/query", {
      method: "POST",
      body: JSON.stringify({ query: cypherQuery }),
    }, 'gmcpKnowledge'),
  reason: (params: { startEntity: string; goalEntity?: string; maxDepth?: number }) =>
    request<{ paths: Array<{ entities: string[]; relations: string[] }> }>(
      "/gmcp/knowledge/api/v1/reason",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    , 'gmcpKnowledge'),
  getOntology: () =>
    request<{ nodeTypes: string[]; relationTypes: string[] }>(
      "/gmcp/knowledge/api/v1/ontology"
    , {}, 'gmcpKnowledge'),
  getStats: () =>
    request<{ entityCount: number; relationCount: number }>(
      "/gmcp/knowledge/api/v1/stats"
    , {}, 'gmcpKnowledge'),
};

// ============================================
// GMCP API - Consistency (NOT IMPLEMENTED)
// ============================================

export const consistencyApi = {
  validate: (params: { topologyId: string; realTimeState: Record<string, unknown> }) =>
    request<ConsistencyCheckResult>("/gmcp/consistency/api/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'gmcpConsistency'),
  correct: (params: { discrepancyId: string; action: string }) =>
    request<{ success: boolean; message: string }>(
      "/gmcp/consistency/api/v1/correct",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    , 'gmcpConsistency'),
  getDiscrepancyTypes: () =>
    request<string[]>("/gmcp/consistency/api/v1/discrepancy-types", {}, 'gmcpConsistency'),
};

// ============================================
// ISDP API - Chat Sessions
// ============================================

export interface ChatSession {
  id: string;
  userId: string;
  title: string;
  contextData?: Record<string, unknown>;
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatSessionMessage {
  id: string;
  sessionId: string;
  role: "user" | "assistant" | "system";
  content: string;
  tokensUsed?: number;
  latencyMs?: number;
  metadata?: Record<string, unknown>;
  createdAt: string;
}

export const chatSessionApi = {
  // Create a new chat session
  createSession: (params: { userId: string; title?: string; context?: Record<string, unknown> }) =>
    request<ChatSession>("/v1/chat/sessions", {
      method: "POST",
      body: JSON.stringify({
        user_id: params.userId,
        title: params.title,
        context: params.context,
      }),
    }),

  // List chat sessions for a user
  listSessions: (userId: string, page = 1, pageSize = 20) =>
    request<{ sessions: ChatSession[]; total: number; page: number; pageSize: number }>(
      "/v1/chat/sessions",
      { params: { user_id: userId, page, page_size: pageSize } }
    ),

  // Get a specific session
  getSession: (sessionId: string) =>
    request<ChatSession>(`/v1/chat/sessions/${sessionId}`),

  // Update session title or context
  updateSession: (sessionId: string, params: { title?: string; context?: Record<string, unknown> }) =>
    request<ChatSession>(`/v1/chat/sessions/${sessionId}`, {
      method: "PATCH",
      body: JSON.stringify(params),
    }),

  // Delete a session
  deleteSession: (sessionId: string) =>
    request<void>(`/v1/chat/sessions/${sessionId}`, { method: "DELETE" }),

  // Get messages for a session
  getMessages: (sessionId: string, page = 1, pageSize = 50) =>
    request<{ messages: ChatSessionMessage[]; total: number }>(`/v1/chat/sessions/${sessionId}/messages`, {
      params: { page, page_size: pageSize },
    }),

  // Send a message in a session (streaming)
  sendMessage: async (
    sessionId: string,
    content: string,
    onChunk: (content: string) => void,
    onComplete: (message: ChatSessionMessage) => void,
    onError: (error: Error) => void,
    signal?: AbortSignal
  ): Promise<void> => {
    try {
      const res = await fetch(`${API_BASE}/v1/chat/sessions/${sessionId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, stream: true }),
        signal,
      });

      if (!res.ok || !res.body) {
        onError(new Error("Failed to send message"));
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let fullContent = "";
      let lineBuffer = ""; // Buffer for incomplete lines from network chunking

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // Append new data to buffer and split into lines
        lineBuffer += decoder.decode(value, { stream: true });
        const lines = lineBuffer.split("\n");
        // Keep the last potentially incomplete line in buffer
        lineBuffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data || data === "[DONE]") continue;

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              onError(new Error(parsed.error));
              return;
            }
            if (parsed.content) {
              fullContent += parsed.content;
              onChunk(parsed.content);
            }
            if (parsed.message) {
              onComplete(parsed.message);
              return;
            }
          } catch {
            // Skip malformed JSON
          }
        }
      }
    } catch (error) {
      // Don't report abort errors as they are intentional cancellations
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      onError(error as Error);
    }
  },
};

// ============================================
// ISDP API - LLM Engine
// ============================================

// LLM Provider types
export type LLMProvider =
  | "legacy"
  | "vllm"
  | "openai"
  | "anthropic"
  | "azure_openai"
  | "openai_compatible"
  | "openrouter"
  | "ollama"
  | "deepseek"
  | "kimi"
  | "minimax";

export interface LLMProviderInfo {
  id: LLMProvider;
  name: string;
  description: string;
  models: Array<{ id: string; name: string; contextLength?: number }>;
  isConfigured: boolean;
}

export interface LLMConfig {
  provider: LLMProvider;
  model: string;
  temperature?: number;
  maxTokens?: number;
}

export const llmApi = {
  chat: (params: { messages: ChatMessage[]; model?: string; stream?: boolean; provider?: LLMProvider }) =>
    request<ChatCompletion>("/isdp/llm/v1/chat/completions", {
      method: "POST",
      body: JSON.stringify(params),
    }),

  // Token usage info from streaming
  TokenUsage: {} as { promptTokens?: number; completionTokens?: number; totalTokens?: number },

  // Streaming chat with callback
  chatStream: async (
    params: {
      messages: Array<{ role: string; content: string }>;
      model?: string;
      provider?: LLMProvider;
      temperature?: number;
      max_tokens?: number;
    },
    onChunk: (content: string) => void,
    onComplete: (usage?: { promptTokens: number; completionTokens: number; totalTokens: number }) => void,
    onError: (error: Error) => void,
    signal?: AbortSignal
  ): Promise<void> => {
    try {
      const res = await fetch(`${API_BASE}/isdp/llm/v1/chat/completions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: params.messages,
          model: params.model,
          provider: params.provider,
          temperature: params.temperature,
          max_tokens: params.max_tokens,
          stream: true,
        }),
        signal,
      });

      if (!res.ok || !res.body) {
        onError(new Error("Failed to stream message"));
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let usage: { promptTokens: number; completionTokens: number; totalTokens: number } | undefined;
      let lineBuffer = ""; // Buffer for incomplete lines from network chunking

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // Append new data to buffer and split into lines
        lineBuffer += decoder.decode(value, { stream: true });
        const lines = lineBuffer.split("\n");
        // Keep the last potentially incomplete line in buffer
        lineBuffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data || data === "[DONE]") {
            if (data === "[DONE]") {
              onComplete(usage);
              return;
            }
            continue;
          }

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              onError(new Error(parsed.error));
              return;
            }

            // Capture usage info if present (some providers send it with chunks)
            if (parsed.usage) {
              usage = {
                promptTokens: parsed.usage.prompt_tokens ?? parsed.usage.promptTokens ?? 0,
                completionTokens: parsed.usage.completion_tokens ?? parsed.usage.completionTokens ?? 0,
                totalTokens: parsed.usage.total_tokens ?? parsed.usage.totalTokens ?? 0,
              };
            }

            const content = parsed.choices?.[0]?.delta?.content;
            if (content) {
              onChunk(content);
            }
          } catch {
            // Skip malformed JSON
          }
        }
      }
      onComplete(usage);
    } catch (error) {
      // Don't report abort errors as they are intentional cancellations
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      onError(error as Error);
    }
  },

  complete: (params: { prompt: string; model?: string; maxTokens?: number; provider?: LLMProvider }) =>
    request<{ text: string }>("/isdp/llm/v1/completions", {
      method: "POST",
      body: JSON.stringify(params),
    }),

  // List available providers
  listProviders: () =>
    request<{ providers: LLMProviderInfo[] }>("/isdp/llm/v1/providers"),

  // List models for a specific provider
  listModels: (provider?: LLMProvider) =>
    request<{ models: Array<{ id: string; name: string; contextLength?: number }> }>(
      "/isdp/llm/v1/models",
      { params: provider ? { provider } : undefined }
    ),

  // Get current LLM configuration
  getConfig: () =>
    request<LLMConfig>("/isdp/llm/v1/config"),

  // Update LLM configuration (runtime)
  updateConfig: (config: Partial<LLMConfig>) =>
    request<LLMConfig>("/isdp/llm/v1/config", {
      method: "PATCH",
      body: JSON.stringify(config),
    }),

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

  // Ollama-specific endpoints
  ollamaStatus: () =>
    request<{
      status: "online" | "offline" | "error";
      base_url?: string;
      installed_models?: number;
      running_models?: string[];
      message?: string;
    }>("/isdp/llm/v1/ollama/status"),

  /**
   * Dynamically fetch models from a provider's API
   * Supports: openrouter, ollama, vllm
   */
  fetchProviderModels: (
    providerId: LLMProvider,
    config: { apiKey?: string; baseUrl?: string }
  ) =>
    request<{
      provider: string;
      models: Array<{
        id: string;
        name: string;
        context_length: number;
        capabilities: string[];
        pricing?: { input: number; output: number; currency: string };
      }>;
      count: number;
      error?: string;
    }>(`/isdp/llm/v1/providers/${providerId}/models`, {
      method: "POST",
      body: JSON.stringify({
        api_key: config.apiKey,
        base_url: config.baseUrl,
      }),
    }),

  // Pull/download an Ollama model with streaming progress
  ollamaPull: async (
    model: string,
    onProgress: (progress: { status: string; completed?: number; total?: number }) => void,
    onComplete: () => void,
    onError: (error: Error) => void
  ): Promise<void> => {
    try {
      const res = await fetch(`${API_BASE}/isdp/llm/v1/ollama/pull`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model }),
      });

      if (!res.ok || !res.body) {
        onError(new Error("Failed to start model download"));
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let lineBuffer = ""; // Buffer for incomplete lines from network chunking

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // Append new data to buffer and split into lines
        lineBuffer += decoder.decode(value, { stream: true });
        const lines = lineBuffer.split("\n");
        // Keep the last potentially incomplete line in buffer
        lineBuffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data) continue;

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              onError(new Error(parsed.error));
              return;
            }
            onProgress(parsed);
            if (parsed.status === "success") {
              onComplete();
              return;
            }
          } catch {
            // Skip malformed JSON
          }
        }
      }
      onComplete();
    } catch (error) {
      onError(error as Error);
    }
  },
};

// ============================================
// ISDP API - Scheduling (NOT IMPLEMENTED)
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
    }, 'isdpScheduling'),
  validatePlan: (planId: string) =>
    request<{ valid: boolean; violations: string[] }>("/isdp/scheduling/v1/validate", {
      method: "POST",
      body: JSON.stringify({ planId }),
    }, 'isdpScheduling'),
  listPlans: (params?: { page?: number; pageSize?: number; status?: string }) =>
    request<{ plans: SchedulingPlan[]; total: number }>("/isdp/scheduling/v1/plans", {
      params,
    }, 'isdpScheduling'),
  getPlan: (planId: string) =>
    request<SchedulingPlan>(`/isdp/scheduling/v1/plans/${planId}`, {}, 'isdpScheduling'),
  deletePlan: (planId: string) =>
    request<void>(`/isdp/scheduling/v1/plans/${planId}`, { method: "DELETE" }, 'isdpScheduling'),
  getOperations: () =>
    request<string[]>("/isdp/scheduling/v1/operations", {}, 'isdpScheduling'),
  getConstraints: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/scheduling/v1/constraints"
    , {}, 'isdpScheduling'),
  getAgentSession: (sessionId: string) =>
    request<{ session: Record<string, unknown> }>(
      `/isdp/scheduling/v1/agent/sessions/${sessionId}`
    , {}, 'isdpScheduling'),
};

// ============================================
// ISDP API - Retrieval (NOT IMPLEMENTED)
// ============================================

export const retrievalApi = {
  index: (params: { content: string; metadata?: Record<string, unknown> }) =>
    request<{ id: string }>("/isdp/retrieval/v1/index", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRetrieval'),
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
    }, 'isdpRetrieval');
  },
  search: (params: { query: string; topK?: number; collection?: string }) =>
    request<{ results: SearchResult[] }>("/isdp/retrieval/v1/search", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRetrieval'),
  rag: (params: { query: string; collection?: string; topK?: number }) =>
    request<RAGResponse>("/isdp/retrieval/v1/rag", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRetrieval'),
  getCollectionStats: (collectionName: string) =>
    request<{ count: number; size: number }>(
      `/isdp/retrieval/v1/collections/${collectionName}/stats`
    , {}, 'isdpRetrieval'),
};

// ============================================
// ISDP API - Risk Check (NOT IMPLEMENTED)
// ============================================

export const riskApi = {
  powerFlow: (params: { networkData: Record<string, unknown> }) =>
    request<PowerFlowResult>("/isdp/risk/v1/power-flow", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRisk'),
  contingency: (params: { networkData: Record<string, unknown>; contingencies: string[] }) =>
    request<{ results: ContingencyResult[] }>("/isdp/risk/v1/contingency", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRisk'),
  assess: (params: { planId?: string; operations?: Array<Record<string, unknown>> }) =>
    request<RiskAssessment>("/isdp/risk/v1/risk-assessment", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpRisk'),
  safetyCheck: (params: { planId: string }) =>
    request<{ passed: boolean; violations: string[]; report: string }>(
      "/isdp/risk/v1/safety-check",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    , 'isdpRisk'),
  getSafetyRules: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/risk/v1/safety-rules"
    , {}, 'isdpRisk'),
};

// ============================================
// ISDP API - Ticket Generation (NOT IMPLEMENTED)
// ============================================

export const ticketApi = {
  listTemplates: () =>
    request<TicketTemplate[]>("/isdp/ticket/v1/templates", {}, 'isdpTicket'),
  getTemplate: (type: string) =>
    request<TicketTemplate>(`/isdp/ticket/v1/templates/${type}`, {}, 'isdpTicket'),
  generate: (params: {
    type: string;
    title: string;
    data: Record<string, unknown>;
  }) =>
    request<GeneratedTicket>("/isdp/ticket/v1/generate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpTicket'),
  render: (params: { ticketId: string; format?: "pdf" | "html" | "text" }) =>
    request<{ content: string; format: string }>("/isdp/ticket/v1/render", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpTicket'),
  validate: (params: { ticketId: string }) =>
    request<{ valid: boolean; errors: string[] }>("/isdp/ticket/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'isdpTicket'),
  getValidationRules: () =>
    request<Array<{ id: string; name: string; description: string }>>(
      "/isdp/ticket/v1/validation/rules"
    , {}, 'isdpTicket'),
};

// ============================================
// FCDS API - Alarm Fusion (NOT IMPLEMENTED)
// ============================================

export const alarmApi = {
  submit: (alarm: Omit<Alarm, "id" | "timestamp">) =>
    request<Alarm>("/fcds/alarm/v1/alarms", {
      method: "POST",
      body: JSON.stringify(alarm),
    }, 'fcdsAlarmFusion'),
  submitBatch: (alarms: Array<Omit<Alarm, "id" | "timestamp">>) =>
    request<Alarm[]>("/fcds/alarm/v1/alarms/batch", {
      method: "POST",
      body: JSON.stringify({ alarms }),
    }, 'fcdsAlarmFusion'),
  correlate: (params: { alarmIds: string[] }) =>
    request<{ correlationId: string; relatedAlarms: string[] }>(
      "/fcds/alarm/v1/correlate",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    , 'fcdsAlarmFusion'),
  getAggregated: (params?: { status?: string; severity?: string }) =>
    request<AlarmGroup[]>("/fcds/alarm/v1/aggregated", { params }, 'fcdsAlarmFusion'),
  getAggregatedGroup: (groupId: string) =>
    request<AlarmGroup>(`/fcds/alarm/v1/aggregated/${groupId}`, {}, 'fcdsAlarmFusion'),
  getCepPatterns: () =>
    request<CEPPattern[]>("/fcds/alarm/v1/cep/patterns", {}, 'fcdsAlarmFusion'),
  getCepMatches: (params?: { patternId?: string; limit?: number }) =>
    request<CEPMatch[]>("/fcds/alarm/v1/cep/matches", { params }, 'fcdsAlarmFusion'),
};

// ============================================
// FCDS API - Diagnosis (NOT IMPLEMENTED)
// ============================================

export const diagnosisApi = {
  diagnose: (params: { alarmIds: string[]; context?: Record<string, unknown> }) =>
    request<FaultDiagnosis>("/fcds/diagnosis/v1/diagnose", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'fcdsDiagnosis'),
  locate: (params: { faultType: string; affectedDevices: string[] }) =>
    request<{ locations: FaultLocation[] }>("/fcds/diagnosis/v1/locate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'fcdsDiagnosis'),
  getHistory: (params?: { page?: number; pageSize?: number; status?: string }) =>
    request<{ diagnoses: FaultDiagnosis[]; total: number }>(
      "/fcds/diagnosis/v1/history",
      { params }
    , 'fcdsDiagnosis'),
  getStatistics: () =>
    request<{
      totalDiagnoses: number;
      avgConfidence: number;
      byType: Record<string, number>;
      byStatus: Record<string, number>;
    }>("/fcds/diagnosis/v1/statistics", {}, 'fcdsDiagnosis'),
  updateOutcome: (diagnosisId: string, outcome: { correct: boolean; notes?: string }) =>
    request<void>(`/fcds/diagnosis/v1/history/${diagnosisId}/outcome`, {
      method: "POST",
      body: JSON.stringify(outcome),
    }, 'fcdsDiagnosis'),
};

// ============================================
// FCDS API - Situation Awareness (NOT IMPLEMENTED)
// ============================================

export const situationApi = {
  evaluate: (params: { topologySnapshot: Record<string, unknown>; measurements: Record<string, number> }) =>
    request<SituationStatus>("/fcds/situation/v1/evaluate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'fcdsSituation'),
  getStatus: () =>
    request<SituationStatus>("/fcds/situation/v1/status", {}, 'fcdsSituation'),
  predict: (params: { timeHorizon: string; scenario?: string }) =>
    request<{ predictions: SituationStatus["predictions"] }>(
      "/fcds/situation/v1/predict",
      {
        method: "POST",
        body: JSON.stringify(params),
      }
    , 'fcdsSituation'),
};

// ============================================
// FCDS API - Decision (NOT IMPLEMENTED)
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
    }, 'fcdsDecision'),
  validate: (params: { decisionId: string }) =>
    request<{ valid: boolean; issues: string[] }>("/fcds/decision/v1/validate", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'fcdsDecision'),
  explain: (params: { decisionId: string; detail?: "brief" | "full" }) =>
    request<DecisionExplanation>("/fcds/decision/v1/explain", {
      method: "POST",
      body: JSON.stringify(params),
    }, 'fcdsDecision'),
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
