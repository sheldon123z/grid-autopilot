// ============================================
// Grid AutoPilot - WebSocket Manager
// ============================================

import type { Alarm, CEPMatch, WSMessage } from "../types";

export type WSSubscriptionTopic = "alarms" | "patterns" | "storms" | "metrics" | "aggregated" | "timeseries";

export interface WSConnectionConfig {
  url: string;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  heartbeatInterval?: number;
}

export type WSMessageHandler<T = unknown> = (message: WSMessage<T>) => void;

// ============================================
// WebSocket Manager Class
// ============================================

export class WebSocketManager {
  private ws: WebSocket | null = null;
  private config: Required<WSConnectionConfig>;
  private reconnectAttempts = 0;
  private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
  private heartbeatInterval: ReturnType<typeof setInterval> | null = null;
  private messageHandlers: Map<string, Set<WSMessageHandler>> = new Map();
  private subscribedTopics: Set<WSSubscriptionTopic> = new Set();
  private isConnecting = false;
  private lastPongTime: number = Date.now(); // Track last pong for timeout detection

  constructor(config: WSConnectionConfig) {
    this.config = {
      url: config.url,
      reconnectInterval: config.reconnectInterval ?? 3000,
      maxReconnectAttempts: config.maxReconnectAttempts ?? 10,
      heartbeatInterval: config.heartbeatInterval ?? 30000,
    };
  }

