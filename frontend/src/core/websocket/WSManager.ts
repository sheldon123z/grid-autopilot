// ============================================
// WebSocket Manager
// ============================================

import type {
  WSConfig,
  MessageHandler,
  ConnectionHandler,
  ErrorHandler,
  WSMessage,
  WSManagerStats,
  WSReadyState,
} from "./types";

export class WSManager {
  private ws: WebSocket | null = null;
  private config: WSConfig;
  private messageHandlers: Map<string, Set<MessageHandler>> = new Map();
  private connectionHandlers: Set<ConnectionHandler> = new Set();
  private errorHandlers: Set<ErrorHandler> = new Set();
  private closeHandlers: Set<ConnectionHandler> = new Set();
  private reconnectAttempts = 0;
  private heartbeatTimer: number | null = null;
  private reconnectTimer: number | null = null;
  private stats: Omit<WSManagerStats, "readyState"> = {
    connected: false,
    reconnectAttempts: 0,
    messagesReceived: 0,
    messagesSent: 0,
  };
  private destroyed = false;

  constructor(config: WSConfig) {
    this.config = {
      ...config,
      reconnect: {
        enabled: true,
        maxAttempts: 5,
        delay: 3000,
        ...config.reconnect,
      },
      heartbeat: {
        enabled: true,
        interval: 30000,
        message: "ping",
        ...config.heartbeat,
      },
      debug: config.debug ?? false,
    };
  }

  // ============================================
  // Connection Management
  // ============================================

