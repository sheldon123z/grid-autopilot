// ============================================
// Legacy Adapter - Backwards Compatibility Layer
// Provides the old useLLMConfigStore interface
// ============================================

import { useProviderStore } from "./providerStore";
import { useModelStore } from "./modelStore";
import { useConfigStore } from "./configStore";
import type { LLMConfigStore } from "../../../types/llm";

/**
 * Legacy adapter that provides the old useLLMConfigStore interface
 * Maps to the new split stores (providerStore, modelStore, configStore)
 *
 * This allows existing code to continue working without changes
 * while we gradually migrate to the new store structure.
 */
export function useLLMConfigStore(): LLMConfigStore {
  const providerStore = useProviderStore();
  const modelStore = useModelStore();
  const configStore = useConfigStore();

  return {
    // State - map from new stores
    activeProvider: providerStore.activeProvider,
    activeModel: modelStore.activeModel,
    providers: providerStore.providers,
    availableModels: modelStore.availableModels,
    fetchedModelsCache: modelStore.fetchedModelsCache,
    isLoadingModels: modelStore.isLoadingModels,
    modelsError: modelStore.modelsError,

    // Additional state from config store
    globalConfig: configStore.globalDefaults,
    providerConfigs: configStore.providerConfigs,

    // Provider actions - delegate to providerStore
    setActiveProvider: providerStore.setActiveProvider,
    updateProviderConfig: providerStore.updateProviderConfig,
    enableProvider: providerStore.enableProvider,
    disableProvider: providerStore.disableProvider,
    validateProvider: providerStore.validateProvider,
    getConfiguredProviders: providerStore.getConfiguredProviders,
    getEnabledProviders: providerStore.getEnabledProviders,

    // Model actions - delegate to modelStore
    setActiveModel: modelStore.setActiveModel,
    selectModel: modelStore.selectModel,
    fetchModels: modelStore.fetchModels,
    getCachedModels: modelStore.getCachedModels,
    clearModelsCache: modelStore.clearModelsCache,

    // Config actions - delegate to configStore
    getConfig: configStore.getConfig,
    updateConfig: configStore.updateConfig,
    resetConfig: configStore.resetConfig,

    // Computed properties
    isProviderConfigured: providerStore.isProviderConfigured,

    // Additional properties for compatibility
    availableProviders: [], // TODO: Migrate this to providerStore if needed
    providerStatus: providerStore.providerStatus,

    // Placeholder for missing properties
    fetchedModels: {},
    defaultSettings: {},
    fallbackProviders: [],
    isLoading: false,
    error: null,
    lastUpdated: null,
  } as any as LLMConfigStore;
}
