// ============================================
// Base Adapter - Platform Adapter Interface
// ============================================

import { HttpClient } from "../http";
import { WSManager } from "../websocket";
import { EventBus } from "../events";

// ============================================
// Types
// ============================================

export interface AdapterConfig {
  baseURL?: string;
  wsURL?: string;
  timeout?: number;
  headers?: Record<string, string>;
}

export interface AdapterOptions {
  httpClient: HttpClient;
  eventBus: EventBus;
}

// ============================================
// Base Adapter Abstract Class
// ============================================

export abstract class BaseAdapter {
  protected httpClient: HttpClient;
  protected wsManager?: WSManager;
  protected eventBus: EventBus;
  protected config: AdapterConfig;

  constructor(config: AdapterConfig, options: AdapterOptions) {
    this.config = config;
    this.httpClient = options.httpClient;
    this.eventBus = options.eventBus;

    // Initialize WebSocket if URL provided
    if (config.wsURL) {
      this.wsManager = new WSManager({
        url: config.wsURL,
        reconnect: {
          enabled: true,
          maxAttempts: 5,
          delay: 3000,
        },
        heartbeat: {
          enabled: true,
          interval: 30000,
          message: "ping",
        },
        debug: false,
      });
    }
  }

  /**
   * Initialize the adapter (connect WebSocket, etc.)
   */
  abstract initialize(): Promise<void>;

  /**
   * Cleanup resources
   */
  abstract dispose(): void;

  /**
   * Health check
   */
  abstract healthCheck(): Promise<boolean>;

  /**
   * Get adapter name
   */
  abstract getName(): string;
}
