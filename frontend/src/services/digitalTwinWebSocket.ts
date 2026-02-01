// ============================================
// Digital Twin WebSocket Client
// ============================================

import type { WSMessage, EquipmentMeasurements, PowerFlowData } from "../types/digitalTwin";

type MessageHandler<T> = (message: T) => void;
type ConnectionHandler = () => void;
type ErrorHandler = (error: Error) => void;
type MockModeHandler = (reason: string) => void;

// Environment check
const isDevelopment = import.meta.env.DEV;
const ALLOW_MOCK_FALLBACK = isDevelopment;

interface WebSocketOptions {
  onConnect?: ConnectionHandler;
  onDisconnect?: ConnectionHandler;
  onError?: ErrorHandler;
  /** Called when WebSocket falls back to mock mode (development only) */
  onMockMode?: MockModeHandler;
  reconnectAttempts?: number;
  reconnectInterval?: number;
  url?: string;
}

export class DigitalTwinWebSocket {
  private ws: WebSocket | null = null;
  private url: string;
  private options: WebSocketOptions;
  private handlers: Map<string, Set<MessageHandler<unknown>>> = new Map();
  private reconnectCount = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private isIntentionalClose = false;
  private mockInterval: ReturnType<typeof setInterval> | null = null;
  private useMock = false;

  constructor(options: WebSocketOptions = {}) {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    this.url = options.url || `${protocol}//${window.location.host}/ws/digital-twin`;
    this.options = {
      reconnectAttempts: 5,
      reconnectInterval: 3000,
      ...options,
    };
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        resolve();
        return;
      }

      this.isIntentionalClose = false;

      const enterMockMode = (reason: string) => {
        if (!ALLOW_MOCK_FALLBACK) {
          const error = new Error(`WebSocket connection failed: ${reason}`);
          this.options.onError?.(error);
          reject(error);
          return;
        }

        console.warn(`[DEV] WebSocket ${reason}, using mock mode`);
        this.useMock = true;
        this.startMockUpdates();
        this.options.onMockMode?.(reason);
        resolve();
      };

      try {
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
          this.reconnectCount = 0;
          this.useMock = false;
          this.options.onConnect?.();
          resolve();
        };

        this.ws.onclose = () => {
          this.options.onDisconnect?.();

          if (!this.isIntentionalClose && this.shouldReconnect()) {
            this.scheduleReconnect();
          }
        };

