// ============================================
// LLM Config Store - Runtime Configuration
// ============================================

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { LLMProviderType } from "../../../types/llm";
import { eventBus, EventTopics } from "../../../core/events";

// ============================================
// Types
// ============================================

interface LLMRuntimeConfig {
  temperature: number;
  maxTokens: number;
  topP: number;
  topK: number;
  repeatPenalty: number;
  streaming: boolean;
  systemPrompt?: string;
}

interface ConfigStoreState {
  // State
  globalDefaults: LLMRuntimeConfig;
  providerConfigs: Record<LLMProviderType, Partial<LLMRuntimeConfig>>;

  // Actions
  getConfig: (providerId: LLMProviderType) => LLMRuntimeConfig;
  updateConfig: (providerId: LLMProviderType, config: Partial<LLMRuntimeConfig>) => void;
  updateGlobalDefaults: (config: Partial<LLMRuntimeConfig>) => void;
  resetConfig: (providerId: LLMProviderType) => void;
  resetAllConfigs: () => void;
  validateConfig: (config: Partial<LLMRuntimeConfig>) => { valid: boolean; errors: string[] };
}

// ============================================
// Constants
// ============================================

const DEFAULT_CONFIG: LLMRuntimeConfig = {
  temperature: 0.7,
  maxTokens: 2048,
  topP: 0.9,
  topK: 40,
  repeatPenalty: 1.1,
  streaming: true,
};

// ============================================
// Validation Rules
// ============================================

const CONFIG_CONSTRAINTS = {
  temperature: { min: 0, max: 2, step: 0.1 },
  maxTokens: { min: 1, max: 32768, step: 1 },
  topP: { min: 0, max: 1, step: 0.01 },
  topK: { min: 1, max: 100, step: 1 },
  repeatPenalty: { min: 0.1, max: 2, step: 0.1 },
};

function validateConfigValue(
  key: keyof typeof CONFIG_CONSTRAINTS,
  value: number
): string | null {
  const constraint = CONFIG_CONSTRAINTS[key];
  if (!constraint) return null;

  if (value < constraint.min) {
    return `${key} must be at least ${constraint.min}`;
  }
  if (value > constraint.max) {
    return `${key} must be at most ${constraint.max}`;
  }

  return null;
}

// ============================================
// Config Store
// ============================================

export const useConfigStore = create<ConfigStoreState>()(
  persist(
    (set, get) => ({
      // Initial state
      globalDefaults: DEFAULT_CONFIG,
      providerConfigs: {} as Record<LLMProviderType, Partial<LLMRuntimeConfig>>,

      // ========================================
      // Configuration Management
      // ========================================

      getConfig: (providerId: LLMProviderType) => {
        const { globalDefaults, providerConfigs } = get();
        const providerConfig = providerConfigs[providerId];

        // Merge global defaults with provider-specific config
        return {
          ...globalDefaults,
          ...providerConfig,
        };
      },

      updateConfig: (providerId: LLMProviderType, config: Partial<LLMRuntimeConfig>) => {
        // Validate config
        const validation = get().validateConfig(config);
        if (!validation.valid) {
          console.error(`[ConfigStore] Invalid config for ${providerId}:`, validation.errors);
          return;
        }

        const { providerConfigs } = get();

        set({
          providerConfigs: {
            ...providerConfigs,
            [providerId]: {
              ...providerConfigs[providerId],
              ...config,
            },
          },
        });

        // Publish event
        eventBus.publish(EventTopics.LLM_CONFIG_UPDATED, { providerId, config });

        console.log(`[ConfigStore] Updated config for ${providerId}`);
      },

      updateGlobalDefaults: (config: Partial<LLMRuntimeConfig>) => {
        // Validate config
        const validation = get().validateConfig(config);
        if (!validation.valid) {
          console.error("[ConfigStore] Invalid global config:", validation.errors);
          return;
        }

        set({
          globalDefaults: {
            ...get().globalDefaults,
            ...config,
          },
        });

        console.log("[ConfigStore] Updated global defaults");
      },

      resetConfig: (providerId: LLMProviderType) => {
        const { providerConfigs } = get();
        const newConfigs = { ...providerConfigs };
        delete newConfigs[providerId];

        set({ providerConfigs: newConfigs });

        console.log(`[ConfigStore] Reset config for ${providerId}`);
      },

      resetAllConfigs: () => {
        set({
          globalDefaults: DEFAULT_CONFIG,
          providerConfigs: {} as Record<LLMProviderType, Partial<LLMRuntimeConfig>>,
        });

        console.log("[ConfigStore] Reset all configs to defaults");
      },

      validateConfig: (config: Partial<LLMRuntimeConfig>) => {
        const errors: string[] = [];

        // Validate numeric values
        if (config.temperature !== undefined) {
          const error = validateConfigValue("temperature", config.temperature);
          if (error) errors.push(error);
        }

        if (config.maxTokens !== undefined) {
          const error = validateConfigValue("maxTokens", config.maxTokens);
          if (error) errors.push(error);
        }

        if (config.topP !== undefined) {
          const error = validateConfigValue("topP", config.topP);
          if (error) errors.push(error);
        }

        if (config.topK !== undefined) {
          const error = validateConfigValue("topK", config.topK);
          if (error) errors.push(error);
        }

        if (config.repeatPenalty !== undefined) {
          const error = validateConfigValue("repeatPenalty", config.repeatPenalty);
          if (error) errors.push(error);
        }

        // Validate system prompt length
        if (config.systemPrompt !== undefined && config.systemPrompt.length > 10000) {
          errors.push("System prompt must be less than 10,000 characters");
        }

        return {
          valid: errors.length === 0,
          errors,
        };
      },
    }),
    {
      name: "grid-autopilot-llm-configs",
      storage: createJSONStorage(() => localStorage),
    }
  )
);
