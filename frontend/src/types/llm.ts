// ============================================
// Grid AutoPilot - LLM Configuration Types
// Unified Multi-Provider LLM Management
// ============================================

/**
 * Supported LLM Provider Types
 * Each provider has different configuration requirements and capabilities
 */
export type LLMProviderType =
  | "legacy"
  | "vllm"
  | "openai"
  | "anthropic"
  | "azure_openai"
  | "openai_compatible"
  | "openrouter"
  | "ollama"
  | "deepseek"
  | "kimi"
  | "minimax";

/**
 * Provider Category - Cloud vs Local deployment
 */
export type ProviderCategory = "cloud" | "local" | "enterprise";

/**
 * Model Capability Tags
 */
export type ModelCapability =
  | "chat"
  | "completion"
  | "code"
  | "reasoning"
  | "vision"
  | "function_calling"
  | "json_mode"
  | "streaming"
  | "long_context";

/**
 * Model Information
 */
export interface LLMModel {
  id: string;
  name: string;
  displayName?: string;
  description?: string;
  contextLength: number;
  maxOutputTokens?: number;
  capabilities: ModelCapability[];
  pricing?: {
    input: number;  // per 1M tokens
    output: number; // per 1M tokens
    currency: string;
  };
  deprecated?: boolean;
  releaseDate?: string;
}

/**
 * Tool Calling Format - Different providers use different formats
 */
export type ToolCallingFormat = "openai" | "anthropic" | "custom" | "none";

/**
 * Provider Capabilities - What features each provider supports
 */
export interface ProviderCapabilities {
  supportsDynamicModelFetch: boolean;  // Can fetch models from API
  supportsToolCalling: boolean;        // Function calling support
  supportsAgentMode: boolean;          // Agent/MCP support
  supportsStreaming: boolean;
  supportsVision: boolean;
  supportsJsonMode: boolean;
  toolCallingFormat: ToolCallingFormat;
}

/**
 * Provider Display Configuration
 */
export interface ProviderDisplayConfig {
  id: LLMProviderType;
  name: string;
  nameZh: string;
  description: string;
  descriptionZh: string;
  icon: string; // Lucide icon name
  color: string; // Tailwind color class
  category: ProviderCategory;
  website?: string;
  docsUrl?: string;
}

/**
 * Provider Configuration Fields
 * Different providers require different configuration
 */
export interface ProviderConfigFields {
  // Common fields
  apiKey?: string;
  baseUrl?: string;

  // OpenAI specific
  organization?: string;

  // Azure specific
  azureEndpoint?: string;
  azureDeployment?: string;
  azureApiVersion?: string;

  // OpenRouter specific
  siteUrl?: string;
  siteName?: string;

  // Ollama specific
  ollamaKeepAlive?: string;
  ollamaNumCtx?: number;
  ollamaNumGpu?: number;

  // Compatible API specific
  compatibleProviderName?: string;
}

/**
 * Provider Configuration Status
 */
export interface ProviderStatus {
  isConfigured: boolean;
  isAvailable: boolean;
  lastChecked?: string;
  error?: string;
  latencyMs?: number;
}

/**
 * Full Provider Information
 */
export interface LLMProviderInfo {
  id: LLMProviderType;
  display: ProviderDisplayConfig;
  config: ProviderConfigFields;
  status: ProviderStatus;
  models: LLMModel[];
  defaultModel?: string;
}

/**
 * Provider Configuration for storage
 * Sensitive fields are encrypted/masked
 */
export interface StoredProviderConfig {
  providerId: LLMProviderType;
  enabled: boolean;
  config: ProviderConfigFields;
  selectedModel?: string;
  customSettings?: {
    temperature?: number;
    maxTokens?: number;
    topP?: number;
    frequencyPenalty?: number;
    presencePenalty?: number;
  };
  lastUsed?: string;
  usageCount?: number;
}

/**
 * Cache entry for dynamically fetched models
 */
