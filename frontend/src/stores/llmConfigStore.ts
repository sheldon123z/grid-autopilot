// ============================================
// Grid AutoPilot - LLM Configuration Store
// Unified Multi-Provider LLM Management
// ============================================

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type {
  LLMProviderType,
  LLMConfigState,
  LLMConfigActions,
  LLMConfigStore,
  StoredProviderConfig,
  ProviderConfigFields,
  ProviderStatus,
  LLMModel,
  LLMProviderInfo,
  FetchedModelsCache,
} from "../types/llm";
import {
  DEFAULT_LLM_CONFIG,
  PROVIDER_DISPLAY_CONFIG,
  DEFAULT_PROVIDER_MODELS,
  PROVIDER_CONFIG_SCHEMA,
  PROVIDER_CAPABILITIES,
} from "../types/llm";
import { llmApi } from "../api/client";

// ============================================
// Storage Key
// ============================================

const LLM_CONFIG_STORAGE_KEY = "grid-autopilot-llm-config";

// ============================================
// Cache Configuration
// ============================================

/** Cache TTL for fetched models: 24 hours */
const MODEL_CACHE_TTL_MS = 24 * 60 * 60 * 1000;

/**
 * Check if a cached entry is still valid
 */
function isCacheValid(cache: FetchedModelsCache | undefined): boolean {
  if (!cache?.expiresAt) return false;
  return new Date(cache.expiresAt) > new Date();
}

// ============================================
// Helper Functions
// ============================================

/**
 * Mask API key for display (show first 4 and last 4 characters)
 */
export function maskApiKey(key: string): string {
  if (!key || key.length < 12) return "••••••••";
  return `${key.slice(0, 4)}${"•".repeat(Math.min(key.length - 8, 20))}${key.slice(-4)}`;
}

/**
 * Check if a provider requires API key configuration
 */
export function providerRequiresApiKey(providerId: LLMProviderType): boolean {
  return PROVIDER_CONFIG_SCHEMA[providerId]?.requiresApiKey ?? false;
}

/**
 * Check if a provider is properly configured
 */
