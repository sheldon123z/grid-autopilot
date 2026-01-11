/**
 * Agent API Client
 *
 * Provides API methods for interacting with the scheduling agent backend.
 * Includes polling mechanism for real-time status updates.
 */

import type {
  AgentSession,
  AgentListResponse,
} from "../types/agent";

const API_BASE = "/api/v1/agent";

// ============================================
// Response Mappers
// ============================================

/**
 * Map backend session response to AgentSession interface
 */
const mapSession = (data: Record<string, unknown>): AgentSession => ({
  session_id: data.session_id as string,
  request_id: data.request_id as string,
  phase: data.phase as AgentSession["phase"],
  iteration: (data.iteration as number) ?? 0,
  task_count: (data.task_count as number) ?? 0,
  has_errors: (data.has_errors as boolean) ?? false,
  errors: (data.errors as string[]) ?? [],
  is_complete: (data.is_complete as boolean) ?? false,
  messages: (data.messages as AgentSession["messages"]) ?? [],
  created_at: data.created_at as string,
  updated_at: data.updated_at as string,
});

// ============================================
// API Methods
// ============================================

export const agentApi = {
  /**
   * Get agent session status by session ID
   */
  getSession: async (sessionId: string): Promise<AgentSession> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
    if (!res.ok) {
      if (res.status === 404) {
        throw new Error(`Session not found: ${sessionId}`);
      }
      throw new Error(`Failed to get session: ${res.statusText}`);
    }
    const json = await res.json();
    return mapSession(json);
  },

  /**
   * List all active agent sessions
   */
  listSessions: async (
    page = 1,
    pageSize = 20,
    status?: string
  ): Promise<AgentListResponse> => {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });
    if (status) {
      params.append("status", status);
    }

    const res = await fetch(`${API_BASE}/sessions?${params}`);
    if (!res.ok) {
      throw new Error(`Failed to list sessions: ${res.statusText}`);
    }
    const json = await res.json();
    return {
      sessions: (json.sessions || []).map(mapSession),
      total: json.total ?? 0,
      page: json.page ?? page,
      pageSize: json.page_size ?? pageSize,
    };
  },

  /**
   * Get active (non-completed) sessions only
   */
  getActiveSessions: async (): Promise<AgentSession[]> => {
    try {
      // Try to get from a dedicated active sessions endpoint
      const res = await fetch(`${API_BASE}/sessions/active`);
      if (res.ok) {
        const json = await res.json();
        return (json.sessions || json || []).map(mapSession);
      }
    } catch {
      // Fall back to listing all sessions
    }

    // Fallback: list all and filter client-side
    const response = await agentApi.listSessions(1, 100);
    return response.sessions.filter((s) => !s.is_complete);
  },
};

// ============================================
// Polling Manager
// ============================================

export interface PollingOptions {
  /** Polling interval in milliseconds (default: 2000) */
  interval?: number;
  /** Maximum number of polls before stopping (0 = unlimited) */
  maxPolls?: number;
  /** Stop polling when session is complete */
  stopOnComplete?: boolean;
  /** Callback on each successful poll */
  onUpdate?: (session: AgentSession) => void;
  /** Callback on polling error */
  onError?: (error: Error) => void;
  /** Callback when polling stops */
  onStop?: (reason: "complete" | "max_polls" | "manual" | "error") => void;
}

export class AgentPoller {
  private sessionId: string;
  private options: Required<PollingOptions>;
  private intervalId: ReturnType<typeof setInterval> | null = null;
  private pollCount = 0;
  private isPolling = false;

  constructor(sessionId: string, options: PollingOptions = {}) {
    this.sessionId = sessionId;
    this.options = {
      interval: options.interval ?? 2000,
      maxPolls: options.maxPolls ?? 0,
      stopOnComplete: options.stopOnComplete ?? true,
      onUpdate: options.onUpdate ?? (() => {}),
      onError: options.onError ?? (() => {}),
      onStop: options.onStop ?? (() => {}),
    };
  }

  /**
   * Start polling for session updates
   */
  start(): void {
    if (this.isPolling) return;
    this.isPolling = true;
    this.pollCount = 0;

    // Immediate first poll
    this.poll();

    // Set up interval polling
    this.intervalId = setInterval(() => {
      this.poll();
    }, this.options.interval);
  }

  /**
   * Stop polling
   */
  stop(reason: "complete" | "max_polls" | "manual" | "error" = "manual"): void {
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
    this.isPolling = false;
    this.options.onStop(reason);
  }

  /**
   * Check if currently polling
   */
  get active(): boolean {
    return this.isPolling;
  }

  private async poll(): Promise<void> {
    this.pollCount++;

    try {
      const session = await agentApi.getSession(this.sessionId);
      this.options.onUpdate(session);

      // Check stop conditions
      if (this.options.stopOnComplete && session.is_complete) {
        this.stop("complete");
        return;
      }

      if (this.options.maxPolls > 0 && this.pollCount >= this.options.maxPolls) {
        this.stop("max_polls");
        return;
      }
    } catch (error) {
      this.options.onError(error as Error);
      // Don't stop on error by default, let it retry
    }
  }
}

// ============================================
// Multi-Session Polling Manager
// ============================================

export class AgentPollingManager {
  private pollers: Map<string, AgentPoller> = new Map();
  private globalInterval: ReturnType<typeof setInterval> | null = null;
  private options: {
    interval: number;
    onUpdate: (sessions: AgentSession[]) => void;
    onError: (error: Error) => void;
  };

  constructor(options: {
    interval?: number;
    onUpdate?: (sessions: AgentSession[]) => void;
    onError?: (error: Error) => void;
  } = {}) {
    this.options = {
      interval: options.interval ?? 2000,
      onUpdate: options.onUpdate ?? (() => {}),
      onError: options.onError ?? (() => {}),
    };
  }

  /**
   * Start polling for all active sessions
   */
  startGlobalPolling(): void {
    if (this.globalInterval) return;

    // Immediate first poll
    this.pollActiveSessions();

    this.globalInterval = setInterval(() => {
      this.pollActiveSessions();
    }, this.options.interval);
  }

  /**
   * Stop global polling
   */
  stopGlobalPolling(): void {
    if (this.globalInterval) {
      clearInterval(this.globalInterval);
      this.globalInterval = null;
    }
  }

  /**
   * Add a session to poll individually
   */
  addSession(sessionId: string, options?: PollingOptions): void {
    if (this.pollers.has(sessionId)) return;

    const poller = new AgentPoller(sessionId, {
      ...options,
      interval: options?.interval ?? this.options.interval,
    });
    this.pollers.set(sessionId, poller);
    poller.start();
  }

  /**
   * Remove a session from polling
   */
  removeSession(sessionId: string): void {
    const poller = this.pollers.get(sessionId);
    if (poller) {
      poller.stop("manual");
      this.pollers.delete(sessionId);
    }
  }

  /**
   * Stop all polling
   */
  stopAll(): void {
    this.stopGlobalPolling();
    this.pollers.forEach((poller) => poller.stop("manual"));
    this.pollers.clear();
  }

  /**
   * Check if polling is active
   */
  get isPolling(): boolean {
    return this.globalInterval !== null || this.pollers.size > 0;
  }

  private async pollActiveSessions(): Promise<void> {
    try {
      const sessions = await agentApi.getActiveSessions();
      this.options.onUpdate(sessions);
    } catch (error) {
      this.options.onError(error as Error);
    }
  }
}

// ============================================
// Default Export
// ============================================

export default agentApi;