  // ============================================
  // Connection Management
  // ============================================

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        resolve();
        return;
      }

      if (this.isConnecting) {
        // Wait for existing connection attempt
        const checkConnection = setInterval(() => {
          if (this.ws?.readyState === WebSocket.OPEN) {
            clearInterval(checkConnection);
            resolve();
          }
        }, 100);
        return;
      }

      this.isConnecting = true;

      try {
        this.ws = new WebSocket(this.config.url);

        this.ws.onopen = () => {
          console.log("[WS] Connected to", this.config.url);
          this.isConnecting = false;
          this.reconnectAttempts = 0;
          this.startHeartbeat();

          // Re-subscribe to topics
          if (this.subscribedTopics.size > 0) {
            this.send({
              type: "subscribe",
              topics: Array.from(this.subscribedTopics),
            });
          }

          resolve();
        };

        this.ws.onclose = (event) => {
          console.log("[WS] Disconnected:", event.code, event.reason);
          this.isConnecting = false;
          this.stopHeartbeat();
          this.handleReconnect();
        };

        this.ws.onerror = (error) => {
          console.error("[WS] Error:", error);
          this.isConnecting = false;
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

  disconnect(): void {
    this.stopHeartbeat();
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.subscribedTopics.clear();
    this.reconnectAttempts = this.config.maxReconnectAttempts; // Prevent reconnect
  }

  private handleReconnect(): void {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.log("[WS] Max reconnect attempts reached");
      return;
    }

    this.reconnectAttempts++;
    console.log(`[WS] Reconnecting in ${this.config.reconnectInterval}ms (attempt ${this.reconnectAttempts})`);

    this.reconnectTimeout = setTimeout(() => {
      this.connect().catch((error) => {
        console.error("[WS] Reconnect failed:", error);
      });
    }, this.config.reconnectInterval);
  }

  // ============================================
  // Heartbeat
  // ============================================

  private startHeartbeat(): void {
    this.stopHeartbeat();
    this.lastPongTime = Date.now(); // Reset on connection start
    this.heartbeatInterval = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        // Check if we received a pong within 2x heartbeat interval
        const pongTimeout = this.config.heartbeatInterval * 2;
        if (Date.now() - this.lastPongTime > pongTimeout) {
          console.warn("[WS] Pong timeout detected, reconnecting...");
          this.ws?.close();
          this.scheduleReconnect();
          return;
        }
        this.send({ type: "ping" });
      }
    }, this.config.heartbeatInterval);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
      this.heartbeatInterval = null;
    }
  }

  // ============================================
  // Message Handling
  // ============================================

  private handleMessage(data: string): void {
    try {
      const message = JSON.parse(data) as WSMessage;

      // Handle pong - update last pong time for timeout detection
      if (message.type === "pong") {
        this.lastPongTime = Date.now();
        return;
      }

      // Dispatch to handlers
      const handlers = this.messageHandlers.get(message.type);
      if (handlers) {
        handlers.forEach((handler) => {
          try {
            handler(message);
          } catch (error) {
            console.error(`[WS] Handler error for type "${message.type}":`, error);
          }
        });
      }

      // Also dispatch to wildcard handlers
      const wildcardHandlers = this.messageHandlers.get("*");
      if (wildcardHandlers) {
        wildcardHandlers.forEach((handler) => {
          try {
            handler(message);
          } catch (error) {
            console.error("[WS] Wildcard handler error:", error);
          }
        });
      }
    } catch (error) {
      console.error("[WS] Failed to parse message:", error);
    }
  }

  // ============================================
  // Subscription Management
  // ============================================

  subscribe(topics: WSSubscriptionTopic | WSSubscriptionTopic[]): void {
    const topicArray = Array.isArray(topics) ? topics : [topics];

    topicArray.forEach((topic) => {
      this.subscribedTopics.add(topic);
    });

    if (this.ws?.readyState === WebSocket.OPEN) {
      this.send({
        type: "subscribe",
        topics: topicArray,
      });
    }
  }

  unsubscribe(topics: WSSubscriptionTopic | WSSubscriptionTopic[]): void {
    const topicArray = Array.isArray(topics) ? topics : [topics];

    topicArray.forEach((topic) => {
      this.subscribedTopics.delete(topic);
    });

    if (this.ws?.readyState === WebSocket.OPEN) {
      this.send({
        type: "unsubscribe",
        topics: topicArray,
      });
    }
  }

  // ============================================
  // Event Handlers
  // ============================================

  on<T = unknown>(type: string, handler: WSMessageHandler<T>): () => void {
    if (!this.messageHandlers.has(type)) {
      this.messageHandlers.set(type, new Set());
    }
    this.messageHandlers.get(type)!.add(handler as WSMessageHandler);

    // Return unsubscribe function
    return () => {
      this.off(type, handler);
    };
  }

  off<T = unknown>(type: string, handler: WSMessageHandler<T>): void {
    const handlers = this.messageHandlers.get(type);
    if (handlers) {
      handlers.delete(handler as WSMessageHandler);
      if (handlers.size === 0) {
        this.messageHandlers.delete(type);
      }
    }
  }

  // ============================================
  // Send
  // ============================================

  send(data: Record<string, unknown>): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    } else {
      console.warn("[WS] Cannot send - connection not open");
    }
  }

  // ============================================
  // Status
  // ============================================

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  get readyState(): number {
    return this.ws?.readyState ?? WebSocket.CLOSED;
  }

  get currentTopics(): WSSubscriptionTopic[] {
    return Array.from(this.subscribedTopics);
  }
}

// ============================================
// Singleton Instance for Alarms
// ============================================

let alarmWSManager: WebSocketManager | null = null;

export function getAlarmWebSocket(): WebSocketManager {
  if (!alarmWSManager) {
    alarmWSManager = new WebSocketManager({
      url: `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws/alarms`,
    });
  }
  return alarmWSManager;
}

// ============================================
// React Hook for WebSocket
// ============================================

import { useEffect, useState, useCallback, useRef, useMemo } from "react";

export interface UseWebSocketOptions {
  topics?: WSSubscriptionTopic[];
  autoConnect?: boolean;
  onMessage?: (message: WSMessage) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
}

export interface UseWebSocketReturn {
  isConnected: boolean;
  connect: () => Promise<void>;
  disconnect: () => void;
  subscribe: (topics: WSSubscriptionTopic | WSSubscriptionTopic[]) => void;
  unsubscribe: (topics: WSSubscriptionTopic | WSSubscriptionTopic[]) => void;
  send: (data: Record<string, unknown>) => void;
}

