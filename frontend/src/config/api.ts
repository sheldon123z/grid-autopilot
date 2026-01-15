/**
 * Centralized API Configuration
 *
 * This module provides a single source of truth for all API endpoints,
 * timeouts, and configuration settings used across the frontend.
 */

// API Base URL from environment or default
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

// API Version
export const API_VERSION = 'v1';

/**
 * API Endpoints Configuration
 * All endpoint paths are relative to API_BASE_URL
 */
export const API_ENDPOINTS = {
  // ISDP - Intelligent Scheduling Decision Platform
  chat: {
    base: `/${API_VERSION}/chat`,
    sessions: `/${API_VERSION}/chat/sessions`,
    session: (sessionId: string) => `/${API_VERSION}/chat/sessions/${sessionId}`,
    messages: (sessionId: string) => `/${API_VERSION}/chat/sessions/${sessionId}/messages`,
  },

  llm: {
    base: '/isdp/llm',
    completions: '/isdp/llm/v1/chat/completions',
    providers: '/isdp/llm/v1/providers',
    providerModels: (provider: string) => `/isdp/llm/v1/providers/${provider}/models`,
    models: '/isdp/llm/v1/models',
    config: '/isdp/llm/v1/config',
    ollamaStatus: '/isdp/llm/v1/ollama/status',
    ollamaPull: '/isdp/llm/v1/ollama/pull',
    templates: '/isdp/llm/api/v1/templates',
    template: (name: string) => `/isdp/llm/api/v1/templates/${name}`,
    renderTemplate: '/isdp/llm/api/v1/templates/render',
    parseJson: '/isdp/llm/api/v1/parse/json',
  },

  agent: {
    base: `/${API_VERSION}/agent`,
    sessions: `/${API_VERSION}/agent/sessions`,
    session: (sessionId: string) => `/${API_VERSION}/agent/sessions/${sessionId}`,
    activeSessions: `/${API_VERSION}/agent/sessions/active`,
    executions: `/${API_VERSION}/agent/executions`,
    executionDetail: (id: string) => `/${API_VERSION}/agent/executions/${id}/detail`,
    executionEvents: (id: string) => `/${API_VERSION}/agent/executions/${id}/events`,
    asyncExecution: `/${API_VERSION}/agent/executions/async`,
  },

  scheduling: {
    base: `/${API_VERSION}/scheduling`,
    schedule: `/${API_VERSION}/scheduling/schedule`,
    plans: `/${API_VERSION}/scheduling/plans`,
    plan: (planId: string) => `/${API_VERSION}/scheduling/plans/${planId}`,
    approvePlan: (planId: string) => `/${API_VERSION}/scheduling/plans/${planId}/approve`,
    rejectPlan: (planId: string) => `/${API_VERSION}/scheduling/plans/${planId}/reject`,
    validate: `/${API_VERSION}/scheduling/validate`,
    agentSession: (sessionId: string) => `/${API_VERSION}/scheduling/agent/sessions/${sessionId}`,
    operations: `/${API_VERSION}/scheduling/operations`,
    constraints: `/${API_VERSION}/scheduling/constraints`,
  },

  feedback: {
    base: `/${API_VERSION}/feedback`,
    submit: `/${API_VERSION}/feedback/submit`,
    summary: `/${API_VERSION}/feedback/summary`,
  },

  // GMCP - Grid Multi-modal Cognition Platform
  digitalTwin: {
    base: `/${API_VERSION}/digital-twin`,
    scene: `/${API_VERSION}/digital-twin/scene`,
    equipment: (id: string) => `/${API_VERSION}/digital-twin/equipment/${id}`,
    equipmentDetail: (id: string) => `/${API_VERSION}/digital-twin/equipment/${id}/detail`,
    powerFlow: `/${API_VERSION}/digital-twin/power-flow`,
    scenarios: `/${API_VERSION}/digital-twin/scenarios`,
    scenario: (id: string) => `/${API_VERSION}/digital-twin/scenarios/${id}`,
    scenarioExecute: (id: string) => `/${API_VERSION}/digital-twin/scenarios/${id}/execute`,
    whatIfInject: `/${API_VERSION}/digital-twin/what-if/inject`,
    whatIfClear: `/${API_VERSION}/digital-twin/what-if/clear`,
    health: `/${API_VERSION}/digital-twin/health`,
  },

  topology: {
    base: '/gmcp/topology/api/v1',
    analyze: '/gmcp/topology/api/v1/analyze',
    embeddings: '/gmcp/topology/api/v1/embeddings',
    predictLinks: '/gmcp/topology/api/v1/predict-links',
    nodeTypes: '/gmcp/topology/api/v1/node-types',
  },

  knowledge: {
    base: '/gmcp/knowledge/api/v1',
    entities: '/gmcp/knowledge/api/v1/entities',
    entity: (id: string) => `/gmcp/knowledge/api/v1/entities/${id}`,
    relations: '/gmcp/knowledge/api/v1/relations',
    query: '/gmcp/knowledge/api/v1/query',
    reason: '/gmcp/knowledge/api/v1/reason',
    ontology: '/gmcp/knowledge/api/v1/ontology',
    stats: '/gmcp/knowledge/api/v1/stats',
  },

  // FCDS - Fault Collaborative Decision System
  alarmFusion: {
    base: `/${API_VERSION}/alarm-fusion`,
    alarms: `/${API_VERSION}/alarm-fusion/v1/alarms`,
    alarmsBatch: `/${API_VERSION}/alarm-fusion/v1/alarms/batch`,
    aggregated: `/${API_VERSION}/alarm-fusion/v1/aggregated`,
    aggregatedGroup: (groupId: string) => `/${API_VERSION}/alarm-fusion/v1/aggregated/${groupId}`,
    correlate: `/${API_VERSION}/alarm-fusion/v1/correlate`,
    cepPatterns: `/${API_VERSION}/alarm-fusion/v1/cep/patterns`,
    cepMatches: `/${API_VERSION}/alarm-fusion/v1/cep/matches`,
    health: `/${API_VERSION}/alarm-fusion/health`,
    ready: `/${API_VERSION}/alarm-fusion/ready`,
    metrics: `/${API_VERSION}/alarm-fusion/metrics`,
    wsAlarms: `/${API_VERSION}/alarm-fusion/ws/alarms`,
  },

  diagnosis: {
    base: `/${API_VERSION}/diagnosis`,
    diagnose: `/${API_VERSION}/diagnosis/v1/diagnose`,
    locate: `/${API_VERSION}/diagnosis/v1/locate`,
    history: `/${API_VERSION}/diagnosis/v1/history`,
    historyOutcome: (eventId: string) => `/${API_VERSION}/diagnosis/v1/history/${eventId}/outcome`,
    statistics: `/${API_VERSION}/diagnosis/v1/statistics`,
    health: `/${API_VERSION}/diagnosis/health`,
  },

  situation: {
    base: `/${API_VERSION}/situation`,
    status: `/${API_VERSION}/situation/status`,
    evaluate: `/${API_VERSION}/situation/evaluate`,
    predict: `/${API_VERSION}/situation/predict`,
    health: `/${API_VERSION}/situation/health`,
  },

  decision: {
    base: '/fcds/decision/v1',
    decide: '/fcds/decision/v1/decide',
    validate: '/fcds/decision/v1/validate',
    explain: '/fcds/decision/v1/explain',
  },

  // Model Forge - 3D Model Generation
  modelForge: {
    base: '/model-forge',
    generate: '/model-forge/generate',
    models: '/model-forge/models',
    model: (jobId: string) => `/model-forge/models/${jobId}`,
    status: (jobId: string) => `/model-forge/status/${jobId}`,
  },

  // Data Ingestion
  dataIngestion: {
    base: '/gmcp/data-ingestion',
    sources: '/gmcp/data-ingestion/api/v1/sources',
    source: (sourceId: string) => `/gmcp/data-ingestion/api/v1/sources/${sourceId}`,
    startSource: (sourceId: string) => `/gmcp/data-ingestion/api/v1/sources/${sourceId}/start`,
    stopSource: (sourceId: string) => `/gmcp/data-ingestion/api/v1/sources/${sourceId}/stop`,
    health: '/gmcp/data-ingestion/health',
    metrics: '/gmcp/data-ingestion/metrics',
  },

  // Time Series
  timeSeries: {
    base: '/gmcp/time-series/api/v1',
    analyze: '/gmcp/time-series/api/v1/analyze',
    features: '/gmcp/time-series/api/v1/features',
    anomalies: '/gmcp/time-series/api/v1/anomalies',
    config: '/gmcp/time-series/api/v1/config',
  },

  // Consistency
  consistency: {
    base: '/gmcp/consistency/api/v1',
    validate: '/gmcp/consistency/api/v1/validate',
    correct: '/gmcp/consistency/api/v1/correct',
    discrepancyTypes: '/gmcp/consistency/api/v1/discrepancy-types',
  },

  // Retrieval
  retrieval: {
    base: '/isdp/retrieval/v1',
    index: '/isdp/retrieval/v1/index',
    indexFile: '/isdp/retrieval/v1/index/file',
    search: '/isdp/retrieval/v1/search',
    rag: '/isdp/retrieval/v1/rag',
    collectionStats: (name: string) => `/isdp/retrieval/v1/collections/${name}/stats`,
  },

  // Risk Check
  risk: {
    base: '/isdp/risk/v1',
    powerFlow: '/isdp/risk/v1/power-flow',
    contingency: '/isdp/risk/v1/contingency',
    assess: '/isdp/risk/v1/risk-assessment',
    safetyCheck: '/isdp/risk/v1/safety-check',
    safetyRules: '/isdp/risk/v1/safety-rules',
  },

  // Ticket Generation
  ticket: {
    base: '/isdp/ticket/v1',
    templates: '/isdp/ticket/v1/templates',
    template: (type: string) => `/isdp/ticket/v1/templates/${type}`,
    generate: '/isdp/ticket/v1/generate',
    render: '/isdp/ticket/v1/render',
    validate: '/isdp/ticket/v1/validate',
    validationRules: '/isdp/ticket/v1/validation/rules',
  },

  // Health & System
  health: {
    services: '/health/services',
    service: (serviceId: string) => `/health/services/${serviceId}`,
    check: (serviceId: string) => `/health/check/${serviceId}`,
  },
  ready: '/ready',
  metrics: '/metrics',
} as const;