export function isProviderConfigured(
  providerId: LLMProviderType,
  config: ProviderConfigFields
): boolean {
  const schema = PROVIDER_CONFIG_SCHEMA[providerId];
  if (!schema) return false;

  // Check all required fields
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

/**
 * Get display name for a provider
 */
export function getProviderDisplayName(
  providerId: LLMProviderType,
  language: "en" | "zh" = "en"
): string {
  const config = PROVIDER_DISPLAY_CONFIG[providerId];
  return language === "zh" ? config?.nameZh : config?.name;
}

/**
 * Get model display name
 */
export function getModelDisplayName(model: LLMModel): string {
  return model.displayName || model.name || model.id;
}

/**
 * Format context length for display
 */
export function formatContextLength(length: number): string {
  if (length >= 1000000) {
    return `${(length / 1000000).toFixed(1)}M`;
  }
  if (length >= 1000) {
    return `${Math.round(length / 1000)}K`;
  }
  return String(length);
}

// ============================================
// LLM Configuration Store
// ============================================

export const useLLMConfigStore = create<LLMConfigStore>()(
  persist(
    (set, get) => ({
      // Initial state
      ...DEFAULT_LLM_CONFIG,

      // ========================================
      // Provider Management
      // ========================================

      setActiveProvider: (provider: LLMProviderType) => {
        const state = get();
        const providerConfig = state.providers[provider];

        // Update active model to the provider's selected model or default
        let activeModel = providerConfig?.selectedModel;
        if (!activeModel) {
          const providerInfo = state.availableProviders.find(p => p.id === provider);
          activeModel = providerInfo?.defaultModel || providerInfo?.models[0]?.id || "";
        }

        set({
          activeProvider: provider,
          activeModel,
        });
      },

      setActiveModel: (model: string) => {
        const { activeProvider, providers } = get();

        // Update the provider's selected model
        set({
          activeModel: model,
          providers: {
            ...providers,
            [activeProvider]: {
              ...providers[activeProvider],
              selectedModel: model,
              lastUsed: new Date().toISOString(),
              usageCount: (providers[activeProvider]?.usageCount || 0) + 1,
            },
          },
        });
      },

      updateProviderConfig: (
        providerId: LLMProviderType,
        config: Partial<ProviderConfigFields>
      ) => {
        const { providers } = get();
        const currentConfig = providers[providerId]?.config || {};

        set({
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              config: {
                ...currentConfig,
                ...config,
              },
            },
          },
        });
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
      },

      // ========================================
      // Model Management
      // ========================================

      selectModel: (providerId: LLMProviderType, modelId: string) => {
        const { providers, activeProvider } = get();

        const updates: Partial<LLMConfigState> = {
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              selectedModel: modelId,
            },
          },
        };

        // If selecting for the active provider, update activeModel too
        if (providerId === activeProvider) {
          updates.activeModel = modelId;
        }

        set(updates);
      },

      // ========================================
      // Settings Management
      // ========================================

      updateDefaultSettings: (settings) => {
        const { defaultSettings } = get();
        set({
          defaultSettings: {
            ...defaultSettings,
            ...settings,
          },
        });
      },

      updateProviderSettings: (providerId, settings) => {
        const { providers } = get();

        set({
          providers: {
            ...providers,
            [providerId]: {
              ...providers[providerId],
              providerId,
              customSettings: {
                ...providers[providerId]?.customSettings,
                ...settings,
              },
            },
          },
        });
      },

      // ========================================
      // Fallback Management
      // ========================================

      setFallbackProviders: (providers: LLMProviderType[]) => {
        set({ fallbackProviders: providers });
      },

      addFallbackProvider: (provider: LLMProviderType) => {
        const { fallbackProviders } = get();
        if (!fallbackProviders.includes(provider)) {
          set({ fallbackProviders: [...fallbackProviders, provider] });
        }
      },

      removeFallbackProvider: (provider: LLMProviderType) => {
        const { fallbackProviders } = get();
        set({
          fallbackProviders: fallbackProviders.filter((p) => p !== provider),
        });
      },

      // ========================================
      // Data Fetching
      // ========================================

      fetchProviders: async () => {
        set({ isLoading: true, error: null });

        try {
          const response = await llmApi.listProviders();
          const providers = response.providers || [];

          // Map backend providers to our format
          const mappedProviders: LLMProviderInfo[] = providers.map((p) => ({
            id: p.id,
            display: PROVIDER_DISPLAY_CONFIG[p.id] || {
              id: p.id,
              name: p.name,
              nameZh: p.name,
              description: p.description,
              descriptionZh: p.description,
              icon: "Server",
              color: "text-gray-500",
              category: "cloud" as const,
            },
            config: {},
            status: {
              isConfigured: p.isConfigured,
              isAvailable: p.isConfigured,
              lastChecked: new Date().toISOString(),
            },
            models: p.models.map((m) => ({
              id: m.id,
              name: m.name || m.id,
              contextLength: m.contextLength || 4096,
              capabilities: ["chat", "streaming"],
            })),
            defaultModel: p.models[0]?.id,
          }));

          set({
            availableProviders: mappedProviders,
            isLoading: false,
            lastFetched: new Date().toISOString(),
          });
        } catch (error) {
          console.error("Failed to fetch providers:", error);

          // Use default providers as fallback
          const defaultProviders: LLMProviderInfo[] = Object.entries(
            PROVIDER_DISPLAY_CONFIG
          ).map(([id, display]) => ({
            id: id as LLMProviderType,
            display,
            config: {},
            status: {
              isConfigured: id === "ollama",
              isAvailable: id === "ollama",
            },
            models: DEFAULT_PROVIDER_MODELS[id as LLMProviderType] || [],
            defaultModel: DEFAULT_PROVIDER_MODELS[id as LLMProviderType]?.[0]?.id,
          }));

          set({
            availableProviders: defaultProviders,
            isLoading: false,
            error: "Failed to fetch providers. Using defaults.",
          });
        }
      },

      checkProviderStatus: async (
        providerId: LLMProviderType
      ): Promise<ProviderStatus> => {
        try {
          if (providerId === "ollama") {
            const status = await llmApi.ollamaStatus();
            return {
              isConfigured: true,
              isAvailable: status.status === "online",
              lastChecked: new Date().toISOString(),
              error: status.status === "error" ? status.message : undefined,
            };
          }

          // For other providers, check if configured
          const { providers } = get();
          const config = providers[providerId]?.config || {};
          const isConfigured = isProviderConfigured(providerId, config);

          return {
            isConfigured,
            isAvailable: isConfigured,
            lastChecked: new Date().toISOString(),
          };
        } catch (error) {
          return {
            isConfigured: false,
            isAvailable: false,
            lastChecked: new Date().toISOString(),
            error: error instanceof Error ? error.message : "Unknown error",
          };
        }
      },

      fetchModels: async (providerId: LLMProviderType): Promise<LLMModel[]> => {
        try {
          const response = await llmApi.listModels(providerId);
          return (response.models || []).map((m) => ({
            id: m.id,
            name: m.name || m.id,
            contextLength: m.contextLength || 4096,
            capabilities: ["chat", "streaming"],
          }));
        } catch (error) {
          console.error(`Failed to fetch models for ${providerId}:`, error);
          return DEFAULT_PROVIDER_MODELS[providerId] || [];
        }
      },

      /**
       * Dynamically fetch models from provider API
       * Only works for providers with supportsDynamicModelFetch: true
       */
      refreshProviderModels: async (
        providerId: LLMProviderType,
        forceRefresh = false
      ): Promise<void> => {
        const capabilities = PROVIDER_CAPABILITIES[providerId];
        if (!capabilities?.supportsDynamicModelFetch) {
          console.warn(`Provider ${providerId} does not support dynamic model fetching`);
          return;
        }

        const { fetchedModels, providers } = get();
        const existingCache = fetchedModels[providerId];

        // Return cached data if still valid and not forcing refresh
        if (!forceRefresh && isCacheValid(existingCache)) {
          console.log(`Using cached models for ${providerId}`);
          return;
        }

        // Set loading state
        set({
          fetchedModels: {
            ...fetchedModels,
            [providerId]: {
              ...existingCache,
              models: existingCache?.models || [],
              lastFetched: existingCache?.lastFetched || "",
              expiresAt: existingCache?.expiresAt || "",
              isLoading: true,
              error: null,
            },
          },
        });

        try {
          const config = providers[providerId]?.config || {};
          const response = await llmApi.fetchProviderModels(providerId, {
            apiKey: config.apiKey,
            baseUrl: config.baseUrl,
          });

          if (response.error) {
            throw new Error(response.error);
          }

          const now = new Date();
          const models: LLMModel[] = response.models.map((m) => ({
            id: m.id,
            name: m.name,
            contextLength: m.context_length,
            capabilities: m.capabilities as LLMModel["capabilities"],
            pricing: m.pricing
              ? {
                  input: m.pricing.input,
                  output: m.pricing.output,
                  currency: m.pricing.currency,
                }
              : undefined,
          }));

          set({
            fetchedModels: {
              ...get().fetchedModels,
              [providerId]: {
                models,
                lastFetched: now.toISOString(),
                expiresAt: new Date(now.getTime() + MODEL_CACHE_TTL_MS).toISOString(),
                isLoading: false,
                error: null,
              },
            },
          });

          console.log(`Fetched ${models.length} models for ${providerId}`);
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "Failed to fetch models";
          console.error(`Failed to fetch models for ${providerId}:`, error);

          set({
            fetchedModels: {
              ...get().fetchedModels,
              [providerId]: {
                ...existingCache,
                models: existingCache?.models || [],
                lastFetched: existingCache?.lastFetched || "",
                expiresAt: existingCache?.expiresAt || "",
                isLoading: false,
                error: errorMessage,
              },
            },
          });
        }
      },

      /**
       * Clear cached models for a provider
       */
      clearFetchedModels: (providerId: LLMProviderType): void => {
        const { fetchedModels } = get();
        const newFetchedModels = { ...fetchedModels };
        delete newFetchedModels[providerId];
        set({ fetchedModels: newFetchedModels });
      },

      // ========================================
      // Validation
      // ========================================

      validateApiKey: async (
        providerId: LLMProviderType,
        apiKey: string
      ): Promise<boolean> => {
        // For now, just check if the key is non-empty
        // In a real implementation, this would make an API call
        if (!apiKey || apiKey.trim() === "") {
          return false;
        }

        // Basic format validation
        switch (providerId) {
          case "openai":
            return apiKey.startsWith("sk-");
          case "anthropic":
            return apiKey.startsWith("sk-ant-");
          case "openrouter":
            return apiKey.startsWith("sk-or-");
          default:
            return apiKey.length > 0;
        }
      },

      // ========================================
      // Persistence
      // ========================================

      saveConfig: () => {
        // Config is auto-saved via persist middleware
        const state = get();
        console.log("LLM config saved:", {
          activeProvider: state.activeProvider,
          activeModel: state.activeModel,
        });
      },

      loadConfig: () => {
        // Config is auto-loaded via persist middleware
        console.log("LLM config loaded");
      },

      resetConfig: () => {
        set(DEFAULT_LLM_CONFIG);
      },

      // ========================================
      // Error Handling
      // ========================================

      setError: (error: string | null) => {
        set({ error });
      },

      clearError: () => {
        set({ error: null });
      },
    }),
    {
      name: LLM_CONFIG_STORAGE_KEY,
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        activeProvider: state.activeProvider,
        activeModel: state.activeModel,
        providers: state.providers,
        fetchedModels: state.fetchedModels,
        defaultSettings: state.defaultSettings,
        fallbackProviders: state.fallbackProviders,
      }),
    }
  )
);

