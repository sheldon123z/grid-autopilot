// ============================================
// Event Topics - Centralized Event Definitions
// ============================================

/**
 * Event Topics
 * Organized by domain: domain:entity:action
 */
export const EventTopics = {
  // ============================================
  // LLM Events
  // ============================================
  LLM_PROVIDER_CHANGED: "llm:provider:changed",
  LLM_MODEL_LOADED: "llm:model:loaded",
  LLM_MODEL_SELECTED: "llm:model:selected",
  LLM_CONFIG_UPDATED: "llm:config:updated",
  LLM_REQUEST_STARTED: "llm:request:started",
  LLM_REQUEST_COMPLETED: "llm:request:completed",
  LLM_REQUEST_FAILED: "llm:request:failed",
  LLM_STREAMING_STARTED: "llm:streaming:started",
  LLM_STREAMING_CHUNK: "llm:streaming:chunk",
  LLM_STREAMING_COMPLETED: "llm:streaming:completed",

  // ============================================
  // Agent Events
  // ============================================
  AGENT_EXECUTION_STARTED: "agent:execution:started",
  AGENT_EXECUTION_UPDATED: "agent:execution:updated",
  AGENT_EXECUTION_COMPLETED: "agent:execution:completed",
  AGENT_EXECUTION_FAILED: "agent:execution:failed",
  AGENT_EXECUTION_CANCELLED: "agent:execution:cancelled",
  AGENT_TASK_CREATED: "agent:task:created",
  AGENT_TASK_UPDATED: "agent:task:updated",
  AGENT_TASK_COMPLETED: "agent:task:completed",
  AGENT_FEEDBACK_SUBMITTED: "agent:feedback:submitted",
  AGENT_POLLING_STARTED: "agent:polling:started",
  AGENT_POLLING_STOPPED: "agent:polling:stopped",

  // ============================================
  // Chat Events
  // ============================================
  CHAT_MESSAGE_SENT: "chat:message:sent",
  CHAT_MESSAGE_RECEIVED: "chat:message:received",
  CHAT_STREAMING_STARTED: "chat:streaming:started",
  CHAT_STREAMING_CHUNK: "chat:streaming:chunk",
  CHAT_STREAMING_COMPLETED: "chat:streaming:completed",
  CHAT_STREAMING_FAILED: "chat:streaming:failed",
  CHAT_SESSION_CREATED: "chat:session:created",
  CHAT_SESSION_SELECTED: "chat:session:selected",
  CHAT_SESSION_DELETED: "chat:session:deleted",
  CHAT_SIDEBAR_TOGGLED: "chat:sidebar:toggled",

  // ============================================
  // Platform Events
  // ============================================
  PLATFORM_SWITCHED: "platform:switched",
  PLATFORM_ERROR: "platform:error",
  PLATFORM_INITIALIZED: "platform:initialized",

  // ============================================
  // GMCP Events - Grid Multi-modal Cognition Platform
  // ============================================
  GMCP_DATA_SOURCE_CONNECTED: "gmcp:datasource:connected",
  GMCP_DATA_SOURCE_DISCONNECTED: "gmcp:datasource:disconnected",
  GMCP_TOPOLOGY_UPDATED: "gmcp:topology:updated",
  GMCP_KNOWLEDGE_ENTITY_CREATED: "gmcp:knowledge:entity:created",
  GMCP_KNOWLEDGE_RELATION_CREATED: "gmcp:knowledge:relation:created",
  GMCP_CONSISTENCY_CHECK_COMPLETED: "gmcp:consistency:check:completed",
  GMCP_DIGITAL_TWIN_UPDATED: "gmcp:digitaltwin:updated",

  // ============================================
  // ISDP Events - Intelligent Scheduling Decision Platform
  // ============================================
  ISDP_PLAN_CREATED: "isdp:plan:created",
  ISDP_PLAN_VALIDATED: "isdp:plan:validated",
  ISDP_PLAN_EXECUTED: "isdp:plan:executed",
  ISDP_RISK_ASSESSMENT_COMPLETED: "isdp:risk:assessment:completed",
  ISDP_TICKET_GENERATED: "isdp:ticket:generated",

  // ============================================
  // FCDS Events - Fault Collaborative Decision System
  // ============================================
  FCDS_ALARM_RECEIVED: "fcds:alarm:received",
  FCDS_ALARM_AGGREGATED: "fcds:alarm:aggregated",
  FCDS_DIAGNOSIS_STARTED: "fcds:diagnosis:started",
  FCDS_DIAGNOSIS_COMPLETED: "fcds:diagnosis:completed",
  FCDS_SITUATION_EVALUATED: "fcds:situation:evaluated",
  FCDS_DECISION_MADE: "fcds:decision:made",

  // ============================================
  // UI Events
  // ============================================
  UI_MODAL_OPENED: "ui:modal:opened",
  UI_MODAL_CLOSED: "ui:modal:closed",
  UI_NOTIFICATION_SHOWN: "ui:notification:shown",
  UI_THEME_CHANGED: "ui:theme:changed",

  // ============================================
  // WebSocket Events
  // ============================================
  WS_CONNECTED: "ws:connected",
  WS_DISCONNECTED: "ws:disconnected",
  WS_ERROR: "ws:error",
  WS_RECONNECTING: "ws:reconnecting",

  // ============================================
  // Store Events
  // ============================================
  STORE_HYDRATED: "store:hydrated",
  STORE_PERSISTED: "store:persisted",
  STORE_CLEARED: "store:cleared",
} as const;

