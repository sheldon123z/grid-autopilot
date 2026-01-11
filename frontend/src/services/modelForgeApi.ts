// ============================================
// Model Forge API Client
// ============================================

import type {
  ModelGenerationRequest,
  ModelGenerationResult,
  ModelGenerationStatus,
} from "../types/modelForge";

const API_BASE = "/api/model-forge";

export const modelForgeApi = {
  /**
   * Generate a 3D model from text description
   */
  generateModel: async (
    request: ModelGenerationRequest
  ): Promise<ModelGenerationResult> => {
    const res = await fetch(`${API_BASE}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
    
    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: "Failed to generate model" }));
      throw new Error(error.detail || "Failed to generate model");
    }
    
    return await res.json();
  },

  /**
   * Check generation status
   */
  getStatus: async (jobId: string): Promise<ModelGenerationStatus> => {
    const res = await fetch(`${API_BASE}/status/${jobId}`);
    
    if (!res.ok) {
      throw new Error("Failed to get generation status");
    }
    
    return await res.json();
  },

  /**
   * List all generated models
   */
  listModels: async (): Promise<ModelGenerationResult[]> => {
    const res = await fetch(`${API_BASE}/models`);
    
    if (!res.ok) {
      throw new Error("Failed to list models");
    }
    
    const data = await res.json();
    return data.models || [];
  },

  /**
   * Get model details
   */
  getModel: async (jobId: string): Promise<ModelGenerationResult> => {
    const res = await fetch(`${API_BASE}/models/${jobId}`);
    
    if (!res.ok) {
      throw new Error("Failed to get model details");
    }
    
    return await res.json();
  },

  /**
   * Delete a generated model
   */
  deleteModel: async (jobId: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/models/${jobId}`, {
      method: "DELETE",
    });
    
    if (!res.ok) {
      throw new Error("Failed to delete model");
    }
  },
};
