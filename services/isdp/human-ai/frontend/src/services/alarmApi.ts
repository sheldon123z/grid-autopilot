/**
 * Alarm Fusion API Client
 *
 * API client for the FCDS alarm-fusion service.
 * Provides methods for alarm submission, correlation, aggregation, and WebSocket streaming.
 */

import type {
  AlarmRequest,
  AlarmResponse,
  CorrelationRequest,
  CorrelationResponse,
  AggregatedAlarmsResponse,
  CEPPattern,
  CEPMatch,
  WSMessage,
} from "../types/fault";

// ============================================
// API Configuration
// ============================================

const ALARM_API_BASE = "/api/v1/alarm-fusion";

// ============================================
// HTTP API Methods
// ============================================

/**
 * Submit a single alarm event
 */
export async function submitAlarm(request: AlarmRequest): Promise<AlarmResponse> {
  const res = await fetch(`${ALARM_API_BASE}/v1/alarms`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to submit alarm: ${error}`);
  }

  return res.json();
}

/**
 * Submit a batch of alarm events
 */
export async function submitAlarmBatch(alarms: AlarmRequest[]): Promise<AlarmResponse[]> {
  const res = await fetch(`${ALARM_API_BASE}/v1/alarms/batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ alarms }),
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to submit alarm batch: ${error}`);
  }

  return res.json();
}

/**
 * Get aggregated alarm groups
 */
export async function getAggregatedAlarms(params?: {
  minCount?: number;
  includeInactive?: boolean;
  limit?: number;
}): Promise<AggregatedAlarmsResponse> {
  const searchParams = new URLSearchParams();

  if (params?.minCount !== undefined) {
    searchParams.set("min_count", String(params.minCount));
  }
  if (params?.includeInactive !== undefined) {
    searchParams.set("include_inactive", String(params.includeInactive));
  }
  if (params?.limit !== undefined) {
    searchParams.set("limit", String(params.limit));
  }

  const url = `${ALARM_API_BASE}/v1/aggregated${searchParams.toString() ? `?${searchParams}` : ""}`;
  const res = await fetch(url);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get aggregated alarms: ${error}`);
  }

  return res.json();
}

/**
 * Get a specific alarm group by ID
 */
export async function getAlarmGroup(groupId: string): Promise<unknown> {
  const res = await fetch(`${ALARM_API_BASE}/v1/aggregated/${encodeURIComponent(groupId)}`);

  if (!res.ok) {
    if (res.status === 404) {
      throw new Error(`Alarm group ${groupId} not found`);
    }
    const error = await res.text();
    throw new Error(`Failed to get alarm group: ${error}`);
  }

  return res.json();
}

/**
 * Correlate alarms
 */
export async function correlateAlarms(request: CorrelationRequest): Promise<CorrelationResponse> {
  const res = await fetch(`${ALARM_API_BASE}/v1/correlate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      alarm_ids: request.alarm_ids,
      time_window_seconds: request.time_window_seconds ?? 60,
      include_spatial: request.include_spatial ?? true,
      include_temporal: request.include_temporal ?? true,
    }),
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to correlate alarms: ${error}`);
  }

  return res.json();
}

/**
 * Get active CEP patterns
 */
export async function getCEPPatterns(): Promise<{ patterns: CEPPattern[]; total: number }> {
  const res = await fetch(`${ALARM_API_BASE}/v1/cep/patterns`);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get CEP patterns: ${error}`);
  }

  return res.json();
}

/**
 * Get recent CEP pattern matches
 */
export async function getCEPMatches(limit = 100): Promise<{ matches: CEPMatch[]; total: number }> {
  const res = await fetch(`${ALARM_API_BASE}/v1/cep/matches?limit=${limit}`);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get CEP matches: ${error}`);
  }

  return res.json();
}

/**
 * Check alarm-fusion service health
 */
