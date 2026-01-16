// ============================================
// FCDS Adapter - Fault Collaborative Decision System
// ============================================

import { BaseAdapter, AdapterConfig, AdapterOptions } from "./BaseAdapter";
import { EventTopics } from "../events";

export class FCDSAdapter extends BaseAdapter {
  constructor(config: AdapterConfig, options: AdapterOptions) {
    super(
      {
        ...config,
        baseURL: config.baseURL || "/api/fcds",
      },
      options
    );
  }

  async initialize(): Promise<void> {
    console.log("[FCDSAdapter] Initializing...");
    console.log("[FCDSAdapter] Initialized");
  }

  dispose(): void {
    console.log("[FCDSAdapter] Disposing...");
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
    return "FCDS";
  }

  // ========================================
  // FCDS-Specific Methods
  // ========================================

  async submitAlarm(alarm: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/alarm/v1/alarms`, alarm);
    this.eventBus.publish(EventTopics.FCDS_ALARM_RECEIVED, response);
    return response;
  }

  async getAggregatedAlarms(params?: any) {
    const response = await this.httpClient.get(`${this.config.baseURL}/alarm/v1/aggregated`, {
      params,
    });
    this.eventBus.publish(EventTopics.FCDS_ALARM_AGGREGATED, response);
    return response;
  }

  async diagnoseFault(params: any) {
    this.eventBus.publish(EventTopics.FCDS_DIAGNOSIS_STARTED, params);
    const response = await this.httpClient.post(`${this.config.baseURL}/diagnosis/v1/diagnose`, params);
    this.eventBus.publish(EventTopics.FCDS_DIAGNOSIS_COMPLETED, response);
    return response;
  }

  async locateFault(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/diagnosis/v1/locate`, params);
  }

  async evaluateSituation(params: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/situation/v1/evaluate`, params);
    this.eventBus.publish(EventTopics.FCDS_SITUATION_EVALUATED, response);
    return response;
  }

  async getCurrentSituation() {
    return this.httpClient.get(`${this.config.baseURL}/situation/v1/status`);
  }

  async makeDecision(params: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/decision/v1/decide`, params);
    this.eventBus.publish(EventTopics.FCDS_DECISION_MADE, response);
    return response;
  }

  async explainDecision(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/decision/v1/explain`, params);
  }
}
