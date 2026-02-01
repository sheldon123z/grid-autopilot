/**
 * ChatSettings Component
 * Settings panel for system prompt, temperature, and max tokens
 */

import { motion } from "framer-motion";
import { ChevronDown } from "lucide-react";
import { useAppStore } from "../../stores";

interface ChatSettingsProps {
  systemPrompt: string;
  temperature: number;
  maxTokens: number;
  onSystemPromptChange: (prompt: string) => void;
  onTemperatureChange: (temp: number) => void;
  onMaxTokensChange: (tokens: number) => void;
  isOpen: boolean;
  onToggle: () => void;
}

export function ChatSettings({
  systemPrompt,
  temperature,
  maxTokens,
  onSystemPromptChange,
  onTemperatureChange,
  onMaxTokensChange,
  isOpen,
  onToggle,
}: ChatSettingsProps): JSX.Element | null {
  const { language } = useAppStore();

  if (!isOpen) return null;

  // Preset prompts configuration
  const presetPrompts = [
    {
      label: language === "zh" ? "调度助手" : "Dispatcher",
      prompt: language === "zh"
        ? "你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
        : "You are a Grid AutoPilot dispatcher assistant, helping operators analyze and handle grid-related issues.",
    },
    {
      label: language === "zh" ? "故障诊断" : "Diagnosis",
      prompt: language === "zh"
        ? "你是电力系统故障诊断专家，根据告警信息分析故障原因并提供处置建议。"
        : "You are a power system fault diagnosis expert, analyzing fault causes based on alarm information and providing handling suggestions.",
    },
    {
      label: language === "zh" ? "代码助手" : "Coder",
      prompt: language === "zh"
        ? "你是一个专业的编程助手，擅长Python、TypeScript等语言。"
        : "You are a professional coding assistant, proficient in Python, TypeScript, and other languages.",
    },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: -10, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -10, scale: 0.95 }}
      className="absolute top-full right-0 mt-2 w-80 rounded-xl shadow-lg z-50 overflow-hidden"
      style={{
        background: "linear-gradient(145deg, rgba(20, 28, 44, 0.98) 0%, rgba(14, 20, 32, 0.95) 100%)",
        backdropFilter: "blur(20px)",
        border: "1px solid rgba(48, 68, 100, 0.6)",
        boxShadow: "0 20px 60px rgba(0, 0, 0, 0.4), 0 0 40px rgba(167, 139, 250, 0.1)",
      }}
    >
      <div className="flex items-center justify-between p-3 border-b border-grid-border/50">
        <span className="text-sm font-medium text-grid-text">
          {language === "zh" ? "聊天设置" : "Chat Settings"}
        </span>
        <motion.button
          onClick={onToggle}
          className="p-1 rounded text-grid-muted hover:text-grid-text transition-colors"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
        >
          <ChevronDown className="w-4 h-4" />
        </motion.button>
      </div>

      <div className="p-4 space-y-4">
        {/* System Prompt */}
        <div>
          <label className="block text-xs text-grid-muted mb-1.5">
            {language === "zh" ? "系统提示词" : "System Prompt"}
          </label>
          <textarea
            value={systemPrompt}
            onChange={(e) => onSystemPromptChange(e.target.value)}
            placeholder={language === "zh" ? "输入系统提示词..." : "Enter system prompt..."}
            className="w-full px-3 py-2 rounded-lg text-sm text-grid-text placeholder-grid-muted resize-none focus:outline-none transition-all"
            style={{
              background: "rgba(5, 8, 15, 0.6)",
              border: "1px solid rgba(48, 68, 100, 0.5)",
            }}
            onFocus={(e) => {
              e.target.style.borderColor = "rgba(167, 139, 250, 0.5)";
              e.target.style.boxShadow = "0 0 20px rgba(167, 139, 250, 0.15)";
            }}
            onBlur={(e) => {
              e.target.style.borderColor = "rgba(48, 68, 100, 0.5)";
              e.target.style.boxShadow = "none";
            }}
            rows={3}
          />
        </div>

        {/* Temperature */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs text-grid-muted">
              {language === "zh" ? "温度" : "Temperature"}
            </label>
            <span className="text-xs text-grid-isdp font-mono">{temperature.toFixed(1)}</span>
          </div>
          <input
            type="range"
            min="0"
            max="2"
            step="0.1"
            value={temperature}
            onChange={(e) => onTemperatureChange(parseFloat(e.target.value))}
            className="w-full h-1.5 bg-grid-bg rounded-lg appearance-none cursor-pointer"
            style={{
              accentColor: "rgb(167, 139, 250)",
            }}
          />
          <div className="flex justify-between text-2xs text-grid-dim mt-1">
            <span>{language === "zh" ? "精确" : "Precise"}</span>
            <span>{language === "zh" ? "创意" : "Creative"}</span>
          </div>
        </div>

        {/* Max Tokens */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs text-grid-muted">
              {language === "zh" ? "最大令牌数" : "Max Tokens"}
            </label>
            <span className="text-xs text-grid-isdp font-mono">{maxTokens}</span>
          </div>
          <input
            type="range"
            min="256"
            max="8192"
            step="256"
            value={maxTokens}
            onChange={(e) => onMaxTokensChange(parseInt(e.target.value))}
            className="w-full h-1.5 bg-grid-bg rounded-lg appearance-none cursor-pointer"
            style={{
              accentColor: "rgb(167, 139, 250)",
            }}
          />
          <div className="flex justify-between text-2xs text-grid-dim mt-1">
            <span>256</span>
            <span>8192</span>
          </div>
        </div>

        {/* Presets */}
        <div className="pt-2 border-t border-grid-border/50">
          <label className="block text-xs text-grid-muted mb-2">
            {language === "zh" ? "预设提示词" : "Preset Prompts"}
          </label>
          <div className="flex flex-wrap gap-1.5">
            {presetPrompts.map((preset) => (
              <motion.button
                key={preset.label}
                onClick={() => onSystemPromptChange(preset.prompt)}
                className="px-2 py-1 text-2xs rounded text-grid-muted transition-colors"
                style={{
                  background: "rgba(32, 45, 68, 0.5)",
                  border: "1px solid rgba(48, 68, 100, 0.3)",
                }}
                whileHover={{
                  background: "rgba(167, 139, 250, 0.1)",
                  borderColor: "rgba(167, 139, 250, 0.3)",
                  color: "rgb(167, 139, 250)",
                }}
              >
                {preset.label}
              </motion.button>
            ))}
          </div>
        </div>
      </div>
    </motion.div>
  );
}
