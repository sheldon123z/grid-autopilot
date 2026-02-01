import { useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import type { LLMProvider, LLMProviderInfo } from "../../../api/client";

interface ChatSettingsProps {
  showSettings: boolean;
  isMinimized: boolean;
  isExpanded: boolean;
  isZh: boolean;
  selectedProvider: LLMProvider;
  selectedModel: string;
  providers: LLMProviderInfo[];
  systemPrompt: string;
  temperature: number;
  onProviderChange: (provider: LLMProvider) => void;
  onModelChange: (model: string) => void;
  onSystemPromptChange: (prompt: string) => void;
  onTemperatureChange: (temp: number) => void;
}

import { ProviderDropdown } from "./ProviderDropdown";

export function ChatSettings({
  showSettings,
  isMinimized,
  isExpanded,
  isZh,
  selectedProvider,
  selectedModel,
  providers,
  systemPrompt,
  temperature,
  onProviderChange,
  onModelChange,
  onSystemPromptChange,
  onTemperatureChange,
}: ChatSettingsProps) {
  const settingsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (settingsRef.current && !settingsRef.current.contains(e.target as Node)) {
        // Parent component will handle hiding settings
      }
    };
    if (showSettings) document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [showSettings]);

  return (
    <AnimatePresence>
      {showSettings && !isMinimized && (
        <motion.div
          ref={settingsRef}
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: "auto", opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          className="border-b border-grid-border bg-grid-bg/50 overflow-hidden"
          role="region"
          aria-label={isZh ? "聊天设置面板" : "Chat settings panel"}
        >
          <div className="p-3 space-y-3">
            {/* Provider Selection */}
            <div className="flex items-center justify-between" role="group" aria-labelledby="model-label">
              <span id="model-label" className="text-2xs text-grid-muted">{isZh ? "模型" : "Model"}</span>
              <ProviderDropdown
                selectedProvider={selectedProvider}
                selectedModel={selectedModel}
                providers={providers}
                onProviderChange={onProviderChange}
                onModelChange={onModelChange}
                isCompact={!isExpanded}
              />
            </div>

            {/* Temperature */}
            <div role="group" aria-labelledby="temperature-label">
              <div className="flex items-center justify-between mb-1">
                <label id="temperature-label" htmlFor="chat-temperature-slider" className="text-2xs text-grid-muted">
                  {isZh ? "温度" : "Temperature"}
                </label>
                <output
                  id="chat-temperature-value"
                  htmlFor="chat-temperature-slider"
                  className="text-2xs text-grid-text font-mono"
                  aria-live="polite"
                >
                  {temperature.toFixed(1)}
                </output>
              </div>
              <input
                id="chat-temperature-slider"
                type="range"
                min="0"
                max="2"
                step="0.1"
                value={temperature}
                onChange={(e) => onTemperatureChange(parseFloat(e.target.value))}
                className="w-full h-1 bg-grid-bg rounded appearance-none cursor-pointer accent-grid-accent focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
                aria-valuemin={0}
                aria-valuemax={2}
                aria-valuenow={temperature}
                aria-valuetext={`${temperature.toFixed(1)} ${isZh ? "温度值" : "temperature"}`}
                aria-describedby="temperature-description"
              />
              <span id="temperature-description" className="sr-only">
                {isZh
                  ? "控制模型输出的随机性，较低的值产生更确定的回复，较高的值产生更有创造性的回复"
                  : "Controls randomness of model output. Lower values produce more deterministic responses, higher values produce more creative responses"}
              </span>
            </div>

            {/* System Prompt */}
            <div role="group" aria-labelledby="system-prompt-label">
              <label id="system-prompt-label" htmlFor="chat-system-prompt" className="text-2xs text-grid-muted block mb-1">
                {isZh ? "系统提示" : "System Prompt"}
              </label>
              <textarea
                id="chat-system-prompt"
                value={systemPrompt}
                onChange={(e) => onSystemPromptChange(e.target.value)}
                className="w-full px-2 py-1.5 bg-grid-panel border border-grid-border rounded text-xs text-grid-text resize-none focus:outline-none focus:border-grid-accent focus:ring-2 focus:ring-grid-accent/20"
                rows={2}
                placeholder={isZh ? "输入系统提示..." : "Enter system prompt..."}
                aria-label={isZh ? "系统提示" : "System prompt"}
                aria-describedby="system-prompt-description"
              />
              <span id="system-prompt-description" className="sr-only">
                {isZh
                  ? "设置AI助手的角色和行为指导"
                  : "Set the role and behavior guidance for the AI assistant"}
              </span>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}