/**
 * Request Timeout Configuration (in milliseconds)
 */
export const API_TIMEOUTS = {
  default: 30000,        // 30 seconds - standard requests
  chat: 120000,          // 2 minutes - chat/LLM streaming
  llm: 180000,           // 3 minutes - LLM completions
  upload: 300000,        // 5 minutes - file uploads
  export: 120000,        // 2 minutes - data exports
  health: 5000,          // 5 seconds - health checks
} as const;

/**
 * Retry Configuration
 */
export const API_RETRY_CONFIG = {
  maxAttempts: 3,
  initialDelayMs: 1000,
  maxDelayMs: 10000,
  backoffMultiplier: 2,
  retryableStatuses: [408, 429, 500, 502, 503, 504],
} as const;

/**
 * WebSocket Configuration
 */
export const WS_CONFIG = {
  // WebSocket endpoints
  endpoints: {
    alarms: `${API_BASE_URL}/${API_VERSION}/alarm-fusion/ws/alarms`,
    digitalTwin: (sceneId: string) => `${API_BASE_URL}/${API_VERSION}/digital-twin/ws/state/${sceneId}`,
    simulation: (simId: string) => `${API_BASE_URL}/${API_VERSION}/digital-twin/ws/simulation/${simId}`,
  },

  // Reconnection settings
  reconnect: {
    enabled: true,
    maxAttempts: 10,
    initialDelayMs: 1000,
    maxDelayMs: 30000,
    backoffMultiplier: 1.5,
  },

  // Heartbeat settings
  heartbeat: {
    enabled: true,
    intervalMs: 30000,
    timeoutMs: 10000,
  },
} as const;

