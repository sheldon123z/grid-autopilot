// ============================================
// LLM Model Store - Model Caching & Selection
// ============================================

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type {
  LLMProviderType,
  LLMModel,
  FetchedModelsCache,
} from "../../../types/llm";
import { llmApi } from "../../../api/client";
import { eventBus, EventTopics } from "../../../core/events";
import { useProviderStore } from "./providerStore";

// ============================================
// Types
// ============================================

interface ModelStoreState {
  // State
  activeModel: string;
  availableModels: Record<LLMProviderType, LLMModel[]>;
  fetchedModelsCache: Record<LLMProviderType, FetchedModelsCache>;
  isLoadingModels: boolean;
  modelsError: string | null;

  // Actions
  setActiveModel: (modelId: string) => void;
  selectModel: (providerId: LLMProviderType, modelId: string) => void;
  fetchModels: (providerId: LLMProviderType, forceRefresh?: boolean) => Promise<void>;
  getCachedModels: (providerId: LLMProviderType) => LLMModel[] | null;
  clearModelsCache: (providerId?: LLMProviderType) => void;
  getModelById: (modelId: string) => LLMModel | null;
}

// ============================================
// Constants
// ============================================

const MODEL_CACHE_TTL_MS = 24 * 60 * 60 * 1000; // 24 hours

// ============================================
// Helper Functions
// ============================================

function isCacheValid(cache: FetchedModelsCache | undefined): boolean {
  if (!cache?.expiresAt) return false;
  return new Date(cache.expiresAt) > new Date();
}

// ============================================
// Model Store
// ============================================

export const useModelStore = create<ModelStoreState>()(
  persist(
    (set, get) => ({
      // Initial state
      activeModel: "",
      availableModels: {} as Record<LLMProviderType, LLMModel[]>,
      fetchedModelsCache: {} as Record<LLMProviderType, FetchedModelsCache>,
      isLoadingModels: false,
      modelsError: null,

      // ========================================
      // Model Selection
      // ========================================

      setActiveModel: (modelId: string) => {
        const activeProvider = useProviderStore.getState().activeProvider;

        set({ activeModel: modelId });

        // Update provider's selected model in provider store
        const providers = useProviderStore.getState().providers;
        const providerConfig = providers[activeProvider];
        if (providerConfig) {
          useProviderStore.getState().updateProviderConfig(activeProvider, {
            ...providerConfig.config,
          });
        }

        // Publish event
        eventBus.publish(EventTopics.LLM_MODEL_SELECTED, { modelId });
      },

      selectModel: (providerId: LLMProviderType, modelId: string) => {
        const { providers } = useProviderStore.getState();
        const providerConfig = providers[providerId];

        // Update provider's selected model config
        if (providerConfig) {
          useProviderStore.getState().updateProviderConfig(providerId, {
            ...providerConfig.config,
          });
        }

        // If this is the active provider, update active model
        if (useProviderStore.getState().activeProvider === providerId) {
          set({ activeModel: modelId });
          eventBus.publish(EventTopics.LLM_MODEL_SELECTED, { modelId });
        }
      },

      // ========================================
      // Model Fetching & Caching
      // ========================================

      fetchModels: async (providerId: LLMProviderType, forceRefresh = false) => {
        const { fetchedModelsCache } = get();

        // Check cache first (unless force refresh)
        if (!forceRefresh) {
          const cached = get().getCachedModels(providerId);
          if (cached) {
            console.log(`[ModelStore] Using cached models for ${providerId}`);
            return;
          }
        }

        set({ isLoadingModels: true, modelsError: null });

        try {
          const response = await llmApi.listModels(providerId);
          const models = response.models || [];

          // Transform models to LLMModel type
          const transformedModels: LLMModel[] = models.map((m: any) => ({
            id: m.id,
            name: m.name || m.id,
            displayName: m.name || m.id,
            contextLength: m.contextLength || m.context_length || 4096,
            providerId,
            capabilities: m.capabilities || [],
          }));

          // Update cache
          const expiresAt = new Date(Date.now() + MODEL_CACHE_TTL_MS).toISOString();

          set({
            availableModels: {
              ...get().availableModels,
              [providerId]: transformedModels,
            },
            fetchedModelsCache: {
              ...fetchedModelsCache,
              [providerId]: {
                models: transformedModels,
                fetchedAt: new Date().toISOString(),
                expiresAt,
              },
            },
            isLoadingModels: false,
          });

          // Publish event
          eventBus.publish(EventTopics.LLM_MODEL_LOADED, {
            providerId,
            models: transformedModels,
          });

          console.log(`[ModelStore] Loaded ${transformedModels.length} models for ${providerId}`);
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "Failed to fetch models";
          console.error(`[ModelStore] Error fetching models for ${providerId}:`, error);

          set({
            isLoadingModels: false,
            modelsError: errorMessage,
          });
        }
      },

      getCachedModels: (providerId: LLMProviderType) => {
        const { fetchedModelsCache, availableModels } = get();
        const cache = fetchedModelsCache[providerId];

        if (!cache || !isCacheValid(cache)) {
          return null;
        }

        return availableModels[providerId] || cache.models || null;
      },

      clearModelsCache: (providerId?: LLMProviderType) => {
        if (providerId) {
          const { fetchedModelsCache, availableModels } = get();
          const newCache = { ...fetchedModelsCache };
          const newModels = { ...availableModels };

          delete newCache[providerId];
          delete newModels[providerId];

          set({
            fetchedModelsCache: newCache,
            availableModels: newModels,
          });

          console.log(`[ModelStore] Cleared cache for ${providerId}`);
        } else {
          set({
            fetchedModelsCache: {} as Record<LLMProviderType, FetchedModelsCache>,
            availableModels: {} as Record<LLMProviderType, LLMModel[]>,
          });

          console.log("[ModelStore] Cleared all caches");
        }
      },

      getModelById: (modelId: string) => {
        const { availableModels } = get();

        for (const models of Object.values(availableModels)) {
          const model = models.find((m) => m.id === modelId);
          if (model) return model;
        }

        return null;
      },
    }),
    {
      name: "grid-autopilot-llm-models",
      storage: createJSONStorage(() => localStorage),
    }
  )
);

// ========================================
// Event Listeners
// ========================================

// Listen for provider changes and fetch models
eventBus.subscribe(EventTopics.LLM_PROVIDER_CHANGED, ({ providerId }) => {
  const store = useModelStore.getState();

  // Fetch models for the new provider if not cached
  if (!store.getCachedModels(providerId)) {
    store.fetchModels(providerId);
  }

  // Update active model to the provider's selected model
  const providerState = useProviderStore.getState();
  const providerConfig = providerState.providers[providerId as LLMProviderType];
  if (providerConfig?.config) {
    // Get first model if available
    const models = store.availableModels[providerId as LLMProviderType];
    if (models && models.length > 0) {
      store.setActiveModel(models[0].id);
    }
  }
});