export interface FetchedModelsCache {
  models: LLMModel[];
  lastFetched: string;   // ISO timestamp
  expiresAt: string;     // ISO timestamp (lastFetched + TTL)
  isLoading: boolean;
  error: string | null;
}

/**
 * LLM Configuration State for the store
 */
export interface LLMConfigState {
  // Currently active provider and model
  activeProvider: LLMProviderType;
  activeModel: string;

  // All provider configurations
  providers: Record<LLMProviderType, StoredProviderConfig>;

  // Available provider information (from backend)
  availableProviders: LLMProviderInfo[];

  // Dynamically fetched models cache (for aggregator providers)
  fetchedModels: Partial<Record<LLMProviderType, FetchedModelsCache>>;

  // Default generation settings
  defaultSettings: {
    temperature: number;
    maxTokens: number;
    topP: number;
    frequencyPenalty: number;
    presencePenalty: number;
    systemPrompt: string;
  };

  // Fallback chain
  fallbackProviders: LLMProviderType[];

  // UI state
  isLoading: boolean;
  error: string | null;
  lastFetched: string | null;
}

/**
 * LLM Configuration Store Actions
 */
export interface LLMConfigActions {
  // Provider management
  setActiveProvider: (provider: LLMProviderType) => void;
  setActiveModel: (model: string) => void;
  updateProviderConfig: (providerId: LLMProviderType, config: Partial<ProviderConfigFields>) => void;
  enableProvider: (providerId: LLMProviderType) => void;
  disableProvider: (providerId: LLMProviderType) => void;

  // Model management
  selectModel: (providerId: LLMProviderType, modelId: string) => void;

  // Settings management
  updateDefaultSettings: (settings: Partial<LLMConfigState['defaultSettings']>) => void;
  updateProviderSettings: (providerId: LLMProviderType, settings: StoredProviderConfig['customSettings']) => void;

  // Fallback management
  setFallbackProviders: (providers: LLMProviderType[]) => void;
  addFallbackProvider: (provider: LLMProviderType) => void;
  removeFallbackProvider: (provider: LLMProviderType) => void;

  // Data fetching
  fetchProviders: () => Promise<void>;
  checkProviderStatus: (providerId: LLMProviderType) => Promise<ProviderStatus>;
  fetchModels: (providerId: LLMProviderType) => Promise<LLMModel[]>;
  refreshProviderModels: (providerId: LLMProviderType, forceRefresh?: boolean) => Promise<void>;
  clearFetchedModels: (providerId: LLMProviderType) => void;

  // Validation
  validateApiKey: (providerId: LLMProviderType, apiKey: string) => Promise<boolean>;

  // Persistence
  saveConfig: () => void;
  loadConfig: () => void;
  resetConfig: () => void;

  // Error handling
  setError: (error: string | null) => void;
  clearError: () => void;
}

/**
 * Combined LLM Config Store Type
 */
export type LLMConfigStore = LLMConfigState & LLMConfigActions;

/**
 * API Key Validation Result
 */
export interface ApiKeyValidationResult {
  valid: boolean;
  provider: LLMProviderType;
  message?: string;
  availableModels?: string[];
}

/**
 * Provider Health Check Result
 */
export interface ProviderHealthCheck {
  provider: LLMProviderType;
  status: "online" | "offline" | "degraded" | "error";
  latencyMs?: number;
  message?: string;
  checkedAt: string;
}

/**
 * Model Selection Context
 * Used when selecting models in the UI
 */
export interface ModelSelectionContext {
  provider: LLMProviderType;
  model: LLMModel;
  reason?: "default" | "fallback" | "user_selected" | "auto";
}

/**
 * Chat Completion Request Parameters
 */
export interface ChatCompletionParams {
  provider?: LLMProviderType;
  model?: string;
  messages: Array<{
    role: "system" | "user" | "assistant";
    content: string;
  }>;
  temperature?: number;
  maxTokens?: number;
  topP?: number;
  frequencyPenalty?: number;
  presencePenalty?: number;
  stream?: boolean;
  stop?: string[];
  responseFormat?: {
    type: "text" | "json_object";
  };
}

