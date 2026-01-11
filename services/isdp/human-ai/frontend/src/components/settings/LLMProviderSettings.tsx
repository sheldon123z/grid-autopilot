// ============================================
// Grid AutoPilot - LLM Provider Settings Component
// Unified Multi-Provider Configuration UI
// ============================================

import { useState, useEffect, useCallback, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Server,
  Cloud,
  Building2,
  ChevronRight,
  ChevronDown,
  Check,
  X,
  Eye,
  EyeOff,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  Zap,
  Brain,
  Code,
  MessageSquare,
  Image as ImageIcon,
  Wrench,
  FileJson,
  Clock,
  ExternalLink,
  Plus,
  Trash2,
  GripVertical,
  Info,
  Loader2,
  HardDrive,
  Cpu,
  Compass,
  Moon,
  Minimize2,
  Route,
  Plug,
  Bot,
  Download,
} from "lucide-react";
import {
  useLLMConfigStore,
  maskApiKey,
  isProviderConfigured,
  formatContextLength,
} from "../../stores/llmConfigStore";
import { useAppStore } from "../../stores/appStore";
import type {
  LLMProviderType,
  LLMModel,
  ModelCapability,
  ProviderCategory,
  ProviderConfigFields,
} from "../../types/llm";
import {
  PROVIDER_DISPLAY_CONFIG,
  PROVIDER_CONFIG_SCHEMA,
  DEFAULT_PROVIDER_MODELS,
  PROVIDER_CAPABILITIES,
} from "../../types/llm";

// ============================================
// Icon Mapping
// ============================================

const ICON_MAP: Record<string, React.ElementType> = {
  Server,
  Cloud,
  Building2,
  Sparkles,
  Brain,
  Cpu,
  HardDrive,
  Compass,
  Moon,
  Minimize2,
  Route,
  Plug,
};

const CATEGORY_ICONS: Record<ProviderCategory, React.ElementType> = {
  cloud: Cloud,
  local: Server,
  enterprise: Building2,
};

const CAPABILITY_ICONS: Record<ModelCapability, { icon: React.ElementType; label: string; labelZh: string }> = {
  chat: { icon: MessageSquare, label: "Chat", labelZh: "对话" },
  completion: { icon: Sparkles, label: "Completion", labelZh: "补全" },
  code: { icon: Code, label: "Code", labelZh: "代码" },
  reasoning: { icon: Brain, label: "Reasoning", labelZh: "推理" },
  vision: { icon: ImageIcon, label: "Vision", labelZh: "视觉" },
  function_calling: { icon: Wrench, label: "Functions", labelZh: "函数调用" },
  json_mode: { icon: FileJson, label: "JSON Mode", labelZh: "JSON模式" },
  streaming: { icon: Zap, label: "Streaming", labelZh: "流式输出" },
  long_context: { icon: Clock, label: "Long Context", labelZh: "长上下文" },
};

// ============================================
// Helper Components
// ============================================

interface ProviderIconProps {
  providerId: LLMProviderType;
  className?: string;
}

function ProviderIcon({ providerId, className = "w-5 h-5" }: ProviderIconProps) {
  const config = PROVIDER_DISPLAY_CONFIG[providerId];
  const IconComponent = ICON_MAP[config?.icon] || Server;
  return <IconComponent className={`${className} ${config?.color || "text-gray-500"}`} />;
}

interface StatusBadgeProps {
  isConfigured: boolean;
  isActive?: boolean;
  language: "en" | "zh";
}

function StatusBadge({ isConfigured, isActive, language }: StatusBadgeProps) {
  if (isActive) {
    return (
      <span className="flex items-center gap-1 px-2 py-0.5 text-2xs font-medium bg-grid-accent/20 text-grid-accent rounded-full">
        <Zap className="w-3 h-3" />
        {language === "zh" ? "当前使用" : "Active"}
      </span>
    );
  }

  if (isConfigured) {
    return (
      <span className="flex items-center gap-1 px-2 py-0.5 text-2xs font-medium bg-grid-success/20 text-grid-success rounded-full">
        <CheckCircle2 className="w-3 h-3" />
        {language === "zh" ? "已配置" : "Configured"}
      </span>
    );
  }

  return (
    <span className="flex items-center gap-1 px-2 py-0.5 text-2xs font-medium bg-grid-warning/20 text-grid-warning rounded-full">
      <AlertCircle className="w-3 h-3" />
      {language === "zh" ? "未配置" : "Not configured"}
    </span>
  );
}

