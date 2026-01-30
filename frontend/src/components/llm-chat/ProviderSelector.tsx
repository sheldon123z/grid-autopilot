/**
 * ProviderSelector Component
 * Dropdown for selecting LLM provider and model
 */

import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Server,
  Cloud,
  ChevronDown,
  Check,
  Sparkles,
} from "lucide-react";
import { useAppStore } from "../../stores";
import { useClickOutside } from "../../hooks";
import type { LLMProvider, LLMProviderInfo } from "../../api/client";
import { PROVIDER_DISPLAY_CONFIG } from "../../types/llm";

// ============================================
// Provider Display Info
// ============================================

// Use centralized provider display configs, mapping to legacy icon components
export const providerDisplayInfo: Record<LLMProvider, { name: string; nameZh: string; icon: typeof Server; color: string }> = Object.fromEntries(
  Object.entries(PROVIDER_DISPLAY_CONFIG).map(([id, config]) => [
    id,
    {
      name: config.name,
      nameZh: config.nameZh,
      icon: config.category === "local" ? Server : Cloud,
      color: config.color,
    },
  ])
) as Record<LLMProvider, { name: string; nameZh: string; icon: typeof Server; color: string }>;

// ============================================
// Provider Selector Component
// ============================================

interface ProviderSelectorProps {
  selectedProvider: LLMProvider;
  selectedModel: string;
  availableProviders: LLMProviderInfo[];
  onProviderChange: (provider: LLMProvider) => void;
  onModelChange: (model: string) => void;
  isLoading: boolean;
}

export function ProviderSelector({
  selectedProvider,
  selectedModel,
  availableProviders,
  onProviderChange,
  onModelChange,
  isLoading,
}: ProviderSelectorProps): JSX.Element {
  const { language } = useAppStore();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useClickOutside(dropdownRef, () => setIsOpen(false), isOpen);

  const currentProviderInfo = providerDisplayInfo[selectedProvider];
  const currentProviderData = availableProviders.find((p) => p.id === selectedProvider);
  const currentModelData = currentProviderData?.models.find((m) => m.id === selectedModel);
  const Icon = currentProviderInfo?.icon || Server;

  return (
    <div className="relative" ref={dropdownRef}>
      <motion.button
        onClick={() => setIsOpen(!isOpen)}
        disabled={isLoading}
        className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-all border disabled:opacity-50"
        style={{
          background: isOpen ? "rgba(167, 139, 250, 0.1)" : "rgba(20, 28, 44, 0.8)",
          borderColor: isOpen ? "rgba(167, 139, 250, 0.4)" : "rgba(48, 68, 100, 0.5)",
        }}
        whileHover={{
          borderColor: "rgba(167, 139, 250, 0.4)",
        }}
      >
        <Icon className={`w-4 h-4 ${currentProviderInfo?.color || "text-grid-muted"}`} />
        <span className="text-grid-text">{currentProviderInfo?.name || selectedProvider}</span>
        <span className="text-grid-muted text-xs">/ {selectedModel}</span>
        {currentModelData?.contextLength && (
          <span className="text-2xs text-grid-dim bg-grid-bg/50 px-1.5 rounded border border-grid-border/30">
            {Math.round(currentModelData.contextLength / 1000)}K
          </span>
        )}
        <motion.div animate={{ rotate: isOpen ? 180 : 0 }} transition={{ duration: 0.2 }}>
          <ChevronDown className="w-3.5 h-3.5 text-grid-muted" />
        </motion.div>
      </motion.button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.95 }}
            transition={{ duration: 0.15 }}
            className="absolute top-full left-0 mt-2 w-72 rounded-xl shadow-lg z-50 overflow-hidden"
            style={{
              background: "linear-gradient(145deg, rgba(20, 28, 44, 0.98) 0%, rgba(14, 20, 32, 0.95) 100%)",
              backdropFilter: "blur(20px)",
              border: "1px solid rgba(48, 68, 100, 0.6)",
              boxShadow: "0 20px 60px rgba(0, 0, 0, 0.4), 0 0 40px rgba(167, 139, 250, 0.1)",
            }}
          >
            <div className="p-2 border-b border-grid-border/50">
              <span className="text-xs text-grid-muted">
                {language === "zh" ? "选择 AI 供应商" : "Select AI Provider"}
              </span>
            </div>
            <div className="max-h-64 overflow-y-auto">
              {availableProviders.map((provider) => {
                const info = providerDisplayInfo[provider.id];
                const ProviderIcon = info?.icon || Server;
                const isSelected = provider.id === selectedProvider;

                return (
                  <div key={provider.id} className="border-b border-grid-border/30 last:border-b-0">
                    <motion.button
                      onClick={() => {
                        onProviderChange(provider.id);
                        if (provider.models.length > 0) {
                          onModelChange(provider.models[0].id);
                        }
                      }}
                      className="w-full flex items-center gap-3 px-3 py-2 text-left transition-colors"
                      style={{
                        background: isSelected ? "rgba(167, 139, 250, 0.1)" : "transparent",
                      }}
                      whileHover={{
                        background: isSelected ? "rgba(167, 139, 250, 0.15)" : "rgba(32, 45, 68, 0.5)",
                      }}
                    >
                      <ProviderIcon className={`w-4 h-4 ${info?.color || "text-grid-muted"}`} />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className={`text-sm ${isSelected ? "text-grid-isdp font-medium" : "text-grid-text"}`}>
                            {language === "zh" ? info?.nameZh : info?.name}
                          </span>
                          {!provider.isConfigured && (
                            <span className="px-1.5 py-0.5 text-2xs bg-grid-warning/20 text-grid-warning rounded border border-grid-warning/30">
                              {language === "zh" ? "未配置" : "Not configured"}
                            </span>
                          )}
                        </div>
                        <span className="text-xs text-grid-muted truncate">{provider.description}</span>
                      </div>
                      {isSelected && <Check className="w-4 h-4 text-grid-isdp" />}
                    </motion.button>

                    {/* Model list when provider is selected */}
                    <AnimatePresence>
                      {isSelected && provider.models.length > 0 && (
                        <motion.div
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          className="bg-grid-bg/30 px-3 py-2 space-y-1 overflow-hidden"
                        >
                          <span className="text-2xs text-grid-dim">
                            {language === "zh" ? "可用模型" : "Available Models"}
                          </span>
                          {provider.models.map((model) => (
                            <motion.button
                              key={model.id}
                              onClick={() => {
                                onModelChange(model.id);
                                setIsOpen(false);
                              }}
                              className="w-full flex items-center gap-2 px-2 py-1.5 rounded text-left text-xs transition-colors"
                              style={{
                                background: selectedModel === model.id ? "rgba(167, 139, 250, 0.15)" : "transparent",
                                color: selectedModel === model.id ? "rgb(167, 139, 250)" : "rgb(var(--grid-muted-rgb))",
                              }}
                              whileHover={{
                                background: selectedModel === model.id ? "rgba(167, 139, 250, 0.2)" : "rgba(32, 45, 68, 0.5)",
                              }}
                            >
                              <Sparkles className="w-3 h-3" />
                              <span className="flex-1 truncate">{model.name || model.id}</span>
                              {model.contextLength && (
                                <span className="text-2xs text-grid-dim">{Math.round(model.contextLength / 1000)}K</span>
                              )}
                            </motion.button>
                          ))}
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
