/**
 * WebSocketManager - WebSocket 连接管理器
 *
 * 提供心跳检测、自动重连、消息队列、连接状态管理等功能。
 */

// ============================================
// Types
// ============================================

export type ConnectionState = "connecting" | "connected" | "disconnected" | "reconnecting" | "failed";

export interface WebSocketManagerOptions {
  /** WebSocket URL */
  url: string;
  /** Protocols for WebSocket */
  protocols?: string | string[];
  /** Heartbeat interval in ms (default: 30000) */
  heartbeatInterval?: number;
  /** Heartbeat timeout in ms (default: 10000) */
  heartbeatTimeout?: number;
  /** Heartbeat message (default: "ping") */
  heartbeatMessage?: string;
  /** Expected pong message (default: "pong") */
  pongMessage?: string;
  /** Maximum reconnect attempts (default: 5) */
  maxReconnectAttempts?: number;
  /** Initial reconnect delay in ms (default: 1000) */
  initialReconnectDelay?: number;
  /** Maximum reconnect delay in ms (default: 30000) */
  maxReconnectDelay?: number;
  /** Reconnect delay multiplier (default: 2) */
  reconnectDelayMultiplier?: number;
  /** Message queue size when disconnected (default: 100) */
  messageQueueSize?: number;
  /** Auto connect on create (default: true) */
  autoConnect?: boolean;
}

export interface WebSocketManagerEvents {
  onOpen?: (event: Event) => void;
  onClose?: (event: CloseEvent) => void;
  onError?: (event: Event) => void;
  onMessage?: (data: unknown) => void;
  onStateChange?: (state: ConnectionState, previousState: ConnectionState) => void;
  onReconnecting?: (attempt: number, delay: number) => void;
  onReconnectFailed?: () => void;
}

// ============================================
// Constants
// ============================================

const DEFAULT_OPTIONS: Required<Omit<WebSocketManagerOptions, "url" | "protocols">> = {
  heartbeatInterval: 30000,
  heartbeatTimeout: 10000,
  heartbeatMessage: JSON.stringify({ type: "ping" }),
  pongMessage: "pong",
  maxReconnectAttempts: 5,
  initialReconnectDelay: 1000,
  maxReconnectDelay: 30000,
  reconnectDelayMultiplier: 2,
  messageQueueSize: 100,
  autoConnect: true,
};

// ============================================
// Main Class
// ============================================

export class WebSocketManager {
  private ws: WebSocket | null = null;
  private options: Required<Omit<WebSocketManagerOptions, "protocols">> & { protocols?: string | string[] };
  private events: WebSocketManagerEvents = {};

  private _state: ConnectionState = "disconnected";
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  private heartbeatTimeoutTimer: ReturnType<typeof setTimeout> | null = null;
  private messageQueue: string[] = [];
  private isManualClose = false;

  constructor(options: WebSocketManagerOptions, events?: WebSocketManagerEvents) {
    this.options = { ...DEFAULT_OPTIONS, ...options };
    this.events = events || {};

    if (this.options.autoConnect) {
      this.connect();
    }
  }

  // ============================================
  // Public Properties
  // ============================================

  get state(): ConnectionState {
    return this._state;
  }

  get isConnected(): boolean {
    return this._state === "connected";
  }

  get queuedMessages(): number {
    return this.messageQueue.length;
  }

  // ============================================
  // Public Methods
  // ============================================

