// ============================================
// ISDP Adapter - Intelligent Scheduling Decision Platform
// ============================================

import { BaseAdapter, AdapterConfig, AdapterOptions } from "./BaseAdapter";
import { EventTopics } from "../events";

export class ISDPAdapter extends BaseAdapter {
  constructor(config: AdapterConfig, options: AdapterOptions) {
    super(
      {
        ...config,
        baseURL: config.baseURL || "/api/isdp",
      },
      options
    );
  }

  async initialize(): Promise<void> {
    console.log("[ISDPAdapter] Initializing...");
    console.log("[ISDPAdapter] Initialized");
  }

  dispose(): void {
    console.log("[ISDPAdapter] Disposing...");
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
    return "ISDP";
  }

  // ========================================
  // ISDP-Specific Methods
  // ========================================

  async chatCompletion(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/llm/v1/chat/completions`, params);
  }

  async createSchedule(params: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/scheduling/v1/schedule`, params);
    this.eventBus.publish(EventTopics.ISDP_PLAN_CREATED, response);
    return response;
  }

  async validatePlan(planId: string) {
    const response = await this.httpClient.post(`${this.config.baseURL}/scheduling/v1/validate`, {
      planId,
    });
    this.eventBus.publish(EventTopics.ISDP_PLAN_VALIDATED, { planId, ...response });
    return response;
  }

  async assessRisk(params: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/risk/v1/risk-assessment`, params);
    this.eventBus.publish(EventTopics.ISDP_RISK_ASSESSMENT_COMPLETED, response);
    return response;
  }

  async generateTicket(params: any) {
    const response = await this.httpClient.post(`${this.config.baseURL}/ticket/v1/generate`, params);
    this.eventBus.publish(EventTopics.ISDP_TICKET_GENERATED, response);
    return response;
  }

  async searchKnowledge(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/retrieval/v1/search`, params);
  }

  async ragQuery(params: any) {
    return this.httpClient.post(`${this.config.baseURL}/retrieval/v1/rag`, params);
  }
}