/**
 * Chat Completion Response
 */
export interface ChatCompletionResponse {
  id: string;
  provider: LLMProviderType;
  model: string;
  content: string;
  finishReason: "stop" | "length" | "content_filter" | "tool_calls" | null;
  usage?: {
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  };
  latencyMs?: number;
  createdAt: string;
}

/**
 * Streaming Chunk
 */
export interface StreamingChunk {
  id: string;
  content: string;
  finishReason?: string;
  usage?: ChatCompletionResponse["usage"];
}

// ============================================
// Provider Display Configurations
// ============================================

export const PROVIDER_DISPLAY_CONFIG: Record<LLMProviderType, ProviderDisplayConfig> = {
  legacy: {
    id: "legacy",
    name: "Local vLLM",
    nameZh: "本地vLLM",
    description: "On-premise vLLM HTTP service",
    descriptionZh: "本地部署的vLLM HTTP服务",
    icon: "Server",
    color: "text-slate-500",
    category: "local",
  },
  vllm: {
    id: "vllm",
    name: "vLLM",
    nameZh: "vLLM服务",
    description: "High-throughput LLM serving",
    descriptionZh: "高吞吐量LLM推理服务",
    icon: "Cpu",
    color: "text-emerald-500",
    category: "local",
  },
  openai: {
    id: "openai",
    name: "OpenAI",
    nameZh: "OpenAI",
    description: "GPT-4, GPT-3.5, and more",
    descriptionZh: "GPT-4、GPT-3.5等模型",
    icon: "Sparkles",
    color: "text-green-500",
    category: "cloud",
    website: "https://openai.com",
    docsUrl: "https://platform.openai.com/docs",
  },
  anthropic: {
    id: "anthropic",
    name: "Anthropic",
    nameZh: "Anthropic",
    description: "Claude 3.5, Claude 3 family",
    descriptionZh: "Claude 3.5、Claude 3系列模型",
    icon: "Brain",
    color: "text-orange-500",
    category: "cloud",
    website: "https://anthropic.com",
    docsUrl: "https://docs.anthropic.com",
  },
  azure_openai: {
    id: "azure_openai",
    name: "Azure OpenAI",
    nameZh: "Azure OpenAI",
    description: "Enterprise OpenAI on Azure",
    descriptionZh: "Azure托管的企业级OpenAI服务",
    icon: "Cloud",
    color: "text-blue-500",
    category: "enterprise",
    website: "https://azure.microsoft.com/products/ai-services/openai-service",
    docsUrl: "https://learn.microsoft.com/azure/ai-services/openai/",
  },
  openai_compatible: {
    id: "openai_compatible",
    name: "OpenAI Compatible",
    nameZh: "兼容接口",
    description: "Any OpenAI-compatible API",
    descriptionZh: "任何兼容OpenAI API的服务",
    icon: "Plug",
    color: "text-purple-500",
    category: "cloud",
  },
  openrouter: {
    id: "openrouter",
    name: "OpenRouter",
    nameZh: "OpenRouter",
    description: "100+ models via unified API",
    descriptionZh: "统一API访问100+模型",
    icon: "Route",
    color: "text-pink-500",
    category: "cloud",
    website: "https://openrouter.ai",
    docsUrl: "https://openrouter.ai/docs",
  },
  ollama: {
    id: "ollama",
    name: "Ollama",
    nameZh: "Ollama",
    description: "Run local models easily",
    descriptionZh: "本地运行开源模型",
    icon: "HardDrive",
    color: "text-cyan-500",
    category: "local",
    website: "https://ollama.ai",
    docsUrl: "https://github.com/ollama/ollama",
  },
  deepseek: {
    id: "deepseek",
    name: "DeepSeek",
    nameZh: "深度求索",
    description: "DeepSeek AI models",
    descriptionZh: "深度求索AI模型",
    icon: "Compass",
    color: "text-blue-400",
    category: "cloud",
    website: "https://deepseek.com",
    docsUrl: "https://platform.deepseek.com/docs",
  },
  kimi: {
    id: "kimi",
    name: "Moonshot Kimi",
    nameZh: "月之暗面Kimi",
    description: "Long context AI assistant",
    descriptionZh: "超长上下文AI助手",
    icon: "Moon",
    color: "text-violet-500",
    category: "cloud",
    website: "https://kimi.moonshot.cn",
    docsUrl: "https://platform.moonshot.cn/docs",
  },
  minimax: {
    id: "minimax",
    name: "MiniMax",
    nameZh: "MiniMax",
    description: "MiniMax AI models",
    descriptionZh: "MiniMax AI模型",
    icon: "Minimize2",
    color: "text-amber-500",
    category: "cloud",
    website: "https://minimax.chat",
    docsUrl: "https://api.minimax.chat/document",
  },
};