/**
 * Build full API URL
 */
export function buildApiUrl(endpoint: string): string {
  if (endpoint.startsWith('http://') || endpoint.startsWith('https://')) {
    return endpoint;
  }
  return `${API_BASE_URL}${endpoint}`;
}

/**
 * Build WebSocket URL
 */
export function buildWsUrl(endpoint: string): string {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const host = window.location.host;

  if (endpoint.startsWith('ws://') || endpoint.startsWith('wss://')) {
    return endpoint;
  }

  // Handle relative paths
  const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${protocol}//${host}${path}`;
}

/**
 * Timeout type for type safety
 */
export type TimeoutType = keyof typeof API_TIMEOUTS;

/**
 * Get timeout for specific endpoint type
 */
export function getTimeout(type: TimeoutType = 'default'): number {
  return API_TIMEOUTS[type] || API_TIMEOUTS.default;
}

/**
 * Standard API Error class for consistent error handling
 */
export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly statusText?: string,
    public readonly data?: unknown
  ) {
    super(message);
    this.name = 'ApiError';
  }

  /**
   * Check if error is a network error
   */
  get isNetworkError(): boolean {
    return this.status === undefined;
  }

  /**
   * Check if error is a timeout
   */
  get isTimeout(): boolean {
    return this.message.includes('timeout') || this.status === 408;
  }

  /**
   * Check if error is a client error (4xx)
   */
  get isClientError(): boolean {
    return this.status !== undefined && this.status >= 400 && this.status < 500;
  }

  /**
   * Check if error is a server error (5xx)
   */
  get isServerError(): boolean {
    return this.status !== undefined && this.status >= 500;
  }

  /**
   * Check if error is retryable
   */
  get isRetryable(): boolean {
    if (this.status === undefined) return true; // Network errors can be retried
    return (API_RETRY_CONFIG.retryableStatuses as readonly number[]).includes(this.status);
  }
}

/**
 * Handle API response and extract data or throw ApiError
 */
export async function handleApiResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorMessage = `API request failed with status ${response.status}`;
    let details: unknown = undefined;

    try {
      const errorData = await response.json();
      if (errorData.detail) {
        errorMessage = errorData.detail;
      } else if (errorData.message) {
        errorMessage = errorData.message;
      }
      details = errorData;
    } catch {
      // Ignore JSON parsing errors
    }

    throw new ApiError(errorMessage, response.status, response.statusText, details);
  }

  return response.json() as Promise<T>;
}

/**
 * Create a fetch request with timeout
 */
export async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeout: number = API_TIMEOUTS.default
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    return response;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      throw new ApiError('Request timeout', 408);
    }
    throw error;
  }
}

export default {
  API_BASE_URL,
  API_VERSION,
  API_ENDPOINTS,
  API_TIMEOUTS,
  API_RETRY_CONFIG,
  WS_CONFIG,
  buildApiUrl,
  buildWsUrl,
  getTimeout,
  ApiError,
  handleApiResponse,
  fetchWithTimeout,
};
