export interface ChatSession {
  id: string;
  userId: string;
  title: string;
  contextData: {
    task?: {
      id: string;
      name: string;
      status: string;
      description?: string;
    };
    fault?: {
      id: string;
      type: string;
      location: string;
      severity: string;
    };
    selection?: {
      text: string;
      source: string;
    };
  };
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatMessage {
  id: string;
  sessionId: string;
  role: "user" | "assistant" | "system";
  content: string;
  tokensUsed?: number;
  latencyMs?: number;
  streaming?: boolean;
  createdAt: string;
}

export interface SelectionContext {
  text: string;
  position: { x: number; y: number };
  source?: string;
}

export interface QuickChatState {
  isOpen: boolean;
  position: { x: number; y: number };
  prefillText?: string;
}

export interface SessionListResponse {
  sessions: ChatSession[];
  total: number;
  page: number;
  pageSize: number;
}

export interface MessageListResponse {
  messages: ChatMessage[];
  total: number;
  hasMore: boolean;
}

/**
 * Model capabilities information
 */
export interface ModelCapabilities {
  /** Whether the model can understand images */
  vision: boolean;
  /** Whether the model supports streaming responses */
  streaming: boolean;
  /** Whether the model supports function/tool calling */
  function_calling: boolean;
  /** Whether the model supports structured JSON output */
  json_mode: boolean;
  /** Maximum context window size in tokens */
  max_context_length: number;
}

/**
 * Response from the model capabilities endpoint
 */
export interface CapabilitiesResponse {
  provider: string;
  model: string;
  capabilities: ModelCapabilities;
}