        this.ws.onerror = (event) => {
          // Only enter mock mode if not already in mock mode
          if (!this.useMock) {
            enterMockMode("connection failed");
          }
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WSMessage = JSON.parse(event.data);
            this.dispatchMessage(message);
          } catch (error) {
            console.error("Failed to parse WebSocket message:", error);
            this.options.onError?.(
              error instanceof Error ? error : new Error("Failed to parse WebSocket message")
            );
          }
        };

        // Set timeout for connection
        setTimeout(() => {
          if (this.ws?.readyState !== WebSocket.OPEN && !this.useMock) {
            enterMockMode("connection timeout");
          }
        }, 5000);
      } catch (error) {
        enterMockMode("not available");
      }
    });
  }

  disconnect(): void {
    this.isIntentionalClose = true;

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    if (this.mockInterval) {
      clearInterval(this.mockInterval);
      this.mockInterval = null;
    }

    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }

    this.useMock = false;
  }

  on<T extends WSMessage["type"]>(
    type: T,
    handler: MessageHandler<Extract<WSMessage, { type: T }>>
  ): () => void {
    if (!this.handlers.has(type)) {
      this.handlers.set(type, new Set());
    }

    this.handlers.get(type)!.add(handler as MessageHandler<unknown>);

    // Return unsubscribe function
    return () => {
      this.handlers.get(type)?.delete(handler as MessageHandler<unknown>);
    };
  }

  off<T extends WSMessage["type"]>(
    type: T,
    handler?: MessageHandler<Extract<WSMessage, { type: T }>>
  ): void {
    if (handler) {
      this.handlers.get(type)?.delete(handler as MessageHandler<unknown>);
    } else {
      this.handlers.delete(type);
    }
  }

  onAny(handler: MessageHandler<WSMessage>): () => void {
    if (!this.handlers.has("*")) {
      this.handlers.set("*", new Set());
    }

    this.handlers.get("*")!.add(handler as MessageHandler<unknown>);

    return () => {
      this.handlers.get("*")?.delete(handler as MessageHandler<unknown>);
    };
  }

  send(message: object): void {
    if (this.useMock) {
      console.log("Mock WebSocket send:", message);
      return;
    }

    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn("WebSocket not connected, message not sent");
    }
  }

  get isConnected(): boolean {
    return this.useMock || this.ws?.readyState === WebSocket.OPEN;
  }

  get isMockMode(): boolean {
    return this.useMock;
  }

  private dispatchMessage(message: WSMessage): void {
    const handlers = this.handlers.get(message.type);
    handlers?.forEach((handler) => handler(message));

    // Also dispatch to wildcard handlers
    const wildcardHandlers = this.handlers.get("*");
    wildcardHandlers?.forEach((handler) => handler(message));
  }

  private shouldReconnect(): boolean {
    return this.reconnectCount < (this.options.reconnectAttempts ?? 5);
  }

  private scheduleReconnect(): void {
    this.reconnectCount++;
    const delay = this.options.reconnectInterval ?? 3000;

    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectCount})`);

    this.reconnectTimer = setTimeout(() => {
      this.connect().catch(() => {
        // Reconnect will be scheduled again by onclose handler
      });
    }, delay);
  }

  private startMockUpdates(): void {
    if (this.mockInterval) return;

    // Equipment IDs for mock updates
    const equipmentIds = [
      "TR-001", "TR-002", "TR-003", "TR-004", "TR-005", "TR-006",
      "BRK-001", "BRK-002", "BRK-003", "BRK-004", "BRK-005", "BRK-006",
      "GEN-001", "GEN-002",
    ];

    const branchIds = [
      "EDGE-001", "EDGE-002", "EDGE-003", "EDGE-004", "EDGE-005",
    ];

    this.mockInterval = setInterval(() => {
      // 30% chance of equipment update
      if (Math.random() < 0.3) {
        const equipmentId = equipmentIds[Math.floor(Math.random() * equipmentIds.length)];
        const measurements: Partial<EquipmentMeasurements> = {
          voltage: 220 + (Math.random() - 0.5) * 10,
          current: 200 + (Math.random() - 0.5) * 50,
          activePower: 100 + (Math.random() - 0.5) * 20,
          temperature: 50 + (Math.random() - 0.5) * 10,
          loadingPercent: 60 + (Math.random() - 0.5) * 20,
        };

        const message: WSMessage = {
          type: "equipment_update",
          data: {
            equipmentId,
            measurements,
            status: Math.random() > 0.95 ? "warning" : undefined,
          },
          timestamp: new Date().toISOString(),
        };

        this.dispatchMessage(message);
      }

      // 20% chance of power flow update
      if (Math.random() < 0.2) {
        const flows: PowerFlowData[] = branchIds.slice(0, 3).map(branchId => ({
          branchId,
          fromEquipment: `SUB-00${Math.floor(Math.random() * 3) + 1}`,
          toEquipment: `TR-00${Math.floor(Math.random() * 6) + 1}`,
          activePowerMW: 50 + Math.random() * 100,
          reactivePowerMVAR: 10 + Math.random() * 30,
          currentA: 200 + Math.random() * 200,
          loadingPercent: 40 + Math.random() * 40,
          direction: Math.random() > 0.5 ? "forward" : "reverse",
          status: Math.random() > 0.9 ? "overload" : "normal",
        }));

        const message: WSMessage = {
          type: "power_flow_update",
          data: flows,
          timestamp: new Date().toISOString(),
        };

        this.dispatchMessage(message);
      }

      // 5% chance of topology change
      if (Math.random() < 0.05) {
        const message: WSMessage = {
          type: "topology_change",
          data: {
            action: Math.random() > 0.5 ? "open" : "close",
            edgeId: branchIds[Math.floor(Math.random() * branchIds.length)],
          },
          timestamp: new Date().toISOString(),
        };

        this.dispatchMessage(message);
      }

      // 2% chance of fault alert
      if (Math.random() < 0.02) {
        const message: WSMessage = {
          type: "fault_alert",
          data: {
            equipmentId: equipmentIds[Math.floor(Math.random() * equipmentIds.length)],
            faultType: ["overcurrent", "overvoltage", "overtemperature", "ground_fault"][Math.floor(Math.random() * 4)],
            severity: Math.random() > 0.5 ? "warning" : "critical",
            affectedEquipment: equipmentIds.slice(0, Math.floor(Math.random() * 3) + 1),
          },
          timestamp: new Date().toISOString(),
        };

        this.dispatchMessage(message);
      }
    }, 2000); // Update every 2 seconds
  }
}

// ============================================
// Singleton Instance Management
// ============================================

let instance: DigitalTwinWebSocket | null = null;

export function getDigitalTwinWebSocket(
  options?: WebSocketOptions
): DigitalTwinWebSocket {
  if (!instance) {
    instance = new DigitalTwinWebSocket(options);
  }
  return instance;
}

export function resetDigitalTwinWebSocket(): void {
  instance?.disconnect();
  instance = null;
}