  connect(): Promise<void> {
    if (this.destroyed) {
      return Promise.reject(new Error("WSManager has been destroyed"));
    }

    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.log("Already connected");
      return Promise.resolve();
    }

    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.config.url, this.config.protocols);

        const onOpen = (event: Event) => {
          this.log("Connected to", this.config.url);
          this.reconnectAttempts = 0;
          this.stats.connected = true;
          this.stats.connectedAt = Date.now();
          this.stats.reconnectAttempts = 0;
          this.startHeartbeat();
          this.connectionHandlers.forEach((handler) => {
            try {
              handler(event);
            } catch (error) {
              this.error("Connection handler error:", error);
            }
          });
          resolve();
        };

        const onError = (event: Event) => {
          this.error("WebSocket error:", event);
          this.stats.lastError = "Connection error";
          this.errorHandlers.forEach((handler) => {
            try {
              handler(event);
            } catch (error) {
              this.error("Error handler error:", error);
            }
          });

          if (this.ws?.readyState !== WebSocket.OPEN) {
            reject(new Error("Failed to connect"));
          }
        };

        this.ws.onopen = onOpen;
        this.ws.onerror = onError;

        this.ws.onmessage = (event) => {
          this.stats.messagesReceived++;
          this.handleMessage(event);
        };

        this.ws.onclose = (event) => {
          this.log("Disconnected", {
            code: event.code,
            reason: event.reason,
            wasClean: event.wasClean,
          });
          this.stats.connected = false;
          this.stopHeartbeat();
          this.closeHandlers.forEach((handler) => {
            try {
              handler(event);
            } catch (error) {
              this.error("Close handler error:", error);
            }
          });
          if (!event.wasClean && !this.destroyed) {
            this.attemptReconnect();
          }
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  disconnect(): void {
    this.destroyed = false; // Allow manual disconnect without preventing reconnection
    if (this.ws) {
      const ws = this.ws;
      this.ws = null;
      ws.close(1000, "Client disconnect");
      this.stopHeartbeat();
      this.clearReconnectTimer();
      this.stats.connected = false;
    }
  }

  destroy(): void {
    this.destroyed = true;
    this.disconnect();
    this.messageHandlers.clear();
    this.connectionHandlers.clear();
    this.errorHandlers.clear();
    this.closeHandlers.clear();
  }

  // ============================================
  // Message Handling
  // ============================================

  send<T = any>(data: T, topic?: string): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.error("Cannot send message: WebSocket not connected");
      return false;
    }

    try {
      const message: WSMessage<T> = {
        topic,
        data,
        timestamp: Date.now(),
      };

      this.ws.send(JSON.stringify(message));
      this.stats.messagesSent++;
      return true;
    } catch (error) {
      this.error("Failed to send message:", error);
      return false;
    }
  }

  sendRaw(data: string | ArrayBuffer | Blob): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.error("Cannot send raw message: WebSocket not connected");
      return false;
    }

    try {
      this.ws.send(data);
      this.stats.messagesSent++;
      return true;
    } catch (error) {
      this.error("Failed to send raw message:", error);
      return false;
    }
  }

  subscribe<T = any>(topic: string, handler: MessageHandler<T>): () => void {
    if (!this.messageHandlers.has(topic)) {
      this.messageHandlers.set(topic, new Set());
    }
    this.messageHandlers.get(topic)!.add(handler);

    this.log(`Subscribed to topic: ${topic}`);

    // Return unsubscribe function
    return () => {
      const handlers = this.messageHandlers.get(topic);
      if (handlers) {
        handlers.delete(handler);
        if (handlers.size === 0) {
          this.messageHandlers.delete(topic);
          this.log(`Unsubscribed from topic: ${topic}`);
        }
      }
    };
  }

  subscribeAll<T = any>(handler: MessageHandler<T>): () => void {
    return this.subscribe("*", handler);
  }

  private handleMessage(event: MessageEvent): void {
    try {
      const parsed = JSON.parse(event.data) as WSMessage;
      const topic = parsed.topic || "default";

      // Notify topic-specific handlers
      const topicHandlers = this.messageHandlers.get(topic);
      if (topicHandlers) {
        topicHandlers.forEach((handler) => {
          try {
            handler(parsed.data);
          } catch (error) {
            this.error(`Handler error for topic "${topic}":`, error);
          }
        });
      }

      // Notify wildcard handlers
      const wildcardHandlers = this.messageHandlers.get("*");
      if (wildcardHandlers) {
        wildcardHandlers.forEach((handler) => {
          try {
            handler(parsed.data);
          } catch (error) {
            this.error("Wildcard handler error:", error);
          }
        });
      }
    } catch (error) {
      // Not JSON, treat as raw message
      const rawHandlers = this.messageHandlers.get("__raw__");
      if (rawHandlers) {
        rawHandlers.forEach((handler) => {
          try {
            handler(event.data);
          } catch (error) {
            this.error("Raw handler error:", error);
          }
        });
      }
    }
  }

  // ============================================
  // Event Handlers
  // ============================================

  onConnection(handler: ConnectionHandler): () => void {
    this.connectionHandlers.add(handler);
    return () => this.connectionHandlers.delete(handler);
  }

  onError(handler: ErrorHandler): () => void {
    this.errorHandlers.add(handler);
    return () => this.errorHandlers.delete(handler);
  }

  onClose(handler: ConnectionHandler): () => void {
    this.closeHandlers.add(handler);
    return () => this.closeHandlers.delete(handler);
  }

  // ============================================
  // Reconnection Logic
  // ============================================

  private attemptReconnect(): void {
    const { reconnect } = this.config;
    if (!reconnect?.enabled || this.destroyed) return;

    if (this.reconnectAttempts < reconnect.maxAttempts) {
      this.reconnectAttempts++;
      this.stats.reconnectAttempts = this.reconnectAttempts;

      const delay = Math.min(
        reconnect.delay * Math.pow(1.5, this.reconnectAttempts - 1),
        30000
      );

      this.log(
        `Reconnecting (${this.reconnectAttempts}/${reconnect.maxAttempts}) in ${delay}ms...`
      );

      this.reconnectTimer = window.setTimeout(() => {
        this.connect().catch((error) => {
          this.error("Reconnect failed:", error);
          this.attemptReconnect();
        });
      }, delay);
    } else {
      this.error(
        `Max reconnect attempts (${reconnect.maxAttempts}) reached`
      );
      this.stats.lastError = "Max reconnect attempts reached";
    }
  }

  private clearReconnectTimer(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  // ============================================
  // Heartbeat Mechanism
  // ============================================

  private startHeartbeat(): void {
    const { heartbeat } = this.config;
    if (!heartbeat?.enabled) return;

    this.stopHeartbeat(); // Clear any existing heartbeat

    this.heartbeatTimer = window.setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        const message =
          typeof heartbeat.message === "string"
            ? heartbeat.message
            : JSON.stringify(heartbeat.message);

        try {
          this.ws.send(message);
          this.log("Heartbeat sent");
        } catch (error) {
          this.error("Heartbeat failed:", error);
        }
      }
    }, heartbeat.interval);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  // ============================================
  // Status and Statistics
  // ============================================

  getStats(): WSManagerStats {
    return {
      ...this.stats,
      readyState: (this.ws?.readyState ?? WebSocket.CLOSED) as WSReadyState,
      uptime: this.stats.connectedAt
        ? Date.now() - this.stats.connectedAt
        : undefined,
    };
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  getReadyState(): WSReadyState {
    return (this.ws?.readyState ?? WebSocket.CLOSED) as WSReadyState;
  }

  // ============================================
  // Logging
  // ============================================

  private log(...args: any[]): void {
    if (this.config.debug) {
      console.log("[WSManager]", ...args);
    }
  }

  private error(...args: any[]): void {
    console.error("[WSManager]", ...args);
  }
}
