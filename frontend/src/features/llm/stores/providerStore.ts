// ============================================
// LLM Provider Store - Provider Management
// ============================================

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type {
  LLMProviderType,
  StoredProviderConfig,
  ProviderConfigFields,
  ProviderStatus,
} from "../../../types/llm";
import {
  PROVIDER_CONFIG_SCHEMA,
  DEFAULT_LLM_CONFIG,
} from "../../../types/llm";
import { eventBus, EventTopics } from "../../../core/events";
import { llmApi } from "../../../api/client";

// ============================================
// Types
// ============================================

interface ProviderStoreState {
  // State
  activeProvider: LLMProviderType;
  providers: Record<LLMProviderType, StoredProviderConfig>;
  providerStatus: Record<LLMProviderType, ProviderStatus>;

  // Actions
  setActiveProvider: (provider: LLMProviderType) => void;
  updateProviderConfig: (providerId: LLMProviderType, config: Partial<ProviderConfigFields>) => void;
  enableProvider: (providerId: LLMProviderType) => void;
  disableProvider: (providerId: LLMProviderType) => void;
  validateProvider: (providerId: LLMProviderType) => Promise<boolean>;
  getConfiguredProviders: () => LLMProviderType[];
  getEnabledProviders: () => LLMProviderType[];
  isProviderConfigured: (providerId: LLMProviderType) => boolean;
}

// ============================================
// Helper Functions
// ============================================

function isProviderConfigured(
  providerId: LLMProviderType,
  config: ProviderConfigFields
): boolean {
  const schema = PROVIDER_CONFIG_SCHEMA[providerId];
  if (!schema) return false;

  for (const field of schema.fields) {
    if (field.required) {
      const value = config[field.key];
      if (!value || (typeof value === "string" && value.trim() === "")) {
        return false;
      }
    }
  }

  return true;
}

// ============================================
// Provider Store
// ============================================

export const useProviderStore = create<ProviderStoreState>()(
  persist(
    (set, get) => ({
      // Initial state
      activeProvider: DEFAULT_LLM_CONFIG.activeProvider,
      providers: DEFAULT_LLM_CONFIG.providers,
      providerStatus: {} as Record<LLMProviderType, ProviderStatus>,

      // ========================================
      // Provider Management
      // ========================================

      setActiveProvider: (provider: LLMProviderType) => {
        const state = get();
        const providerConfig = state.providers[provider];

        if (!providerConfig?.enabled) {
          console.warn(`Provider ${provider} is not enabled`);
          return;
        }

        set({ activeProvider: provider });

        // Publish event for other stores
        eventBus.publish(EventTopics.LLM_PROVIDER_CHANGED, { providerId: provider });
      },

      updateProviderConfig: (
        providerId: LLMProviderType,
        config: Partial<ProviderConfigFields>
      ) => {
        const { providers } = get();
        const currentConfig = providers[providerId]?.config || {};

        const newConfig = {
          ...currentConfig,
          ...config,
        };

        set({
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              config: newConfig,
            },
          },
        });

        // Publish event
        eventBus.publish(EventTopics.LLM_CONFIG_UPDATED, { providerId, config: newConfig });
      },

      enableProvider: (providerId: LLMProviderType) => {
        const { providers } = get();

        set({
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              enabled: true,
            },
          },
        });

        console.log(`[ProviderStore] Enabled provider: ${providerId}`);
      },

      disableProvider: (providerId: LLMProviderType) => {
        const { providers, activeProvider } = get();

        // If disabling the active provider, switch to another enabled one
        let newActiveProvider = activeProvider;
        if (activeProvider === providerId) {
          const enabledProviders = Object.entries(providers)
            .filter(([id, p]) => id !== providerId && p.enabled)
            .map(([id]) => id as LLMProviderType);

          if (enabledProviders.length > 0) {
            newActiveProvider = enabledProviders[0];
            eventBus.publish(EventTopics.LLM_PROVIDER_CHANGED, { providerId: newActiveProvider });
          }
        }

        set({
          activeProvider: newActiveProvider,
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              enabled: false,
            },
          },
        });

        console.log(`[ProviderStore] Disabled provider: ${providerId}`);
      },

      validateProvider: async (providerId: LLMProviderType) => {
        const { providers } = get();
        const providerConfig = providers[providerId];

        if (!providerConfig) {
          return false;
        }

        // Check if required fields are filled
        if (!isProviderConfigured(providerId, providerConfig.config)) {
          return false;
        }

        // Try to fetch models to validate connectivity
        try {
          set({
            providerStatus: {
              ...get().providerStatus,
              [providerId]: "validating" as const,
            },
          });

          await llmApi.listModels(providerId);

          set({
            providerStatus: {
              ...get().providerStatus,
              [providerId]: "configured" as const,
            },
          });

          return true;
        } catch (error) {
          console.error(`Failed to validate provider ${providerId}:`, error);

          set({
            providerStatus: {
              ...get().providerStatus,
              [providerId]: "error" as const,
            },
          });

          return false;
        }
      },

      getConfiguredProviders: () => {
        const { providers } = get();
        return Object.entries(providers)
          .filter(([_, config]) => isProviderConfigured(config.providerId, config.config))
          .map(([id]) => id as LLMProviderType);
      },

      getEnabledProviders: () => {
        const { providers } = get();
        return Object.entries(providers)
          .filter(([_, config]) => config.enabled)
          .map(([id]) => id as LLMProviderType);
      },

      isProviderConfigured: (providerId: LLMProviderType) => {
        const { providers } = get();
        const providerConfig = providers[providerId];
        return providerConfig ? isProviderConfigured(providerId, providerConfig.config) : false;
      },
    }),
    {
      name: "grid-autopilot-llm-providers",
      storage: createJSONStorage(() => localStorage),
    }
  )
);