  /**
   * Connect to WebSocket server
   */
  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.CONNECTING || this.ws.readyState === WebSocket.OPEN)) {
      return;
    }

    this.isManualClose = false;
    this.setState("connecting");

    try {
      this.ws = new WebSocket(this.options.url, this.options.protocols);
      this.setupEventHandlers();
    } catch (error) {
      console.error("[WebSocketManager] Failed to create WebSocket:", error);
      this.handleConnectionFailure();
    }
  }

  /**
   * Disconnect from WebSocket server
   */
  disconnect(code = 1000, reason = "Client disconnect"): void {
    this.isManualClose = true;
    this.cleanup();

    if (this.ws) {
      try {
        this.ws.close(code, reason);
      } catch {
        // Ignore errors on close
      }
      this.ws = null;
    }

    this.setState("disconnected");
  }

  /**
   * Send a message (queued if disconnected)
   */
  send(data: string | object): boolean {
    const message = typeof data === "string" ? data : JSON.stringify(data);

    if (this.isConnected && this.ws) {
      try {
        this.ws.send(message);
        return true;
      } catch (error) {
        console.error("[WebSocketManager] Send failed:", error);
        this.queueMessage(message);
        return false;
      }
    } else {
      this.queueMessage(message);
      return false;
    }
  }

  /**
   * Update event handlers
   */
  on<K extends keyof WebSocketManagerEvents>(
    event: K,
    handler: WebSocketManagerEvents[K]
  ): void {
    this.events[event] = handler;
  }

  /**
   * Remove event handler
   */
  off<K extends keyof WebSocketManagerEvents>(event: K): void {
    delete this.events[event];
  }

  /**
   * Force reconnect
   */
  reconnect(): void {
    this.disconnect();
    this.reconnectAttempts = 0;
    this.connect();
  }

  // ============================================
  // Private Methods
  // ============================================

  private setState(newState: ConnectionState): void {
    const previousState = this._state;
    if (previousState !== newState) {
      this._state = newState;
      this.events.onStateChange?.(newState, previousState);
    }
  }

  private setupEventHandlers(): void {
    if (!this.ws) return;

    this.ws.onopen = (event) => {
      this.setState("connected");
      this.reconnectAttempts = 0;
      this.startHeartbeat();
      this.flushMessageQueue();
      this.events.onOpen?.(event);
    };

    this.ws.onclose = (event) => {
      this.stopHeartbeat();

      if (!this.isManualClose) {
        this.handleConnectionFailure();
      }

      this.events.onClose?.(event);
    };

    this.ws.onerror = (event) => {
      console.error("[WebSocketManager] WebSocket error:", event);
      this.events.onError?.(event);
    };

    this.ws.onmessage = (event) => {
      this.handleMessage(event);
    };
  }

  private handleMessage(event: MessageEvent): void {
    // Reset heartbeat timeout on any message
    this.resetHeartbeatTimeout();

    // Check if it's a pong message
    const data = event.data;
    if (typeof data === "string") {
      try {
        const parsed = JSON.parse(data);
        if (parsed.type === "pong" || data === this.options.pongMessage) {
          return; // Heartbeat response, don't forward
        }
      } catch {
        // Not JSON, check raw string
        if (data === this.options.pongMessage) {
          return;
        }
      }
    }

    // Forward to handler
    try {
      const parsedData = typeof data === "string" ? JSON.parse(data) : data;
      this.events.onMessage?.(parsedData);
    } catch {
      this.events.onMessage?.(data);
    }
  }

  private handleConnectionFailure(): void {
    this.stopHeartbeat();

    if (this.reconnectAttempts >= this.options.maxReconnectAttempts) {
      this.setState("failed");
      this.events.onReconnectFailed?.();
      return;
    }

    this.setState("reconnecting");
    this.scheduleReconnect();
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
    }

    const delay = Math.min(
      this.options.initialReconnectDelay * Math.pow(this.options.reconnectDelayMultiplier, this.reconnectAttempts),
      this.options.maxReconnectDelay
    );

    // Add jitter (0-25%)
    const jitter = delay * Math.random() * 0.25;
    const finalDelay = Math.floor(delay + jitter);

    this.reconnectAttempts++;
    this.events.onReconnecting?.(this.reconnectAttempts, finalDelay);

    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, finalDelay);
  }

  private startHeartbeat(): void {
    this.stopHeartbeat();

    this.heartbeatTimer = setInterval(() => {
      if (this.isConnected && this.ws) {
        try {
          this.ws.send(this.options.heartbeatMessage);
          this.startHeartbeatTimeout();
        } catch (error) {
          console.error("[WebSocketManager] Heartbeat send failed:", error);
          this.handleConnectionFailure();
        }
      }
    }, this.options.heartbeatInterval);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
    this.resetHeartbeatTimeout();
  }

  private startHeartbeatTimeout(): void {
    this.resetHeartbeatTimeout();

    this.heartbeatTimeoutTimer = setTimeout(() => {
      console.warn("[WebSocketManager] Heartbeat timeout, reconnecting...");
      this.handleConnectionFailure();
    }, this.options.heartbeatTimeout);
  }

  private resetHeartbeatTimeout(): void {
    if (this.heartbeatTimeoutTimer) {
      clearTimeout(this.heartbeatTimeoutTimer);
      this.heartbeatTimeoutTimer = null;
    }
  }

  private queueMessage(message: string): void {
    if (this.messageQueue.length >= this.options.messageQueueSize) {
      // Remove oldest message
      this.messageQueue.shift();
    }
    this.messageQueue.push(message);
  }

  private flushMessageQueue(): void {
    if (!this.isConnected || !this.ws) return;

    while (this.messageQueue.length > 0) {
      const message = this.messageQueue.shift();
      if (message) {
        try {
          this.ws.send(message);
        } catch (error) {
          console.error("[WebSocketManager] Queue flush failed:", error);
          // Put message back and stop flushing
          this.messageQueue.unshift(message);
          break;
        }
      }
    }
  }

  private cleanup(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.stopHeartbeat();
  }
}

export default WebSocketManager;