export function useAlarmWebSocket(options: UseWebSocketOptions = {}): UseWebSocketReturn {
  const {
    topics = ["alarms"],
    autoConnect = true,
    onMessage,
    onConnect,
    onDisconnect,
  } = options;

  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocketManager | null>(null);
  const onMessageRef = useRef(onMessage);
  const onConnectRef = useRef(onConnect);
  const onDisconnectRef = useRef(onDisconnect);

  // Keep refs updated
  useEffect(() => {
    onMessageRef.current = onMessage;
    onConnectRef.current = onConnect;
    onDisconnectRef.current = onDisconnect;
  });

  // Create stable topics key to prevent infinite re-renders
  // Sorting ensures ["a", "b"] and ["b", "a"] produce the same key
  const topicsKey = useMemo(() => [...topics].sort().join(","), [topics]);

  useEffect(() => {
    const ws = getAlarmWebSocket();
    wsRef.current = ws;

    // Set up message handler
    const unsubscribeMessage = ws.on("*", (message) => {
      onMessageRef.current?.(message);
    });

    // Connection status polling
    const checkConnection = setInterval(() => {
      const connected = ws.isConnected;
      setIsConnected((prev) => {
        if (prev !== connected) {
          if (connected) {
            onConnectRef.current?.();
          } else {
            onDisconnectRef.current?.();
          }
        }
        return connected;
      });
    }, 1000);

    // Auto connect
    if (autoConnect) {
      ws.connect()
        .then(() => {
          ws.subscribe(topics);
        })
        .catch(console.error);
    }

    return () => {
      unsubscribeMessage();
      clearInterval(checkConnection);
    };
  }, [autoConnect, topicsKey]);

  const connect = useCallback(async () => {
    if (wsRef.current) {
      await wsRef.current.connect();
      wsRef.current.subscribe(topics);
    }
  }, [topics]);

  const disconnect = useCallback(() => {
    wsRef.current?.disconnect();
  }, []);

  const subscribe = useCallback((newTopics: WSSubscriptionTopic | WSSubscriptionTopic[]) => {
    wsRef.current?.subscribe(newTopics);
  }, []);

  const unsubscribe = useCallback((topicsToRemove: WSSubscriptionTopic | WSSubscriptionTopic[]) => {
    wsRef.current?.unsubscribe(topicsToRemove);
  }, []);

  const send = useCallback((data: Record<string, unknown>) => {
    wsRef.current?.send(data);
  }, []);

  return {
    isConnected,
    connect,
    disconnect,
    subscribe,
    unsubscribe,
    send,
  };
}

// ============================================
// Typed Hook for Alarm Messages
// ============================================

export interface UseAlarmStreamReturn extends UseWebSocketReturn {
  alarms: Alarm[];
  cepMatches: CEPMatch[];
  clearAlarms: () => void;
}

export function useAlarmStream(options: Omit<UseWebSocketOptions, "topics"> = {}): UseAlarmStreamReturn {
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [cepMatches, setCepMatches] = useState<CEPMatch[]>([]);

  const handleMessage = useCallback((message: WSMessage) => {
    switch (message.type) {
      case "alarm":
        setAlarms((prev) => [message.data as Alarm, ...prev.slice(0, 99)]);
        break;
      case "pattern_match":
        setCepMatches((prev) => [message.data as CEPMatch, ...prev.slice(0, 49)]);
        break;
    }
    options.onMessage?.(message);
  }, [options.onMessage]);

  const wsReturn = useAlarmWebSocket({
    ...options,
    topics: ["alarms", "patterns", "storms"],
    onMessage: handleMessage,
  });

  const clearAlarms = useCallback(() => {
    setAlarms([]);
    setCepMatches([]);
  }, []);

  return {
    ...wsReturn,
    alarms,
    cepMatches,
    clearAlarms,
  };
}

// ============================================
// Time Series WebSocket Hook
// ============================================

export interface TimeSeriesDataPoint {
  timestamp: string;
  value: number;
  deviceId: string;
  measurementType: string;
  unit?: string;
}

export interface TimeSeriesStreamConfig {
  deviceId?: string;
  measurementType?: string;
  maxPoints?: number;
}

export interface UseTimeSeriesStreamReturn extends Omit<UseWebSocketReturn, "subscribe" | "unsubscribe"> {
  dataPoints: TimeSeriesDataPoint[];
  latestValue: TimeSeriesDataPoint | null;
  clearData: () => void;
  subscribeDevice: (deviceId: string, measurementType?: string) => void;
  unsubscribeDevice: (deviceId: string) => void;
}