interface CapabilityBadgeProps {
  capability: ModelCapability;
  language: "en" | "zh";
}

function CapabilityBadge({ capability, language }: CapabilityBadgeProps) {
  const config = CAPABILITY_ICONS[capability];
  if (!config) return null;

  const Icon = config.icon;
  return (
    <span
      className="inline-flex items-center gap-1 px-1.5 py-0.5 text-2xs bg-grid-bg rounded text-grid-muted"
      title={language === "zh" ? config.labelZh : config.label}
    >
      <Icon className="w-2.5 h-2.5" />
      {language === "zh" ? config.labelZh : config.label}
    </span>
  );
}

// ============================================
// Provider Card Component
// ============================================

interface ProviderCardProps {
  providerId: LLMProviderType;
  isExpanded: boolean;
  isActive: boolean;
  onToggleExpand: () => void;
  onSelect: () => void;
}

function ProviderCard({
  providerId,
  isExpanded,
  isActive,
  onToggleExpand,
  onSelect,
}: ProviderCardProps) {
  const { language } = useAppStore();
  const { providers, availableProviders, updateProviderConfig, selectModel, fetchedModels, refreshProviderModels } = useLLMConfigStore();

  const displayConfig = PROVIDER_DISPLAY_CONFIG[providerId];
  const configSchema = PROVIDER_CONFIG_SCHEMA[providerId];
  const storedConfig = providers[providerId];
  const providerInfo = availableProviders.find((p) => p.id === providerId);
  const capabilities = PROVIDER_CAPABILITIES[providerId];
  const fetchedCache = fetchedModels[providerId];

  const [localConfig, setLocalConfig] = useState<ProviderConfigFields>(
    storedConfig?.config || {}
  );
  const [showPasswords, setShowPasswords] = useState<Record<string, boolean>>({});
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  // Get models for this provider (prefer fetched models if available)
  const models: LLMModel[] = useMemo(() => {
    if (fetchedCache?.models && fetchedCache.models.length > 0) {
      return fetchedCache.models;
    }
    return providerInfo?.models || DEFAULT_PROVIDER_MODELS[providerId] || [];
  }, [providerInfo, providerId, fetchedCache?.models]);

  const isModelsFetched = fetchedCache?.models && fetchedCache.models.length > 0;
  const isModelsFetching = fetchedCache?.isLoading || false;

  const isConfigured = isProviderConfigured(providerId, localConfig);
  const selectedModel = storedConfig?.selectedModel || models[0]?.id || "";

  // Update local config when stored config changes
  useEffect(() => {
    setLocalConfig(storedConfig?.config || {});
  }, [storedConfig?.config]);

  const handleConfigChange = useCallback(
    (key: keyof ProviderConfigFields, value: string | number) => {
      setLocalConfig((prev) => ({
        ...prev,
        [key]: value,
      }));
    },
    []
  );

  const handleSave = useCallback(async () => {
    setIsSaving(true);
    try {
      updateProviderConfig(providerId, localConfig);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 2000);
    } finally {
      setIsSaving(false);
    }
  }, [providerId, localConfig, updateProviderConfig]);

  const handleModelSelect = useCallback(
    (modelId: string) => {
      selectModel(providerId, modelId);
    },
    [providerId, selectModel]
  );

  const handleFetchModels = useCallback(async () => {
    if (capabilities?.supportsDynamicModelFetch) {
      await refreshProviderModels(providerId, true);
    }
  }, [providerId, capabilities?.supportsDynamicModelFetch, refreshProviderModels]);

  const togglePasswordVisibility = useCallback((key: string) => {
    setShowPasswords((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  }, []);

  const CategoryIcon = CATEGORY_ICONS[displayConfig.category];

  return (
    <motion.div
      layout
      className={`
        rounded-xl border overflow-hidden transition-all duration-200
        ${isActive
          ? "border-grid-accent bg-grid-accent/5"
          : isExpanded
            ? "border-grid-border-bright bg-grid-panel"
            : "border-grid-border bg-grid-panel hover:border-grid-border-bright"
        }
      `}
    >
      {/* Header */}
      <div
        className="flex items-center gap-4 p-4 cursor-pointer"
        onClick={onToggleExpand}
      >
        {/* Provider Icon */}
        <div
          className={`
            p-3 rounded-xl transition-colors
            ${isActive ? "bg-grid-accent/20" : "bg-grid-bg"}
          `}
        >
          <ProviderIcon providerId={providerId} className="w-6 h-6" />
        </div>

        {/* Provider Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h4 className="font-medium text-grid-text">
              {language === "zh" ? displayConfig.nameZh : displayConfig.name}
            </h4>
            <StatusBadge
              isConfigured={isConfigured}
              isActive={isActive}
              language={language}
            />
          </div>
          <p className="text-xs text-grid-muted mt-0.5 truncate">
            {language === "zh" ? displayConfig.descriptionZh : displayConfig.description}
          </p>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            <span className="flex items-center gap-1 text-2xs text-grid-dim">
              <CategoryIcon className="w-3 h-3" />
              {displayConfig.category === "local"
                ? language === "zh" ? "本地" : "Local"
                : displayConfig.category === "enterprise"
                  ? language === "zh" ? "企业" : "Enterprise"
                  : language === "zh" ? "云端" : "Cloud"}
            </span>
            <span className="text-2xs text-grid-dim">
              {models.length} {language === "zh" ? "个模型" : "models"}
              {isModelsFetched && (
                <span className="ml-1 text-grid-success">
                  ({language === "zh" ? "已获取" : "fetched"})
                </span>
              )}
            </span>
            {/* Capability badges */}
            {capabilities?.supportsToolCalling && (
              <span className="flex items-center gap-0.5 px-1.5 py-0.5 text-2xs bg-green-500/10 text-green-500 rounded">
                <Wrench className="w-2.5 h-2.5" />
                {language === "zh" ? "工具" : "Tools"}
              </span>
            )}
            {capabilities?.supportsAgentMode && (
              <span className="flex items-center gap-0.5 px-1.5 py-0.5 text-2xs bg-purple-500/10 text-purple-500 rounded">
                <Bot className="w-2.5 h-2.5" />
                {language === "zh" ? "智能体" : "Agent"}
              </span>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          {isConfigured && !isActive && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onSelect();
              }}
              className="px-3 py-1.5 text-xs font-medium bg-grid-accent/20 text-grid-accent rounded-lg hover:bg-grid-accent/30 transition-colors"
            >
              {language === "zh" ? "使用" : "Use"}
            </button>
          )}
          {displayConfig.docsUrl && (
            <a
              href={displayConfig.docsUrl}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-bg transition-colors"
              title={language === "zh" ? "文档" : "Documentation"}
            >
              <ExternalLink className="w-4 h-4" />
            </a>
          )}
          <button className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-bg transition-colors">
            {isExpanded ? (
              <ChevronDown className="w-4 h-4" />
            ) : (
              <ChevronRight className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>

      {/* Expanded Content */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-4 space-y-4 border-t border-grid-border pt-4">
              {/* Configuration Fields */}
              {configSchema.fields.length > 0 && (
                <div className="space-y-3">
                  <h5 className="text-xs font-medium text-grid-muted uppercase tracking-wide">
                    {language === "zh" ? "配置" : "Configuration"}
                  </h5>
                  {configSchema.fields.map((field) => (
                    <div key={field.key} className="space-y-1.5">
                      <label className="flex items-center justify-between">
                        <span className="text-sm text-grid-text">
                          {language === "zh" ? field.labelZh : field.label}
                          {field.required && <span className="text-grid-error ml-1">*</span>}
                        </span>
                        {field.helpText && (
                          <span
                            className="text-2xs text-grid-dim"
                            title={language === "zh" ? field.helpTextZh : field.helpText}
                          >
                            <Info className="w-3 h-3 inline mr-1" />
                            {language === "zh" ? field.helpTextZh : field.helpText}
                          </span>
                        )}
                      </label>
                      <div className="relative">
                        {field.type === "password" ? (
                          <>
                            <input
                              type={showPasswords[field.key] ? "text" : "password"}
                              value={(localConfig[field.key] as string) || ""}
                              onChange={(e) => handleConfigChange(field.key, e.target.value)}
                              placeholder={field.placeholder}
                              className="
                                w-full px-3 py-2 pr-10 bg-grid-bg border border-grid-border rounded-lg
                                text-sm text-grid-text placeholder-grid-muted
                                focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50
                              "
                            />
                            <button
                              type="button"
                              onClick={() => togglePasswordVisibility(field.key)}
                              className="absolute right-3 top-1/2 -translate-y-1/2 text-grid-muted hover:text-grid-text"
                            >
                              {showPasswords[field.key] ? (
                                <EyeOff className="w-4 h-4" />
                              ) : (
                                <Eye className="w-4 h-4" />
                              )}
                            </button>
                          </>
                        ) : field.type === "number" ? (
                          <input
                            type="number"
                            value={(localConfig[field.key] as number) || ""}
                            onChange={(e) => handleConfigChange(field.key, parseInt(e.target.value) || 0)}
                            placeholder={field.placeholder}
                            className="
                              w-full px-3 py-2 bg-grid-bg border border-grid-border rounded-lg
                              text-sm text-grid-text placeholder-grid-muted
                              focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50
                            "
                          />
                        ) : (
                          <input
                            type={field.type === "url" ? "url" : "text"}
                            value={(localConfig[field.key] as string) || ""}
                            onChange={(e) => handleConfigChange(field.key, e.target.value)}
                            placeholder={field.placeholder}
                            className="
                              w-full px-3 py-2 bg-grid-bg border border-grid-border rounded-lg
                              text-sm text-grid-text placeholder-grid-muted
                              focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50
                            "
                          />
                        )}
                      </div>
                    </div>
                  ))}

                  {/* Save Button */}
                  <div className="flex items-center justify-end gap-2 pt-2">
                    {saveSuccess && (
                      <span className="flex items-center gap-1 text-xs text-grid-success">
                        <Check className="w-3 h-3" />
                        {language === "zh" ? "已保存" : "Saved"}
                      </span>
                    )}
                    <button
                      onClick={handleSave}
                      disabled={isSaving}
                      className="
                        flex items-center gap-1.5 px-4 py-2 text-sm font-medium
                        bg-grid-accent text-grid-bg rounded-lg
                        hover:bg-grid-accent-bright disabled:opacity-50
                        transition-colors
                      "
                    >
                      {isSaving ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <Check className="w-4 h-4" />
                      )}
                      {language === "zh" ? "保存配置" : "Save Config"}
                    </button>
                  </div>
                </div>
              )}

              {/* Model Selection */}
              {models.length > 0 && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <h5 className="text-xs font-medium text-grid-muted uppercase tracking-wide">
                        {language === "zh" ? "可用模型" : "Available Models"}
                      </h5>
                      {isModelsFetched && fetchedCache?.lastFetched && (
                        <span className="text-2xs text-grid-success flex items-center gap-1">
                          <CheckCircle2 className="w-3 h-3" />
                          {language === "zh" ? "已动态获取" : "Dynamically fetched"}
                        </span>
                      )}
                      {fetchedCache?.error && (
                        <span className="text-2xs text-grid-error flex items-center gap-1">
                          <AlertCircle className="w-3 h-3" />
                          {fetchedCache.error}
                        </span>
                      )}
                    </div>
                    {capabilities?.supportsDynamicModelFetch && (
                      <button
                        onClick={handleFetchModels}
                        disabled={isModelsFetching || !isConfigured}
                        className={`
                          flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg
                          transition-colors
                          ${isConfigured
                            ? "bg-grid-accent/10 text-grid-accent hover:bg-grid-accent/20"
                            : "bg-grid-bg text-grid-dim cursor-not-allowed"
                          }
                        `}
                        title={!isConfigured
                          ? (language === "zh" ? "请先配置供应商" : "Please configure provider first")
                          : (language === "zh" ? "从API获取模型列表" : "Fetch models from API")
                        }
                      >
                        {isModelsFetching ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <Download className="w-3.5 h-3.5" />
                        )}
                        {language === "zh" ? "获取模型" : "Fetch Models"}
                      </button>
                    )}
                  </div>
                  <div className="grid gap-2">
                    {models.map((model) => {
                      const isSelected = model.id === selectedModel;
                      return (
                        <button
                          key={model.id}
                          onClick={() => handleModelSelect(model.id)}
                          className={`
                            flex items-center gap-3 p-3 rounded-lg border text-left transition-all
                            ${isSelected
                              ? "border-grid-accent bg-grid-accent/10"
                              : "border-grid-border bg-grid-bg hover:border-grid-border-bright"
                            }
                          `}
                        >
                          <div className={`
                            w-5 h-5 rounded-full border-2 flex items-center justify-center transition-colors
                            ${isSelected ? "border-grid-accent bg-grid-accent" : "border-grid-border"}
                          `}>
                            {isSelected && <Check className="w-3 h-3 text-grid-bg" />}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2">
                              <span className={`text-sm font-medium ${isSelected ? "text-grid-accent" : "text-grid-text"}`}>
                                {model.displayName || model.name}
                              </span>
                              <span className="text-2xs text-grid-dim bg-grid-panel px-1.5 py-0.5 rounded">
                                {formatContextLength(model.contextLength)}
                              </span>
                            </div>
                            {model.description && (
                              <p className="text-xs text-grid-muted mt-0.5 truncate">
                                {model.description}
                              </p>
                            )}
                            {model.capabilities && model.capabilities.length > 0 && (
                              <div className="flex flex-wrap gap-1 mt-1.5">
                                {model.capabilities.slice(0, 5).map((cap) => (
                                  <CapabilityBadge key={cap} capability={cap} language={language} />
                                ))}
                                {model.capabilities.length > 5 && (
                                  <span className="text-2xs text-grid-dim">
                                    +{model.capabilities.length - 5}
                                  </span>
                                )}
                              </div>
                            )}
                          </div>
                          {model.pricing && (
                            <div className="text-right">
                              <p className="text-2xs text-grid-muted">
                                {model.pricing.currency === "CNY" ? "¥" : "$"}{model.pricing.input}/M in
                              </p>
                              <p className="text-2xs text-grid-muted">
                                {model.pricing.currency === "CNY" ? "¥" : "$"}{model.pricing.output}/M out
                              </p>
                            </div>
                          )}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ============================================
// Fallback Provider Manager
// ============================================

interface FallbackManagerProps {
  fallbackProviders: LLMProviderType[];
  onUpdate: (providers: LLMProviderType[]) => void;
}

function FallbackManager({ fallbackProviders, onUpdate }: FallbackManagerProps) {
  const { language } = useAppStore();
  const { availableProviders } = useLLMConfigStore();

  const configuredProviders = availableProviders.filter((p) => p.status.isConfigured);
  const availableForFallback = configuredProviders.filter(
    (p) => !fallbackProviders.includes(p.id)
  );

  const handleAdd = useCallback(
    (providerId: LLMProviderType) => {
      onUpdate([...fallbackProviders, providerId]);
    },
    [fallbackProviders, onUpdate]
  );

  const handleRemove = useCallback(
    (providerId: LLMProviderType) => {
      onUpdate(fallbackProviders.filter((p) => p !== providerId));
    },
    [fallbackProviders, onUpdate]
  );

  const handleReorder = useCallback(
    (fromIndex: number, toIndex: number) => {
      const newProviders = [...fallbackProviders];
      const [removed] = newProviders.splice(fromIndex, 1);
      newProviders.splice(toIndex, 0, removed);
      onUpdate(newProviders);
    },
    [fallbackProviders, onUpdate]
  );

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h5 className="text-xs font-medium text-grid-muted uppercase tracking-wide">
          {language === "zh" ? "备用供应商链" : "Fallback Provider Chain"}
        </h5>
        <span className="text-2xs text-grid-dim">
          {language === "zh"
            ? "主供应商失败时自动切换"
            : "Auto-switch on primary failure"}
        </span>
      </div>

      {/* Fallback Chain */}
      <div className="space-y-2">
        {fallbackProviders.length === 0 ? (
          <p className="text-xs text-grid-muted py-3 text-center">
            {language === "zh" ? "暂无备用供应商" : "No fallback providers configured"}
          </p>
        ) : (
          fallbackProviders.map((providerId, index) => {
            const display = PROVIDER_DISPLAY_CONFIG[providerId];
            return (
              <div
                key={providerId}
                className="flex items-center gap-3 p-2 bg-grid-bg rounded-lg border border-grid-border"
              >
                <GripVertical className="w-4 h-4 text-grid-dim cursor-move" />
                <span className="w-5 h-5 rounded-full bg-grid-panel text-center text-xs text-grid-muted leading-5">
                  {index + 1}
                </span>
                <ProviderIcon providerId={providerId} className="w-4 h-4" />
                <span className="flex-1 text-sm text-grid-text">
                  {language === "zh" ? display.nameZh : display.name}
                </span>
                <button
                  onClick={() => handleRemove(providerId)}
                  className="p-1 rounded text-grid-muted hover:text-grid-error transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* Add Fallback Button */}
      {availableForFallback.length > 0 && (
        <div className="relative">
          <select
            onChange={(e) => {
              if (e.target.value) {
                handleAdd(e.target.value as LLMProviderType);
                e.target.value = "";
              }
            }}
            className="
              w-full px-3 py-2 bg-grid-bg border border-grid-border border-dashed rounded-lg
              text-sm text-grid-muted appearance-none cursor-pointer
              hover:border-grid-border-bright focus:outline-none focus:border-grid-accent
            "
          >
            <option value="">
              {language === "zh" ? "+ 添加备用供应商" : "+ Add fallback provider"}
            </option>
            {availableForFallback.map((p) => {
              const display = PROVIDER_DISPLAY_CONFIG[p.id];
              return (
                <option key={p.id} value={p.id}>
                  {language === "zh" ? display.nameZh : display.name}
                </option>
              );
            })}
          </select>
          <Plus className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted pointer-events-none" />
        </div>
      )}
    </div>
  );
}

// ============================================
// Default Settings Panel
// ============================================

function DefaultSettingsPanel() {
  const { language } = useAppStore();
  const { defaultSettings, updateDefaultSettings } = useLLMConfigStore();

  return (
    <div className="space-y-4">
      <h5 className="text-xs font-medium text-grid-muted uppercase tracking-wide">
        {language === "zh" ? "默认生成参数" : "Default Generation Settings"}
      </h5>

      {/* Temperature */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-sm text-grid-text">
            {language === "zh" ? "温度" : "Temperature"}
          </label>
          <span className="text-sm text-grid-accent font-mono">
            {defaultSettings.temperature.toFixed(1)}
          </span>
        </div>
        <input
          type="range"
          min="0"
          max="2"
          step="0.1"
          value={defaultSettings.temperature}
          onChange={(e) => updateDefaultSettings({ temperature: parseFloat(e.target.value) })}
          className="w-full h-1.5 bg-grid-bg rounded-lg appearance-none cursor-pointer accent-grid-accent"
        />
        <div className="flex justify-between text-2xs text-grid-dim">
          <span>{language === "zh" ? "精确" : "Precise"}</span>
          <span>{language === "zh" ? "创意" : "Creative"}</span>
        </div>
      </div>

      {/* Max Tokens */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-sm text-grid-text">
            {language === "zh" ? "最大令牌数" : "Max Tokens"}
          </label>
          <span className="text-sm text-grid-accent font-mono">
            {defaultSettings.maxTokens.toLocaleString()}
          </span>
        </div>
        <input
          type="range"
          min="256"
          max="32768"
          step="256"
          value={defaultSettings.maxTokens}
          onChange={(e) => updateDefaultSettings({ maxTokens: parseInt(e.target.value) })}
          className="w-full h-1.5 bg-grid-bg rounded-lg appearance-none cursor-pointer accent-grid-accent"
        />
        <div className="flex justify-between text-2xs text-grid-dim">
          <span>256</span>
          <span>32K</span>
        </div>
      </div>

      {/* Top P */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-sm text-grid-text">Top P</label>
          <span className="text-sm text-grid-accent font-mono">
            {defaultSettings.topP.toFixed(2)}
          </span>
        </div>
        <input
          type="range"
          min="0"
          max="1"
          step="0.05"
          value={defaultSettings.topP}
          onChange={(e) => updateDefaultSettings({ topP: parseFloat(e.target.value) })}
          className="w-full h-1.5 bg-grid-bg rounded-lg appearance-none cursor-pointer accent-grid-accent"
        />
      </div>

      {/* System Prompt */}
      <div className="space-y-2">
        <label className="text-sm text-grid-text">
          {language === "zh" ? "默认系统提示词" : "Default System Prompt"}
        </label>
        <textarea
          value={defaultSettings.systemPrompt}
          onChange={(e) => updateDefaultSettings({ systemPrompt: e.target.value })}
          placeholder={
            language === "zh"
              ? "输入默认系统提示词（可选）..."
              : "Enter default system prompt (optional)..."
          }
          rows={3}
          className="
            w-full px-3 py-2 bg-grid-bg border border-grid-border rounded-lg
            text-sm text-grid-text placeholder-grid-muted resize-none
            focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50
          "
        />
      </div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function LLMProviderSettings() {
  const { language } = useAppStore();
  const {
    activeProvider,
    activeModel,
    availableProviders,
    fallbackProviders,
    isLoading,
    error,
    fetchProviders,
    setActiveProvider,
    setActiveModel,
    setFallbackProviders,
    clearError,
  } = useLLMConfigStore();

  const [expandedProviders, setExpandedProviders] = useState<Set<LLMProviderType>>(
    new Set([activeProvider])
  );
  const [activeTab, setActiveTab] = useState<"providers" | "settings">("providers");

  // Fetch providers on mount
  useEffect(() => {
    fetchProviders();
  }, [fetchProviders]);

  const toggleProvider = useCallback((providerId: LLMProviderType) => {
    setExpandedProviders((prev) => {
      const next = new Set(prev);
      if (next.has(providerId)) {
        next.delete(providerId);
      } else {
        next.add(providerId);
      }
      return next;
    });
  }, []);

  const handleSelectProvider = useCallback(
    (providerId: LLMProviderType) => {
      setActiveProvider(providerId);
      const providerInfo = availableProviders.find((p) => p.id === providerId);
      if (providerInfo?.models.length) {
        setActiveModel(providerInfo.models[0].id);
      }
    },
    [setActiveProvider, setActiveModel, availableProviders]
  );

  // Group providers by category
  const providersByCategory = useMemo(() => {
    const categories: Record<ProviderCategory, LLMProviderType[]> = {
      local: [],
      cloud: [],
      enterprise: [],
    };

    Object.entries(PROVIDER_DISPLAY_CONFIG).forEach(([id, config]) => {
      categories[config.category].push(id as LLMProviderType);
    });

    return categories;
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-medium text-grid-text">
            {language === "zh" ? "LLM 供应商配置" : "LLM Provider Configuration"}
          </h3>
          <p className="text-sm text-grid-muted mt-0.5">
            {language === "zh"
              ? "配置和管理多个 AI 模型供应商"
              : "Configure and manage multiple AI model providers"}
          </p>
        </div>
        <button
          onClick={() => fetchProviders()}
          disabled={isLoading}
          className="flex items-center gap-2 px-3 py-1.5 text-sm text-grid-muted hover:text-grid-text rounded-lg hover:bg-grid-panel transition-colors"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
          {language === "zh" ? "刷新" : "Refresh"}
        </button>
      </div>

      {/* Error Message */}
      {error && (
        <div className="flex items-center gap-3 p-3 bg-grid-error/10 border border-grid-error/30 rounded-lg">
          <AlertCircle className="w-5 h-5 text-grid-error" />
          <p className="flex-1 text-sm text-grid-error">{error}</p>
          <button
            onClick={clearError}
            className="p-1 rounded text-grid-error hover:bg-grid-error/20"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Current Selection Display */}
      <div className="p-4 bg-grid-bg rounded-xl border border-grid-border">
        <div className="flex items-center gap-4">
          <div className="p-3 rounded-xl bg-grid-accent/20">
            <ProviderIcon providerId={activeProvider} className="w-6 h-6" />
          </div>
          <div className="flex-1">
            <p className="text-xs text-grid-muted">
              {language === "zh" ? "当前活跃供应商" : "Currently Active"}
            </p>
            <h4 className="text-lg font-medium text-grid-text">
              {language === "zh"
                ? PROVIDER_DISPLAY_CONFIG[activeProvider]?.nameZh
                : PROVIDER_DISPLAY_CONFIG[activeProvider]?.name}
            </h4>
            <p className="text-sm text-grid-accent">{activeModel}</p>
          </div>
          <div className="text-right">
            <p className="text-xs text-grid-muted">
              {language === "zh" ? "备用供应商" : "Fallback"}
            </p>
            <p className="text-sm text-grid-text">
              {fallbackProviders.length > 0
                ? `${fallbackProviders.length} ${language === "zh" ? "个" : ""}`
                : language === "zh" ? "无" : "None"}
            </p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 p-1 bg-grid-bg rounded-lg">
        {[
          { id: "providers" as const, labelEn: "Providers", labelZh: "供应商" },
          { id: "settings" as const, labelEn: "Settings", labelZh: "设置" },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`
              flex-1 px-4 py-2 text-sm font-medium rounded-md transition-colors
              ${activeTab === tab.id
                ? "bg-grid-panel text-grid-text shadow"
                : "text-grid-muted hover:text-grid-text"
              }
            `}
          >
            {language === "zh" ? tab.labelZh : tab.labelEn}
          </button>
        ))}
      </div>

      {/* Content */}
      <AnimatePresence mode="wait">
        {activeTab === "providers" ? (
          <motion.div
            key="providers"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-6"
          >
            {/* Local Providers */}
            {providersByCategory.local.length > 0 && (
              <div className="space-y-3">
                <h4 className="flex items-center gap-2 text-sm font-medium text-grid-text">
                  <Server className="w-4 h-4 text-grid-gmcp" />
                  {language === "zh" ? "本地部署" : "Local Deployment"}
                </h4>
                <div className="space-y-3">
                  {providersByCategory.local.map((providerId) => (
                    <ProviderCard
                      key={providerId}
                      providerId={providerId}
                      isExpanded={expandedProviders.has(providerId)}
                      isActive={activeProvider === providerId}
                      onToggleExpand={() => toggleProvider(providerId)}
                      onSelect={() => handleSelectProvider(providerId)}
                    />
                  ))}
                </div>
              </div>
            )}

            {/* Cloud Providers */}
            {providersByCategory.cloud.length > 0 && (
              <div className="space-y-3">
                <h4 className="flex items-center gap-2 text-sm font-medium text-grid-text">
                  <Cloud className="w-4 h-4 text-grid-isdp" />
                  {language === "zh" ? "云端服务" : "Cloud Services"}
                </h4>
                <div className="space-y-3">
                  {providersByCategory.cloud.map((providerId) => (
                    <ProviderCard
                      key={providerId}
                      providerId={providerId}
                      isExpanded={expandedProviders.has(providerId)}
                      isActive={activeProvider === providerId}
                      onToggleExpand={() => toggleProvider(providerId)}
                      onSelect={() => handleSelectProvider(providerId)}
                    />
                  ))}
                </div>
              </div>
            )}

            {/* Enterprise Providers */}
            {providersByCategory.enterprise.length > 0 && (
              <div className="space-y-3">
                <h4 className="flex items-center gap-2 text-sm font-medium text-grid-text">
                  <Building2 className="w-4 h-4 text-grid-fcds" />
                  {language === "zh" ? "企业服务" : "Enterprise Services"}
                </h4>
                <div className="space-y-3">
                  {providersByCategory.enterprise.map((providerId) => (
                    <ProviderCard
                      key={providerId}
                      providerId={providerId}
                      isExpanded={expandedProviders.has(providerId)}
                      isActive={activeProvider === providerId}
                      onToggleExpand={() => toggleProvider(providerId)}
                      onSelect={() => handleSelectProvider(providerId)}
                    />
                  ))}
                </div>
              </div>
            )}
          </motion.div>
        ) : (
          <motion.div
            key="settings"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-6"
          >
            {/* Default Settings */}
            <div className="p-4 bg-grid-panel rounded-xl border border-grid-border">
              <DefaultSettingsPanel />
            </div>

            {/* Fallback Chain */}
            <div className="p-4 bg-grid-panel rounded-xl border border-grid-border">
              <FallbackManager
                fallbackProviders={fallbackProviders}
                onUpdate={setFallbackProviders}
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default LLMProviderSettings;