/**
 * Provider capabilities - defines what each provider supports
 * Used to show capability badges and enable/disable features in UI
 */
export const PROVIDER_CAPABILITIES: Record<LLMProviderType, ProviderCapabilities> = {
  legacy: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: false,
    supportsAgentMode: false,
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: false,
    toolCallingFormat: "none",
  },
  vllm: {
    supportsDynamicModelFetch: true,
    supportsToolCalling: false,  // Depends on served model
    supportsAgentMode: false,
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: false,
    toolCallingFormat: "none",
  },
  openai: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: true,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  anthropic: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: true,
    supportsJsonMode: false,
    toolCallingFormat: "anthropic",
  },
  azure_openai: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: true,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  openai_compatible: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: false,  // Depends on provider
    supportsAgentMode: false,
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: false,
    toolCallingFormat: "none",
  },
  openrouter: {
    supportsDynamicModelFetch: true,
    supportsToolCalling: true,  // Depends on underlying model
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: true,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  ollama: {
    supportsDynamicModelFetch: true,
    supportsToolCalling: true,  // Supported since Ollama 0.3+
    supportsAgentMode: false,
    supportsStreaming: true,
    supportsVision: true,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  deepseek: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  kimi: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,  // Kimi K2 has native agent support
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
  minimax: {
    supportsDynamicModelFetch: false,
    supportsToolCalling: true,
    supportsAgentMode: true,
    supportsStreaming: true,
    supportsVision: false,
    supportsJsonMode: true,
    toolCallingFormat: "openai",
  },
};

/**
 * Default models for each provider
 */
export const DEFAULT_PROVIDER_MODELS: Record<LLMProviderType, LLMModel[]> = {
  legacy: [
    { id: "default", name: "Default", contextLength: 4096, capabilities: ["chat", "streaming"] },
  ],
  vllm: [
    { id: "default", name: "Default", contextLength: 8192, capabilities: ["chat", "streaming"] },
  ],
  openai: [
    { id: "gpt-4o", name: "GPT-4o", contextLength: 128000, capabilities: ["chat", "vision", "function_calling", "json_mode", "streaming"], pricing: { input: 2.5, output: 10, currency: "USD" } },
    { id: "gpt-4o-mini", name: "GPT-4o Mini", contextLength: 128000, capabilities: ["chat", "vision", "function_calling", "json_mode", "streaming"], pricing: { input: 0.15, output: 0.6, currency: "USD" } },
    { id: "gpt-4-turbo", name: "GPT-4 Turbo", contextLength: 128000, capabilities: ["chat", "vision", "function_calling", "json_mode", "streaming"], pricing: { input: 10, output: 30, currency: "USD" } },
    { id: "gpt-3.5-turbo", name: "GPT-3.5 Turbo", contextLength: 16385, capabilities: ["chat", "function_calling", "json_mode", "streaming"], pricing: { input: 0.5, output: 1.5, currency: "USD" } },
  ],
  anthropic: [
    { id: "claude-3-5-sonnet-20241022", name: "Claude 3.5 Sonnet", contextLength: 200000, capabilities: ["chat", "vision", "function_calling", "streaming", "long_context"], pricing: { input: 3, output: 15, currency: "USD" } },
    { id: "claude-3-opus-20240229", name: "Claude 3 Opus", contextLength: 200000, capabilities: ["chat", "vision", "function_calling", "streaming", "long_context", "reasoning"], pricing: { input: 15, output: 75, currency: "USD" } },
    { id: "claude-3-haiku-20240307", name: "Claude 3 Haiku", contextLength: 200000, capabilities: ["chat", "vision", "function_calling", "streaming", "long_context"], pricing: { input: 0.25, output: 1.25, currency: "USD" } },
  ],
  azure_openai: [
    { id: "gpt-4o", name: "GPT-4o (Azure)", contextLength: 128000, capabilities: ["chat", "vision", "function_calling", "json_mode", "streaming"] },
  ],
  openai_compatible: [
    { id: "deepseek-chat", name: "DeepSeek Chat", contextLength: 64000, capabilities: ["chat", "streaming"] },
    { id: "moonshot-v1-8k", name: "Moonshot v1 8K", contextLength: 8192, capabilities: ["chat", "streaming"] },
  ],
  openrouter: [
    { id: "openai/gpt-4o", name: "GPT-4o (via OpenRouter)", contextLength: 128000, capabilities: ["chat", "vision", "function_calling", "streaming"] },
    { id: "anthropic/claude-3.5-sonnet", name: "Claude 3.5 Sonnet (via OpenRouter)", contextLength: 200000, capabilities: ["chat", "vision", "function_calling", "streaming"] },
    { id: "meta-llama/llama-3.1-405b-instruct", name: "Llama 3.1 405B", contextLength: 128000, capabilities: ["chat", "streaming"] },
    { id: "google/gemini-pro-1.5", name: "Gemini Pro 1.5", contextLength: 2000000, capabilities: ["chat", "vision", "streaming", "long_context"] },
    { id: "deepseek/deepseek-chat", name: "DeepSeek Chat (via OpenRouter)", contextLength: 64000, capabilities: ["chat", "streaming"] },
  ],
  ollama: [
    { id: "gpt-oss", name: "GPT-OSS", contextLength: 32000, capabilities: ["chat", "streaming"] },
    { id: "llama3.3:latest", name: "Llama 3.3", contextLength: 128000, capabilities: ["chat", "streaming"] },
    { id: "deepseek-r1:latest", name: "DeepSeek R1", contextLength: 64000, capabilities: ["chat", "reasoning", "streaming"] },
    { id: "deepseek-r1:1.5b", name: "DeepSeek R1 1.5B", contextLength: 32000, capabilities: ["chat", "reasoning", "streaming"] },
    { id: "phi4:latest", name: "Phi-4 14B", contextLength: 16384, capabilities: ["chat", "code", "streaming"] },
    { id: "qwen2.5:latest", name: "Qwen 2.5", contextLength: 32768, capabilities: ["chat", "code", "streaming"] },
    { id: "mistral:latest", name: "Mistral 7B", contextLength: 32768, capabilities: ["chat", "streaming"] },
    { id: "codellama:latest", name: "Code Llama", contextLength: 16384, capabilities: ["chat", "code", "streaming"] },
  ],
  deepseek: [
    { id: "deepseek-chat", name: "DeepSeek V3", contextLength: 128000, capabilities: ["chat", "function_calling", "json_mode", "streaming"], pricing: { input: 0.14, output: 0.28, currency: "USD" } },
    { id: "deepseek-coder", name: "DeepSeek Coder", contextLength: 128000, capabilities: ["chat", "code", "function_calling", "streaming"], pricing: { input: 0.14, output: 0.28, currency: "USD" } },
    { id: "deepseek-reasoner", name: "DeepSeek R1", contextLength: 64000, capabilities: ["chat", "reasoning", "function_calling", "streaming"], pricing: { input: 0.55, output: 2.19, currency: "USD" } },
  ],
  kimi: [
    { id: "moonshot-v1-8k", name: "Moonshot v1 8K", contextLength: 8192, capabilities: ["chat", "function_calling", "streaming"], pricing: { input: 0.012, output: 0.012, currency: "CNY" } },
    { id: "moonshot-v1-32k", name: "Moonshot v1 32K", contextLength: 32768, capabilities: ["chat", "function_calling", "streaming", "long_context"], pricing: { input: 0.024, output: 0.024, currency: "CNY" } },
    { id: "moonshot-v1-128k", name: "Moonshot v1 128K", contextLength: 131072, capabilities: ["chat", "function_calling", "streaming", "long_context"], pricing: { input: 0.06, output: 0.06, currency: "CNY" } },
    { id: "kimi-k2-0905-preview", name: "Kimi K2", contextLength: 131072, capabilities: ["chat", "code", "reasoning", "function_calling", "streaming", "long_context"], pricing: { input: 0.06, output: 0.06, currency: "CNY" } },
  ],
  minimax: [
    { id: "MiniMax-M2.1", name: "MiniMax M2.1", contextLength: 1000000, capabilities: ["chat", "code", "function_calling", "streaming", "long_context"], pricing: { input: 0.001, output: 0.001, currency: "CNY" } },
    { id: "MiniMax-M2.1-lightning", name: "MiniMax M2.1 Lightning", contextLength: 1000000, capabilities: ["chat", "code", "function_calling", "streaming", "long_context"], pricing: { input: 0.0005, output: 0.0005, currency: "CNY" } },
    { id: "MiniMax-M2", name: "MiniMax M2", contextLength: 1000000, capabilities: ["chat", "reasoning", "function_calling", "streaming", "long_context"], pricing: { input: 0.002, output: 0.002, currency: "CNY" } },
    { id: "abab6.5s-chat", name: "ABAB 6.5s (Legacy)", contextLength: 245760, capabilities: ["chat", "function_calling", "streaming", "long_context"], pricing: { input: 0.001, output: 0.001, currency: "CNY" } },
  ],
};

/**
 * Configuration field definitions for each provider
 */
export const PROVIDER_CONFIG_SCHEMA: Record<LLMProviderType, {
  fields: Array<{
    key: keyof ProviderConfigFields;
    label: string;
    labelZh: string;
    type: "text" | "password" | "url" | "number" | "select";
    required: boolean;
    placeholder?: string;
    helpText?: string;
    helpTextZh?: string;
    options?: Array<{ value: string; label: string }>;
  }>;
  requiresApiKey: boolean;
}> = {
  legacy: {
    fields: [
      { key: "baseUrl", label: "Base URL", labelZh: "服务地址", type: "url", required: true, placeholder: "http://localhost:8000" },
    ],
    requiresApiKey: false,
  },
  vllm: {
    fields: [
      { key: "baseUrl", label: "Base URL", labelZh: "服务地址", type: "url", required: true, placeholder: "http://localhost:8000" },
      { key: "apiKey", label: "API Key (optional)", labelZh: "API密钥（可选）", type: "password", required: false },
    ],
    requiresApiKey: false,
  },
  openai: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true, placeholder: "sk-..." },
      { key: "organization", label: "Organization ID", labelZh: "组织ID", type: "text", required: false, placeholder: "org-..." },
      { key: "baseUrl", label: "Base URL (optional)", labelZh: "服务地址（可选）", type: "url", required: false, placeholder: "https://api.openai.com/v1", helpText: "Override for proxy services", helpTextZh: "用于代理服务" },
    ],
    requiresApiKey: true,
  },
  anthropic: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true, placeholder: "sk-ant-..." },
      { key: "baseUrl", label: "Base URL (optional)", labelZh: "服务地址（可选）", type: "url", required: false, placeholder: "https://api.anthropic.com" },
    ],
    requiresApiKey: true,
  },
  azure_openai: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true },
      { key: "azureEndpoint", label: "Endpoint", labelZh: "终结点", type: "url", required: true, placeholder: "https://your-resource.openai.azure.com" },
      { key: "azureDeployment", label: "Deployment Name", labelZh: "部署名称", type: "text", required: true },
      { key: "azureApiVersion", label: "API Version", labelZh: "API版本", type: "text", required: true, placeholder: "2024-02-15-preview" },
    ],
    requiresApiKey: true,
  },
  openai_compatible: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true },
      { key: "baseUrl", label: "Base URL", labelZh: "服务地址", type: "url", required: true, placeholder: "https://api.example.com/v1" },
      { key: "compatibleProviderName", label: "Provider Name", labelZh: "供应商名称", type: "text", required: false, placeholder: "DeepSeek / Moonshot / etc." },
    ],
    requiresApiKey: true,
  },
  openrouter: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true, placeholder: "sk-or-..." },
      { key: "siteUrl", label: "Site URL", labelZh: "站点URL", type: "url", required: false, helpText: "For rankings on openrouter.ai", helpTextZh: "用于OpenRouter排名" },
      { key: "siteName", label: "Site Name", labelZh: "站点名称", type: "text", required: false },
    ],
    requiresApiKey: true,
  },
  ollama: {
    fields: [
      { key: "baseUrl", label: "Base URL", labelZh: "服务地址", type: "url", required: true, placeholder: "http://localhost:11434" },
      { key: "ollamaKeepAlive", label: "Keep Alive", labelZh: "保持活跃时间", type: "text", required: false, placeholder: "5m", helpText: "How long to keep models loaded", helpTextZh: "模型加载保持时间" },
      { key: "ollamaNumCtx", label: "Context Size", labelZh: "上下文大小", type: "number", required: false, placeholder: "4096" },
      { key: "ollamaNumGpu", label: "GPU Layers", labelZh: "GPU层数", type: "number", required: false, placeholder: "-1" },
    ],
    requiresApiKey: false,
  },
  deepseek: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true },
      { key: "baseUrl", label: "Base URL (optional)", labelZh: "服务地址（可选）", type: "url", required: false, placeholder: "https://api.deepseek.com" },
    ],
    requiresApiKey: true,
  },
  kimi: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true },
      { key: "baseUrl", label: "Base URL (optional)", labelZh: "服务地址（可选）", type: "url", required: false, placeholder: "https://api.moonshot.cn/v1" },
    ],
    requiresApiKey: true,
  },
  minimax: {
    fields: [
      { key: "apiKey", label: "API Key", labelZh: "API密钥", type: "password", required: true },
      { key: "baseUrl", label: "Base URL (optional)", labelZh: "服务地址（可选）", type: "url", required: false, placeholder: "https://api.minimax.chat/v1" },
    ],
    requiresApiKey: true,
  },
};

/**
 * Default LLM configuration state
 */
export const DEFAULT_LLM_CONFIG: Omit<LLMConfigState, keyof LLMConfigActions> = {
  activeProvider: "ollama",
  activeModel: "gpt-oss",
  providers: Object.fromEntries(
    Object.keys(PROVIDER_DISPLAY_CONFIG).map(id => [
      id,
      {
        providerId: id as LLMProviderType,
        enabled: id === "ollama", // Only Ollama enabled by default
        config: {},
        customSettings: {},
      },
    ])
  ) as Record<LLMProviderType, StoredProviderConfig>,
  availableProviders: [],
  fetchedModels: {},  // Cache for dynamically fetched models
  defaultSettings: {
    temperature: 0.7,
    maxTokens: 4096,
    topP: 1.0,
    frequencyPenalty: 0,
    presencePenalty: 0,
    systemPrompt: "",
  },
  fallbackProviders: [],
  isLoading: false,
  error: null,
  lastFetched: null,
};