let timeSeriesWSManager: WebSocketManager | null = null;

export function getTimeSeriesWebSocket(): WebSocketManager {
  if (!timeSeriesWSManager) {
    timeSeriesWSManager = new WebSocketManager({
      url: `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws/timeseries`,
      reconnectInterval: 2000,
      maxReconnectAttempts: 15,
      heartbeatInterval: 20000,
    });
  }
  return timeSeriesWSManager;
}

export function useTimeSeriesStream(
  config: TimeSeriesStreamConfig = {},
  options: Omit<UseWebSocketOptions, "topics"> = {}
): UseTimeSeriesStreamReturn {
  const { deviceId, measurementType, maxPoints = 500 } = config;
  const [dataPoints, setDataPoints] = useState<TimeSeriesDataPoint[]>([]);
  const [latestValue, setLatestValue] = useState<TimeSeriesDataPoint | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocketManager | null>(null);
  const onMessageRef = useRef(options.onMessage);
  const onConnectRef = useRef(options.onConnect);
  const onDisconnectRef = useRef(options.onDisconnect);

  // Keep refs updated
  useEffect(() => {
    onMessageRef.current = options.onMessage;
    onConnectRef.current = options.onConnect;
    onDisconnectRef.current = options.onDisconnect;
  });

  const handleMessage = useCallback((message: WSMessage) => {
    if (message.type === "timeseries_data" || message.type === "timeseries") {
      const point = message.data as TimeSeriesDataPoint;
      setLatestValue(point);
      setDataPoints((prev) => {
        const newPoints = [...prev, point];
        // Keep only the last maxPoints
        if (newPoints.length > maxPoints) {
          return newPoints.slice(-maxPoints);
        }
        return newPoints;
      });
    }
    onMessageRef.current?.(message);
  }, [maxPoints]);

  useEffect(() => {
    const ws = getTimeSeriesWebSocket();
    wsRef.current = ws;

    // Set up message handler
    const unsubscribeMessage = ws.on("*", handleMessage);

    // Connection status polling
    const checkConnection = setInterval(() => {
      const connected = ws.isConnected;
      setIsConnected((prev) => {
        if (prev !== connected) {
          if (connected) {
            onConnectRef.current?.();
          } else {
            onDisconnectRef.current?.();
          }
        }
        return connected;
      });
    }, 1000);

    // Auto connect and subscribe if deviceId provided
    if (options.autoConnect !== false) {
      ws.connect()
        .then(() => {
          ws.subscribe("timeseries");
          if (deviceId) {
            ws.send({
              type: "subscribe_device",
              deviceId,
              measurementType: measurementType || "all",
            });
          }
        })
        .catch(console.error);
    }

    return () => {
      unsubscribeMessage();
      clearInterval(checkConnection);
    };
  }, [deviceId, measurementType, handleMessage, options.autoConnect]);

  const connect = useCallback(async () => {
    if (wsRef.current) {
      await wsRef.current.connect();
      wsRef.current.subscribe("timeseries");
    }
  }, []);

  const disconnect = useCallback(() => {
    wsRef.current?.disconnect();
  }, []);

  const subscribeDevice = useCallback((newDeviceId: string, newMeasurementType?: string) => {
    if (wsRef.current?.isConnected) {
      wsRef.current.send({
        type: "subscribe_device",
        deviceId: newDeviceId,
        measurementType: newMeasurementType || "all",
      });
    }
  }, []);

  const unsubscribeDevice = useCallback((deviceIdToRemove: string) => {
    if (wsRef.current?.isConnected) {
      wsRef.current.send({
        type: "unsubscribe_device",
        deviceId: deviceIdToRemove,
      });
    }
  }, []);

  const send = useCallback((data: Record<string, unknown>) => {
    wsRef.current?.send(data);
  }, []);

  const clearData = useCallback(() => {
    setDataPoints([]);
    setLatestValue(null);
  }, []);

  return {
    isConnected,
    connect,
    disconnect,
    send,
    dataPoints,
    latestValue,
    clearData,
    subscribeDevice,
    unsubscribeDevice,
  };
}