// Type-safe event topic type
export type EventTopic = (typeof EventTopics)[keyof typeof EventTopics];

// Event payload type mapping
export interface EventPayloads {
  // LLM Events
  [EventTopics.LLM_PROVIDER_CHANGED]: { providerId: string };
  [EventTopics.LLM_MODEL_LOADED]: { providerId: string; models: any[] };
  [EventTopics.LLM_MODEL_SELECTED]: { modelId: string };
  [EventTopics.LLM_CONFIG_UPDATED]: { providerId: string; config: any };
  [EventTopics.LLM_REQUEST_STARTED]: { requestId: string };
  [EventTopics.LLM_REQUEST_COMPLETED]: { requestId: string; response: any };
  [EventTopics.LLM_REQUEST_FAILED]: { requestId: string; error: Error };

  // Agent Events
  [EventTopics.AGENT_EXECUTION_STARTED]: { executionId: string; agentId: string };
  [EventTopics.AGENT_EXECUTION_COMPLETED]: { executionId: string; result: any };
  [EventTopics.AGENT_EXECUTION_FAILED]: { executionId: string; error: Error };
  [EventTopics.AGENT_FEEDBACK_SUBMITTED]: { executionId: string; feedback: any };

  // Chat Events
  [EventTopics.CHAT_MESSAGE_SENT]: { messageId: string; content: string };
  [EventTopics.CHAT_MESSAGE_RECEIVED]: { messageId: string; content: string };
  [EventTopics.CHAT_SESSION_CREATED]: { sessionId: string };
  [EventTopics.CHAT_SESSION_SELECTED]: { sessionId: string };

  // Platform Events
  [EventTopics.PLATFORM_SWITCHED]: { platform: "gmcp" | "isdp" | "fcds" };
  [EventTopics.PLATFORM_ERROR]: { platform: string; error: Error };

  // WebSocket Events
  [EventTopics.WS_CONNECTED]: { url: string };
  [EventTopics.WS_DISCONNECTED]: { url: string; reason?: string };
  [EventTopics.WS_ERROR]: { url: string; error: Event };
}

/**
 * Type-safe event publisher helper
 */
export function createTypedEvent<T extends keyof EventPayloads>(
  topic: T,
  payload: EventPayloads[T]
): { topic: T; payload: EventPayloads[T] } {
  return { topic, payload };
}
