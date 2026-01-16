// ============================================
// WebSocket Manager Types
// ============================================

export interface WSConfig {
  url: string;
  protocols?: string | string[];
  reconnect?: {
    enabled: boolean;
    maxAttempts: number;
    delay: number;
  };
  heartbeat?: {
    enabled: boolean;
    interval: number;
    message: string | object;
  };
  debug?: boolean;
}

export type MessageHandler<T = any> = (data: T) => void;
export type ConnectionHandler = (event: Event) => void;
export type ErrorHandler = (error: Event) => void;

export interface WSMessage<T = any> {
  topic?: string;
  data: T;
  timestamp?: number;
}

export enum WSReadyState {
  CONNECTING = 0,
  OPEN = 1,
  CLOSING = 2,
  CLOSED = 3,
}

export interface WSManagerStats {
  connected: boolean;
  readyState: WSReadyState;
  reconnectAttempts: number;
  messagesReceived: number;
  messagesSent: number;
  lastError?: string;
  uptime?: number;
  connectedAt?: number;
}