// ============================================
// Selectors
// ============================================

/**
 * Get the current active provider info
 */
export function useActiveProviderInfo() {
  return useLLMConfigStore((state) => {
    const provider = state.availableProviders.find(
      (p) => p.id === state.activeProvider
    );
    return provider || null;
  });
}

/**
 * Get the current active model info
 */
export function useActiveModelInfo() {
  return useLLMConfigStore((state) => {
    const provider = state.availableProviders.find(
      (p) => p.id === state.activeProvider
    );
    const model = provider?.models.find((m) => m.id === state.activeModel);
    return model || null;
  });
}

/**
 * Get all enabled providers
 */
export function useEnabledProviders() {
  return useLLMConfigStore((state) => {
    return Object.entries(state.providers)
      .filter(([_, config]) => config.enabled)
      .map(([id]) => id as LLMProviderType);
  });
}

/**
 * Get all configured providers
 */
export function useConfiguredProviders() {
  return useLLMConfigStore((state) => {
    return state.availableProviders.filter((p) => p.status.isConfigured);
  });
}

/**
 * Get provider config by ID
 */
export function useProviderConfig(providerId: LLMProviderType) {
  return useLLMConfigStore((state) => state.providers[providerId]);
}

/**
 * Check if any provider is configured
 */
export function useHasConfiguredProvider() {
  return useLLMConfigStore((state) => {
    return state.availableProviders.some((p) => p.status.isConfigured);
  });
}

/**
 * Get fetched models cache for a provider
 */
export function useFetchedModels(providerId: LLMProviderType) {
  return useLLMConfigStore((state) => state.fetchedModels[providerId]);
}

/**
 * Get models for a provider (fetched or default)
 */
export function useProviderModels(providerId: LLMProviderType) {
  return useLLMConfigStore((state) => {
    const fetchedCache = state.fetchedModels[providerId];
    if (fetchedCache?.models && fetchedCache.models.length > 0) {
      return {
        models: fetchedCache.models,
        source: "fetched" as const,
        lastFetched: fetchedCache.lastFetched,
        isLoading: fetchedCache.isLoading,
        error: fetchedCache.error,
      };
    }
    return {
      models: DEFAULT_PROVIDER_MODELS[providerId] || [],
      source: "default" as const,
      lastFetched: null,
      isLoading: false,
      error: null,
    };
  });
}

// ============================================
// Export Store
// ============================================

export default useLLMConfigStore;
