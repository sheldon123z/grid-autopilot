// ============================================
// GMCP Adapter - Grid Multi-modal Cognition Platform
// ============================================

import { BaseAdapter, AdapterConfig, AdapterOptions } from "./BaseAdapter";
import { EventTopics } from "../events";

export class GMCPAdapter extends BaseAdapter {
  constructor(config: AdapterConfig, options: AdapterOptions) {
    super(
      {
        ...config,
        baseURL: config.baseURL || "/api/gmcp",
        wsURL: config.wsURL || "ws://localhost:8001/ws/digital-twin",
      },
      options
    );
  }

  async initialize(): Promise<void> {
    console.log("[GMCPAdapter] Initializing...");

    // Connect WebSocket for digital twin updates
    if (this.wsManager) {
      await this.wsManager.connect();

      // Subscribe to grid state updates
      this.wsManager.subscribe("grid-state", (data) => {
        this.eventBus.publish(EventTopics.GMCP_DIGITAL_TWIN_UPDATED, data);
      });

      // Subscribe to topology updates
      this.wsManager.subscribe("topology", (data) => {
        this.eventBus.publish(EventTopics.GMCP_TOPOLOGY_UPDATED, data);
      });

      this.eventBus.publish(EventTopics.WS_CONNECTED, { url: this.config.wsURL! });
    }

    console.log("[GMCPAdapter] Initialized");
  }

  dispose(): void {
    console.log("[GMCPAdapter] Disposing...");
    if (this.wsManager) {
      this.wsManager.destroy();
    }
  }

  async healthCheck(): Promise<boolean> {
    try {
      await this.httpClient.get(`${this.config.baseURL}/health`);
      return true;
    } catch {
      return false;
    }
  }

  getName(): string {
    return "GMCP";
  }

  // ========================================
  // GMCP-Specific Methods
  // ========================================

  async getDataSources() {
    return this.httpClient.get(`${this.config.baseURL}/data-ingestion/api/v1/sources`);
  }

  async analyzeTimeSeries(data: any) {
    return this.httpClient.post(`${this.config.baseURL}/time-series/api/v1/analyze`, data);
  }

  async analyzeTopology(graph: any) {
    return this.httpClient.post(`${this.config.baseURL}/topology/api/v1/analyze`, graph);
  }

  async queryKnowledge(cypherQuery: string) {
    return this.httpClient.post(`${this.config.baseURL}/knowledge/api/v1/query`, {
      query: cypherQuery,
    });
  }

  async validateConsistency(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/consistency/api/v1/validate`, params);
  }
}