export async function checkHealth(): Promise<{
  status: string;
  timestamp: string;
  version: string;
  uptime_seconds: number;
}> {
  const res = await fetch(`${ALARM_API_BASE}/health`);

  if (!res.ok) {
    throw new Error("Alarm fusion service is not healthy");
  }

  return res.json();
}

/**
 * Check alarm-fusion service readiness
 */
export async function checkReadiness(): Promise<{
  ready: boolean;
  components: Record<string, boolean>;
}> {
  const res = await fetch(`${ALARM_API_BASE}/ready`);

  if (!res.ok) {
    throw new Error("Alarm fusion service is not ready");
  }

  return res.json();
}

/**
 * Get service metrics
 */
export async function getMetrics(): Promise<{
  processor: Record<string, unknown>;
  correlator: Record<string, unknown>;
  aggregator: Record<string, unknown>;
  cep: Record<string, unknown>;
  websocket: Record<string, unknown>;
}> {
  const res = await fetch(`${ALARM_API_BASE}/metrics`);

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Failed to get metrics: ${error}`);
  }

  return res.json();
}

// ============================================
// WebSocket Client
// ============================================

export type AlarmWSEventType = "alarm" | "pattern_match" | "storm" | "connected" | "subscribed" | "pong" | "error";

export type AlarmWSCallback<T = unknown> = (message: WSMessage<T>) => void;

export interface AlarmWebSocketOptions {
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  topics?: string[];
  onConnect?: () => void;
  onDisconnect?: (reason?: string) => void;
  onError?: (error: Error) => void;
}

/**
 * Alarm WebSocket client for real-time alarm streaming
 */
export class AlarmWebSocket {
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private pingTimer: ReturnType<typeof setInterval> | null = null;
  private callbacks: Map<AlarmWSEventType, Set<AlarmWSCallback>> = new Map();
  private options: Required<AlarmWebSocketOptions>;
  private isConnecting = false;
  private shouldReconnect = true;

  constructor(options: AlarmWebSocketOptions = {}) {
    this.options = {
      reconnectInterval: options.reconnectInterval ?? 3000,
      maxReconnectAttempts: options.maxReconnectAttempts ?? 10,
      topics: options.topics ?? ["alarms"],
      onConnect: options.onConnect ?? (() => {}),
      onDisconnect: options.onDisconnect ?? (() => {}),
      onError: options.onError ?? ((error) => console.error("AlarmWebSocket error:", error)),
    };
  }

  /**
   * Connect to the alarm WebSocket
   */
  async connect(): Promise<void> {
    if (this.ws?.readyState === WebSocket.OPEN) {
      return;
    }

    if (this.isConnecting) {
      return;
    }

    this.isConnecting = true;
    this.shouldReconnect = true;

    return new Promise((resolve, reject) => {
      try {
        // Determine WebSocket URL
        const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
        const wsUrl = `${protocol}//${window.location.host}/api/v1/alarm-fusion/ws/alarms`;

        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
          this.isConnecting = false;
          this.reconnectAttempts = 0;

          // Subscribe to topics
          if (this.options.topics.length > 0) {
            this.subscribe(this.options.topics);
          }

          // Start ping interval
          this.startPing();

          this.options.onConnect();
          resolve();
        };

        this.ws.onclose = (event) => {
          this.isConnecting = false;
          this.stopPing();
          this.options.onDisconnect(event.reason);

          // Attempt reconnect
          if (this.shouldReconnect && this.reconnectAttempts < this.options.maxReconnectAttempts) {
            this.scheduleReconnect();
          }
        };

        this.ws.onerror = () => {
          this.isConnecting = false;
          const error = new Error("WebSocket connection error");
          this.options.onError(error);
          reject(error);
        };

        this.ws.onmessage = (event) => {
          this.handleMessage(event.data);
        };
      } catch (error) {
        this.isConnecting = false;
        reject(error);
      }
    });
  }

  /**
   * Disconnect from the WebSocket
   */
  disconnect(): void {
    this.shouldReconnect = false;

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    this.stopPing();

    if (this.ws) {
      this.ws.close(1000, "Client disconnect");
      this.ws = null;
    }
  }

  /**
   * Subscribe to topics
   */
  subscribe(topics: string[]): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type: "subscribe",
        topics,
      }));
    }
  }

  /**
   * Send ping to keep connection alive
   */
  ping(): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: "ping" }));
    }
  }

  /**
   * Register event handler
   */
  on<T = unknown>(eventType: AlarmWSEventType, callback: AlarmWSCallback<T>): () => void {
    if (!this.callbacks.has(eventType)) {
      this.callbacks.set(eventType, new Set());
    }

    const callbacks = this.callbacks.get(eventType)!;
    callbacks.add(callback as AlarmWSCallback);

    // Return unsubscribe function
    return () => {
      callbacks.delete(callback as AlarmWSCallback);
    };
  }

  /**
   * Remove event handler
   */
  off<T = unknown>(eventType: AlarmWSEventType, callback: AlarmWSCallback<T>): void {
    const callbacks = this.callbacks.get(eventType);
    if (callbacks) {
      callbacks.delete(callback as AlarmWSCallback);
    }
  }

  /**
   * Check if connected
   */
  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  /**
   * Handle incoming WebSocket message
   */
  private handleMessage(data: string): void {
    try {
      const message: WSMessage = JSON.parse(data);
      const eventType = message.type as AlarmWSEventType;

      const callbacks = this.callbacks.get(eventType);
      if (callbacks) {
        callbacks.forEach((callback) => callback(message));
      }

      // Also notify generic listeners
      const allCallbacks = this.callbacks.get("*" as AlarmWSEventType);
      if (allCallbacks) {
        allCallbacks.forEach((callback) => callback(message));
      }
    } catch (error) {
      console.error("Failed to parse WebSocket message:", error);
    }
  }

  /**
   * Schedule reconnection attempt
   */
  private scheduleReconnect(): void {
    if (this.reconnectTimer) {
      return;
    }

    this.reconnectAttempts++;
    const delay = this.options.reconnectInterval * Math.min(this.reconnectAttempts, 5);

    console.log(`Scheduling reconnect attempt ${this.reconnectAttempts} in ${delay}ms`);

    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect().catch((error) => {
        console.error("Reconnect failed:", error);
      });
    }, delay);
  }

  /**
   * Start ping interval
   */
  private startPing(): void {
    this.stopPing();
    this.pingTimer = setInterval(() => {
      this.ping();
    }, 30000); // Ping every 30 seconds
  }

  /**
   * Stop ping interval
   */
  private stopPing(): void {
    if (this.pingTimer) {
      clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
  }
}

// ============================================
// Singleton WebSocket Instance
// ============================================

let alarmWSInstance: AlarmWebSocket | null = null;

/**
 * Get the alarm WebSocket singleton instance
 */
export function getAlarmWebSocket(options?: AlarmWebSocketOptions): AlarmWebSocket {
  if (!alarmWSInstance) {
    alarmWSInstance = new AlarmWebSocket(options);
  }
  return alarmWSInstance;
}

/**
 * Reset the alarm WebSocket singleton (for testing)
 */
export function resetAlarmWebSocket(): void {
  if (alarmWSInstance) {
    alarmWSInstance.disconnect();
    alarmWSInstance = null;
  }
}

// ============================================
// Exported API Object
// ============================================

export const alarmApi = {
  // Alarm operations
  submitAlarm,
  submitAlarmBatch,
  getAggregatedAlarms,
  getAlarmGroup,
  correlateAlarms,

  // CEP operations
  getCEPPatterns,
  getCEPMatches,

  // Health & metrics
  checkHealth,
  checkReadiness,
  getMetrics,

  // WebSocket
  getWebSocket: getAlarmWebSocket,
  resetWebSocket: resetAlarmWebSocket,
};

export default alarmApi;
