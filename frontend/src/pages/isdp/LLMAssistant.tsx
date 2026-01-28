// ============================================
// Grid AutoPilot - ISDP LLM Assistant (Sci-Fi Optimized)
// ============================================
// Design System: Electric Control Room v3.0
// Platform Color: ISDP Purple (#a78bfa)
// Features:
// - Glassmorphism chat bubbles with backdrop-blur
// - AI avatar with purple glow halo
// - Streaming output with typing cursor animation
// - Thinking state with bouncing dots
// - AnimatedGrid background with ISDP color theme
// - Enhanced input area with glow effects

import { useState, useRef, useEffect, useCallback, useMemo, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useDebouncedCallback } from "use-debounce";
import {
  Bot,
  User,
  Send,
  Sparkles,
  Copy,
  Check,
  RefreshCw,
  Trash2,
  Settings,
  FileText,
  Zap,
  Calendar,
  Search,
  AlertTriangle,
  ChevronDown,
  Plus,
  MessageSquare,
  History,
  Server,
  Cloud,
  Download,
  Brain,
} from "lucide-react";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import { useAppStore, useLLMConfigStore } from "../../stores";
import type { ChatMessage, LLMTemplate } from "../../types";
import { PROVIDER_DISPLAY_CONFIG } from "../../types/llm";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

// Default user ID for demo (in production, this would come from auth)
const DEFAULT_USER_ID = "demo-user";

// ============================================
// Custom Hooks
// ============================================

/**
 * Hook to detect clicks outside of a ref element
 */
function useClickOutside<T extends HTMLElement>(
  ref: React.RefObject<T>,
  handler: () => void,
  enabled: boolean = true
) {
  useEffect(() => {
    if (!enabled) return;

    const handleClickOutside = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) {
        handler();
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [ref, handler, enabled]);
}

// Use centralized provider display configs, mapping to legacy icon components
const providerDisplayInfo: Record<LLMProvider, { name: string; nameZh: string; icon: typeof Server; color: string }> = Object.fromEntries(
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
// Template Categories
// ============================================

const templateCategories = {
  diagnosis: {
    label: "Diagnosis",
    labelZh: "故障诊断",
    icon: AlertTriangle,
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
  },
  scheduling: {
    label: "Scheduling",
    labelZh: "调度计划",
    icon: Calendar,
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
  },
  ticket: {
    label: "Ticket",
    labelZh: "票据生成",
    icon: FileText,
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
  },
  general: {
    label: "General",
    labelZh: "通用问答",
    icon: MessageSquare,
    color: "text-grid-accent",
    bgColor: "bg-grid-accent/10",
  },
};

// Mock templates
const mockTemplates: LLMTemplate[] = [
  {
    name: "fault_diagnosis",
    description: "故障诊断分析模板",
    template: "根据以下告警信息，分析可能的故障原因和处置建议：\n{alarm_info}",
    variables: ["alarm_info"],
    category: "diagnosis",
  },
  {
    name: "scheduling_plan",
    description: "调度计划生成模板",
    template: "生成以下设备的检修调度计划：\n设备：{equipment}\n时间范围：{time_range}\n约束条件：{constraints}",
    variables: ["equipment", "time_range", "constraints"],
    category: "scheduling",
  },
  {
    name: "work_ticket",
    description: "工作票据生成模板",
    template: "生成{ticket_type}工作票，作业内容：{work_content}，涉及设备：{equipment}",
    variables: ["ticket_type", "work_content", "equipment"],
    category: "ticket",
  },
  {
    name: "knowledge_qa",
    description: "知识库问答模板",
    template: "请回答关于电网运行的以下问题：{question}",
    variables: ["question"],
    category: "general",
  },
];

// ============================================
// Utility Functions
// ============================================

/**
 * Process LLM response to extract main content and thinking process.
 * Some models like DeepSeek R1 include <think>...</think> tags for reasoning.
 */
function processLLMResponse(content: string): { main: string; thinking?: string } {
  const thinkMatch = content.match(/<think>([\s\S]*?)<\/think>/);
  if (thinkMatch) {
    const thinking = thinkMatch[1].trim();
    const main = content.replace(/<think>[\s\S]*?<\/think>/, "").trim();
    return { main, thinking };
  }
  return { main: content };
}

// ============================================
// Animation Variants
// ============================================

const messageVariants = {
  hidden: { opacity: 0, y: 20, scale: 0.95 },
  visible: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 24,
    },
  },
  exit: {
    opacity: 0,
    y: -10,
    transition: { duration: 0.2 },
  },
};

const thinkingDotsVariants = {
  animate: {
    transition: {
      staggerChildren: 0.15,
    },
  },
};

const dotVariants = {
  initial: { y: 0 },
  animate: {
    y: [-4, 0, -4],
    transition: {
      duration: 0.6,
      repeat: Infinity,
      ease: "easeInOut",
    },
  },
};

// ============================================
// Thinking Dots Component
// ============================================

const ThinkingDots = memo(function ThinkingDots() {
  return (
    <motion.div
      className="flex items-center gap-1.5"
      variants={thinkingDotsVariants}
      initial="initial"
      animate="animate"
    >
      {[0, 1, 2].map((i) => (
        <motion.span
          key={i}
          className="w-2 h-2 rounded-full bg-grid-isdp"
          variants={dotVariants}
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </motion.div>
  );
});

// ============================================
// AI Avatar Component with Glow
// ============================================

const AIAvatar = memo(function AIAvatar({ isThinking = false }: { isThinking?: boolean }) {
  return (
    <div className="relative">
      {/* Outer glow ring */}
      <motion.div
        className="absolute -inset-1.5 rounded-2xl bg-gradient-to-br from-grid-isdp/40 to-grid-isdp/20"
        animate={isThinking ? {
          opacity: [0.4, 0.8, 0.4],
          scale: [1, 1.1, 1],
        } : {
          opacity: 0.3,
        }}
        transition={{
          duration: 2,
          repeat: isThinking ? Infinity : 0,
          ease: "easeInOut",
        }}
        style={{
          filter: "blur(8px)",
        }}
      />
      {/* Inner glow */}
      <motion.div
        className="absolute -inset-0.5 rounded-2xl"
        style={{
          background: "linear-gradient(135deg, rgba(167, 139, 250, 0.3) 0%, rgba(167, 139, 250, 0.1) 100%)",
          boxShadow: "0 0 20px rgba(167, 139, 250, 0.4), inset 0 0 10px rgba(167, 139, 250, 0.2)",
        }}
      />
      {/* Avatar container */}
      <div
        className="relative flex-shrink-0 w-10 h-10 rounded-2xl flex items-center justify-center backdrop-blur-sm bg-gradient-to-br from-grid-isdp/30 to-grid-isdp/15 border border-grid-isdp/30"
      >
        <Brain className="w-5 h-5 text-grid-isdp" />
      </div>
    </div>
  );
});

// ============================================
// User Avatar Component
// ============================================

const UserAvatar = memo(function UserAvatar() {
  return (
    <div
      className="flex-shrink-0 w-10 h-10 rounded-2xl flex items-center justify-center backdrop-blur-sm transition-transform duration-200 hover:scale-105 bg-gradient-to-br from-grid-accent/25 to-grid-accent/10 text-grid-accent border border-grid-accent/20"
      style={{
        boxShadow: "0 0 20px rgba(0, 229, 255, 0.15)",
      }}
    >
      <User className="w-5 h-5" />
    </div>
  );
});

// ============================================
// Message Component (memoized for performance)
// ============================================

interface MessageProps {
  message: ChatMessage;
  onCopy: (content: string) => void;
  onRetry?: () => void;
}

const Message = memo(function Message({ message, onCopy, onRetry }: MessageProps) {
  const [copied, setCopied] = useState(false);
  const [showThinking, setShowThinking] = useState(false);
  const { language } = useAppStore();

  const handleCopy = useCallback(() => {
    onCopy(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }, [message.content, onCopy]);

  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  // Process assistant messages to extract thinking tags (memoized)
  const processed = useMemo(
    () => (!isUser ? processLLMResponse(message.content) : { main: message.content }),
    [isUser, message.content]
  );

  if (isSystem) return null;

  return (
    <motion.div
      variants={messageVariants}
      initial="hidden"
      animate="visible"
      exit="exit"
      layout
      className={`flex gap-4 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      {isUser ? <UserAvatar /> : <AIAvatar />}

      {/* Content */}
      <div className={`flex-1 max-w-[75%] ${isUser ? "text-right" : ""}`}>
        {/* Thinking toggle (if present) */}
        {processed.thinking && (
          <motion.button
            onClick={() => setShowThinking(!showThinking)}
            className="flex items-center gap-1.5 text-2xs text-grid-muted hover:text-grid-isdp mb-2 transition-colors group"
            whileHover={{ x: 2 }}
          >
            <Sparkles className="w-3 h-3 group-hover:text-grid-isdp" />
            {language === "zh" ? (showThinking ? "隐藏思考过程" : "查看思考过程") : (showThinking ? "Hide thinking" : "Show thinking")}
            <motion.div
              animate={{ rotate: showThinking ? 180 : 0 }}
              transition={{ duration: 0.2 }}
            >
              <ChevronDown className="w-3 h-3" />
            </motion.div>
          </motion.button>
        )}

        {/* Thinking content (collapsible) - Glassmorphism Style */}
        <AnimatePresence>
          {processed.thinking && showThinking && (
            <motion.div
              initial={{ opacity: 0, height: 0, y: -10 }}
              animate={{ opacity: 1, height: "auto", y: 0 }}
              exit={{ opacity: 0, height: 0, y: -10 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="mb-3 px-4 py-3 rounded-xl text-xs text-grid-muted overflow-hidden"
              style={{
                background: "rgba(167, 139, 250, 0.08)",
                backdropFilter: "blur(12px)",
                border: "1px solid rgba(167, 139, 250, 0.15)",
                boxShadow: "inset 0 1px 0 rgba(255, 255, 255, 0.03)",
              }}
            >
              <div className="flex items-center gap-2 mb-2 text-grid-isdp">
                <Brain className="w-3.5 h-3.5" />
                <span className="font-medium text-2xs uppercase tracking-wider">
                  {language === "zh" ? "推理过程" : "Reasoning"}
                </span>
              </div>
              <p className="whitespace-pre-wrap break-words leading-relaxed">{processed.thinking}</p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main content - Glassmorphism Chat Bubbles */}
        <motion.div
          className={`relative inline-block px-5 py-4 rounded-2xl max-w-full ${isUser ? "ml-auto" : ""}`}
          style={isUser ? {
            background: "linear-gradient(145deg, rgba(0, 229, 255, 0.15) 0%, rgba(0, 229, 255, 0.08) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(0, 229, 255, 0.25)",
            borderRadius: "1.25rem 1.25rem 0.375rem 1.25rem",
            boxShadow: "0 4px 20px rgba(0, 0, 0, 0.15), inset 0 1px 0 rgba(255, 255, 255, 0.05)",
          } : {
            background: "linear-gradient(145deg, rgba(20, 28, 44, 0.9) 0%, rgba(14, 20, 32, 0.85) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(48, 68, 100, 0.5)",
            borderRadius: "1.25rem 1.25rem 1.25rem 0.375rem",
            boxShadow: "0 4px 24px rgba(0, 0, 0, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.03)",
          }}
          whileHover={{
            boxShadow: isUser
              ? "0 6px 28px rgba(0, 229, 255, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.08)"
              : "0 8px 32px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.05)",
          }}
        >
          <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-grid-text">{processed.main}</p>
        </motion.div>

        {/* Actions and metadata - Enhanced */}
        {!isUser && (
          <motion.div
            className="flex items-center gap-1.5 mt-2.5"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
          >
            <motion.button
              onClick={handleCopy}
              className="p-2 rounded-xl text-grid-muted hover:text-grid-text transition-all duration-200"
              style={{
                background: "rgba(20, 28, 44, 0.5)",
              }}
              whileHover={{
                background: "rgba(167, 139, 250, 0.1)",
                scale: 1.05,
              }}
              whileTap={{ scale: 0.95 }}
              title={language === "zh" ? "复制" : "Copy"}
            >
              {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
            </motion.button>
            {onRetry && (
              <motion.button
                onClick={onRetry}
                className="p-2 rounded-xl text-grid-muted hover:text-grid-text transition-all duration-200"
                style={{
                  background: "rgba(20, 28, 44, 0.5)",
                }}
                whileHover={{
                  background: "rgba(167, 139, 250, 0.1)",
                  scale: 1.05,
                }}
                whileTap={{ scale: 0.95 }}
                title={language === "zh" ? "重试" : "Retry"}
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </motion.button>
            )}
            {/* Token usage for this message */}
            {message.usage && (
              <span
                className="text-2xs text-grid-dim ml-2 flex items-center gap-1 px-2 py-1 rounded-lg"
                style={{
                  background: "rgba(167, 139, 250, 0.1)",
                  border: "1px solid rgba(167, 139, 250, 0.2)",
                }}
              >
                <Zap className="w-2.5 h-2.5 text-grid-isdp" />
                {message.usage.totalTokens.toLocaleString()}
              </span>
            )}
          </motion.div>
        )}

        {/* Timestamp */}
        {message.timestamp && (
          <p className={`text-2xs text-grid-dim mt-1.5 ${isUser ? "text-right" : ""}`}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </motion.div>
  );
});

// ============================================
// Streaming Message Component
// ============================================

interface StreamingMessageProps {
  content: string;
  isThinking: boolean;
  language: string;
}

const StreamingMessage = memo(function StreamingMessage({ content, isThinking, language }: StreamingMessageProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-4"
    >
      <AIAvatar isThinking={isThinking && !content} />
      <div className="flex-1 max-w-[75%]">
        <motion.div
          className="inline-block px-5 py-4 rounded-2xl"
          style={{
            background: "linear-gradient(145deg, rgba(20, 28, 44, 0.9) 0%, rgba(14, 20, 32, 0.85) 100%)",
            backdropFilter: "blur(16px)",
            border: "1px solid rgba(167, 139, 250, 0.3)",
            borderRadius: "1.25rem 1.25rem 1.25rem 0.375rem",
            boxShadow: "0 4px 24px rgba(0, 0, 0, 0.25), 0 0 30px rgba(167, 139, 250, 0.1)",
          }}
        >
          {content ? (
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-grid-text">
              {content}
              <span className="typing-cursor" />
            </p>
          ) : (
            <div className="flex items-center gap-3">
              <ThinkingDots />
              <span className="text-grid-muted text-sm">
                {language === "zh" ? "思考中" : "Thinking"}
              </span>
            </div>
          )}
        </motion.div>
      </div>
    </motion.div>
  );
});

// ============================================
// Template Selector
// ============================================

interface TemplateSelectorProps {
  templates: LLMTemplate[];
  onSelect: (template: LLMTemplate) => void;
}

function TemplateSelector({ templates, onSelect }: TemplateSelectorProps) {
  const { language } = useAppStore();
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  const filteredTemplates = selectedCategory
    ? templates.filter((t) => t.category === selectedCategory)
    : templates;

  return (
    <div className="space-y-4">
      {/* Category Tabs */}
      <div className="flex items-center gap-2 flex-wrap">
        <motion.button
          onClick={() => setSelectedCategory(null)}
          className={`
            px-3 py-1.5 text-sm rounded-lg transition-colors
            ${!selectedCategory ? "bg-grid-isdp/15 text-grid-isdp border border-grid-isdp/30" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel border border-transparent"}
          `}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
        >
          {language === "zh" ? "全部" : "All"}
        </motion.button>
        {Object.entries(templateCategories).map(([key, config]) => {
          const Icon = config.icon;
          return (
            <motion.button
              key={key}
              onClick={() => setSelectedCategory(key)}
              className={`
                flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg transition-colors border
                ${selectedCategory === key ? `${config.bgColor} ${config.color} border-current/30` : "text-grid-muted hover:text-grid-text hover:bg-grid-panel border-transparent"}
              `}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              <Icon className="w-3.5 h-3.5" />
              {language === "zh" ? config.labelZh : config.label}
            </motion.button>
          );
        })}
      </div>

      {/* Template Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {filteredTemplates.map((template, index) => {
          const category = templateCategories[template.category as keyof typeof templateCategories];
          const Icon = category?.icon || MessageSquare;

          return (
            <motion.button
              key={template.name}
              onClick={() => onSelect(template)}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              className="text-left p-4 rounded-xl transition-all group"
              style={{
                background: "linear-gradient(145deg, rgba(20, 28, 44, 0.8) 0%, rgba(14, 20, 32, 0.7) 100%)",
                border: "1px solid rgba(48, 68, 100, 0.5)",
              }}
              whileHover={{
                borderColor: "rgba(167, 139, 250, 0.4)",
                boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3), 0 0 20px rgba(167, 139, 250, 0.1)",
                y: -2,
              }}
            >
              <div className="flex items-start gap-3">
                <div className={`p-2 rounded-lg ${category?.bgColor || "bg-grid-panel"}`}>
                  <Icon className={`w-4 h-4 ${category?.color || "text-grid-muted"}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-medium text-grid-text group-hover:text-grid-isdp transition-colors">
                    {template.name.replace(/_/g, " ")}
                  </h4>
                  <p className="text-xs text-grid-muted mt-1 truncate">{template.description}</p>
                  <div className="flex items-center gap-1 mt-2">
                    {template.variables.slice(0, 3).map((v) => (
                      <span key={v} className="px-1.5 py-0.5 text-2xs bg-grid-bg/50 rounded text-grid-dim border border-grid-border/30">
                        {v}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}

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

function ProviderSelector({
  selectedProvider,
  selectedModel,
  availableProviders,
  onProviderChange,
  onModelChange,
  isLoading,
}: ProviderSelectorProps) {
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

// ============================================
// Chat Settings Component
// ============================================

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

function ChatSettings({
  systemPrompt,
  temperature,
  maxTokens,
  onSystemPromptChange,
  onTemperatureChange,
  onMaxTokensChange,
  isOpen,
  onToggle,
}: ChatSettingsProps) {
  const { language } = useAppStore();

  if (!isOpen) return null;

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
            {[
              { label: language === "zh" ? "调度助手" : "Dispatcher", prompt: language === "zh" ? "你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。" : "You are a Grid AutoPilot dispatcher assistant, helping operators analyze and handle grid-related issues." },
              { label: language === "zh" ? "故障诊断" : "Diagnosis", prompt: language === "zh" ? "你是电力系统故障诊断专家，根据告警信息分析故障原因并提供处置建议。" : "You are a power system fault diagnosis expert, analyzing fault causes based on alarm information and providing handling suggestions." },
              { label: language === "zh" ? "代码助手" : "Coder", prompt: language === "zh" ? "你是一个专业的编程助手，擅长Python、TypeScript等语言。" : "You are a professional coding assistant, proficient in Python, TypeScript, and other languages." },
            ].map((preset) => (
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

// ============================================
// LLM Assistant Page
// ============================================

// Storage key for conversation persistence
const LLM_STORAGE_KEY = "grid-llm-assistant-state";

// Local storage interface for sessions (before backend is ready)
interface LocalSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  createdAt: string;
  updatedAt: string;
}

interface PersistedState {
  sessions: LocalSession[];
  currentSessionId: string | null;
  provider: LLMProvider;
  model: string;
  systemPrompt?: string;
  temperature?: number;
  maxTokens?: number;
}

// Load persisted state from localStorage
function loadPersistedState(): PersistedState | null {
  try {
    const stored = localStorage.getItem(LLM_STORAGE_KEY);
    if (stored) {
      const parsed = JSON.parse(stored);
      // Handle legacy format (just messages array)
      if (Array.isArray(parsed.messages) && !parsed.sessions) {
        return {
          sessions: [{
            id: "default",
            title: "默认对话",
            messages: parsed.messages,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString(),
          }],
          currentSessionId: "default",
          provider: parsed.provider || "ollama",
          model: parsed.model || "deepseek-r1:latest",
        };
      }
      return parsed;
    }
  } catch {
    // Ignore parsing errors
  }
  return null;
}

// Save state to localStorage
function saveState(state: PersistedState) {
  try {
    localStorage.setItem(LLM_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage errors
  }
}

// Generate a unique session ID
function generateSessionId(): string {
  return `session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

// Generate session title from first user message
function generateSessionTitle(messages: ChatMessage[]): string {
  const firstUserMsg = messages.find(m => m.role === "user");
  if (firstUserMsg) {
    const content = firstUserMsg.content.trim();
    return content.length > 30 ? content.substring(0, 30) + "..." : content;
  }
  return `对话 ${new Date().toLocaleDateString("zh-CN")}`;
}

// ============================================
// Chat Session Sidebar Component
// ============================================

interface SessionSidebarProps {
  sessions: LocalSession[];
  currentSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewSession: () => void;
  onDeleteSession: (sessionId: string) => void;
  isOpen: boolean;
  onToggle: () => void;
}

function SessionSidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  isOpen,
  onToggle,
}: SessionSidebarProps) {
  const { language } = useAppStore();
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  // Memoized sorted sessions
  const sortedSessions = useMemo(
    () => [...sessions].sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()),
    [sessions]
  );

  if (!isOpen) {
    return (
      <motion.button
        onClick={onToggle}
        className="flex-shrink-0 p-2 rounded-lg transition-colors"
        style={{
          background: "rgba(20, 28, 44, 0.8)",
          border: "1px solid rgba(48, 68, 100, 0.5)",
        }}
        whileHover={{
          borderColor: "rgba(167, 139, 250, 0.4)",
          boxShadow: "0 0 20px rgba(167, 139, 250, 0.1)",
        }}
        title={language === "zh" ? "显示历史记录" : "Show history"}
      >
        <History className="w-5 h-5 text-grid-muted" />
      </motion.button>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className="w-64 flex-shrink-0 flex flex-col overflow-hidden rounded-2xl"
      style={{
        background: "linear-gradient(145deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)",
        backdropFilter: "blur(20px)",
        border: "1px solid rgba(48, 68, 100, 0.5)",
        boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3)",
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-grid-border/50">
        <div className="flex items-center gap-2">
          <History className="w-4 h-4 text-grid-isdp" />
          <span className="text-sm font-medium text-grid-text">
            {language === "zh" ? "对话历史" : "Chat History"}
          </span>
        </div>
        <motion.button
          onClick={onToggle}
          className="p-1 rounded text-grid-muted hover:text-grid-text transition-colors"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
        >
          <ChevronDown className="w-4 h-4 -rotate-90" />
        </motion.button>
      </div>

      {/* New Session Button */}
      <div className="p-2 border-b border-grid-border/50">
        <motion.button
          onClick={onNewSession}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg transition-colors"
          style={{
            background: "rgba(167, 139, 250, 0.1)",
            border: "1px solid rgba(167, 139, 250, 0.3)",
          }}
          whileHover={{
            background: "rgba(167, 139, 250, 0.2)",
            boxShadow: "0 0 20px rgba(167, 139, 250, 0.15)",
          }}
        >
          <Plus className="w-4 h-4 text-grid-isdp" />
          <span className="text-sm text-grid-isdp">{language === "zh" ? "新建对话" : "New Chat"}</span>
        </motion.button>
      </div>

      {/* Session List */}
      <div className="flex-1 overflow-y-auto">
        {sortedSessions.length === 0 ? (
          <div className="p-4 text-center text-sm text-grid-muted">
            {language === "zh" ? "暂无对话记录" : "No chat history"}
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {sortedSessions.map((session) => {
              const isActive = session.id === currentSessionId;
              const isDeleting = deleteConfirm === session.id;

              return (
                <motion.div
                  key={session.id}
                  className="group relative flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors"
                  style={{
                    background: isActive ? "rgba(167, 139, 250, 0.15)" : "transparent",
                    borderLeft: isActive ? "2px solid rgb(167, 139, 250)" : "2px solid transparent",
                  }}
                  onClick={() => !isDeleting && onSelectSession(session.id)}
                  whileHover={{
                    background: isActive ? "rgba(167, 139, 250, 0.2)" : "rgba(32, 45, 68, 0.5)",
                  }}
                >
                  <MessageSquare className={`w-4 h-4 flex-shrink-0 ${isActive ? "text-grid-isdp" : "text-grid-muted"}`} />
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm truncate ${isActive ? "text-grid-isdp" : "text-grid-text"}`}>{session.title}</p>
                    <p className="text-2xs text-grid-muted">
                      {new Date(session.updatedAt).toLocaleDateString(language === "zh" ? "zh-CN" : "en-US")}
                    </p>
                  </div>

                  {/* Delete button */}
                  {isDeleting ? (
                    <div className="flex items-center gap-1">
                      <motion.button
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteSession(session.id);
                          setDeleteConfirm(null);
                        }}
                        className="p-1 rounded bg-grid-error/20 text-grid-error hover:bg-grid-error/30"
                        whileTap={{ scale: 0.9 }}
                        title={language === "zh" ? "确认删除" : "Confirm delete"}
                      >
                        <Check className="w-3 h-3" />
                      </motion.button>
                      <motion.button
                        onClick={(e) => {
                          e.stopPropagation();
                          setDeleteConfirm(null);
                        }}
                        className="p-1 rounded bg-grid-panel text-grid-muted hover:bg-grid-bg"
                        whileTap={{ scale: 0.9 }}
                        title={language === "zh" ? "取消" : "Cancel"}
                      >
                        <ChevronDown className="w-3 h-3 rotate-90" />
                      </motion.button>
                    </div>
                  ) : (
                    <motion.button
                      onClick={(e) => {
                        e.stopPropagation();
                        setDeleteConfirm(session.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded text-grid-muted hover:text-grid-error transition-all"
                      whileTap={{ scale: 0.9 }}
                      title={language === "zh" ? "删除" : "Delete"}
                    >
                      <Trash2 className="w-3 h-3" />
                    </motion.button>
                  )}
                </motion.div>
              );
            })}
          </div>
        )}
      </div>

      {/* Footer with session count */}
      <div className="p-2 border-t border-grid-border/50 text-center">
        <span className="text-2xs text-grid-muted">
          {language === "zh" ? `共 ${sessions.length} 个对话` : `${sessions.length} conversations`}
        </span>
      </div>
    </motion.div>
  );
}

export function LLMAssistant() {
  const { language } = useAppStore();

  // Use centralized LLM config store for provider/model management
  const {
    activeProvider: selectedProvider,
    activeModel: selectedModel,
    availableProviders: storeProviders,
    defaultSettings,
    setActiveProvider: setSelectedProvider,
    setActiveModel: setSelectedModel,
    fetchProviders,
  } = useLLMConfigStore();

  // Load persisted state on mount (for session data only)
  const persistedState = loadPersistedState();

  // Create default welcome message
  const createWelcomeMessage = (): ChatMessage => ({
    role: "assistant",
    content: language === "zh"
      ? "您好！我是 Grid AutoPilot AI 助手。我可以帮助您进行故障诊断、调度计划编排、票据生成等工作。请问有什么可以帮助您的？"
      : "Hello! I'm the Grid AutoPilot AI assistant. I can help you with fault diagnosis, scheduling plans, ticket generation, and more. How can I assist you today?",
    timestamp: new Date().toISOString(),
  });

  // Create default session
  const createDefaultSession = (): LocalSession => ({
    id: generateSessionId(),
    title: language === "zh" ? "新对话" : "New Chat",
    messages: [createWelcomeMessage()],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  });

  // Session state
  const [sessions, setSessions] = useState<LocalSession[]>(
    persistedState?.sessions || [createDefaultSession()]
  );
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(
    persistedState?.currentSessionId || sessions[0]?.id || null
  );
  const [showSidebar, setShowSidebar] = useState(true);

  // Map store providers to the expected format for ProviderSelector
  const availableProviders: LLMProviderInfo[] = storeProviders.length > 0
    ? storeProviders.map(p => ({
        id: p.id,
        name: p.display.name,
        description: p.display.description,
        models: p.models.map(m => ({ id: m.id, name: m.name, contextLength: m.contextLength })),
        isConfigured: p.status.isConfigured,
      }))
    : [
        // Default providers before API loads
        { id: "ollama" as LLMProvider, name: "Ollama", description: "Local LLM server", models: [
          { id: "deepseek-r1:latest", name: "DeepSeek R1 7B" },
          { id: "deepseek-r1:1.5b", name: "DeepSeek R1 1.5B" },
          { id: "phi4:latest", name: "Phi-4 14B" },
        ], isConfigured: true },
        { id: "openrouter" as LLMProvider, name: "OpenRouter", description: "100+ models via unified API", models: [], isConfigured: false },
      ];

  // Get current session's messages
  const currentSession = sessions.find(s => s.id === currentSessionId);
  const messages = currentSession?.messages || [createWelcomeMessage()];

  // Update messages in current session
  const setMessages = useCallback((updater: ChatMessage[] | ((prev: ChatMessage[]) => ChatMessage[])) => {
    setSessions(prevSessions => {
      return prevSessions.map(session => {
        if (session.id === currentSessionId) {
          const newMessages = typeof updater === "function"
            ? updater(session.messages)
            : updater;

          // Update title based on first user message if title is default
          let newTitle = session.title;
          if (session.title === "新对话" || session.title === "New Chat") {
            newTitle = generateSessionTitle(newMessages);
          }

          return {
            ...session,
            messages: newMessages,
            title: newTitle,
            updatedAt: new Date().toISOString(),
          };
        }
        return session;
      });
    });
  }, [currentSessionId]);

  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [showTemplates, setShowTemplates] = useState(false);
  const [templates, setTemplates] = useState<LLMTemplate[]>(mockTemplates);
  const [lastUserMessage, setLastUserMessage] = useState<string | null>(null);

  // Token usage tracking for the session
  const [sessionUsage, setSessionUsage] = useState<{
    totalPromptTokens: number;
    totalCompletionTokens: number;
    totalTokens: number;
  }>({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
  const [lastMessageUsage, setLastMessageUsage] = useState<{
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  } | null>(null);

  // Chat settings state - use store defaults, with local overrides
  const [showSettings, setShowSettings] = useState(false);
  const [systemPrompt, setSystemPrompt] = useState(
    persistedState?.systemPrompt || defaultSettings.systemPrompt || (language === "zh"
      ? "你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
      : "You are a Grid AutoPilot dispatcher assistant, helping operators analyze and handle grid-related issues.")
  );
  const [temperature, setTemperature] = useState(persistedState?.temperature ?? defaultSettings.temperature ?? 0.7);
  const [maxTokens, setMaxTokens] = useState(persistedState?.maxTokens ?? defaultSettings.maxTokens ?? 4096);

  // Debounced persist state (300ms delay to reduce localStorage writes)
  const debouncedSaveState = useDebouncedCallback(
    (state: PersistedState) => saveState(state),
    300
  );

  // Persist session state when it changes
  // Note: Provider/model selection is now managed by the LLM config store with its own persistence
  useEffect(() => {
    debouncedSaveState({
      sessions,
      currentSessionId,
      provider: selectedProvider, // Still save for backwards compatibility
      model: selectedModel,
      systemPrompt,
      temperature,
      maxTokens,
    });
  }, [sessions, currentSessionId, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens, debouncedSaveState]);

  // Session management handlers
  const handleNewSession = useCallback(() => {
    const newSession = createDefaultSession();
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setLastUserMessage(null);
    // Reset usage tracking for new session
    setSessionUsage({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
    setLastMessageUsage(null);
  }, [language]);

  const handleSelectSession = useCallback((sessionId: string) => {
    setCurrentSessionId(sessionId);
    setLastUserMessage(null);
    // Reset usage tracking when switching sessions
    setSessionUsage({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
    setLastMessageUsage(null);
  }, []);

  const handleDeleteSession = useCallback((sessionId: string) => {
    setSessions(prev => {
      const filtered = prev.filter(s => s.id !== sessionId);
      // If deleting current session, switch to another one
      if (sessionId === currentSessionId) {
        if (filtered.length === 0) {
          // Create new session if deleting the last one
          const newSession = createDefaultSession();
          setCurrentSessionId(newSession.id);
          return [newSession];
        }
        setCurrentSessionId(filtered[0].id);
      }
      return filtered;
    });
  }, [currentSessionId, language]);

  // Export dropdown state (declared before refs for useClickOutside)
  const [showExportMenu, setShowExportMenu] = useState(false);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [showSearch, setShowSearch] = useState(false);

  // Filter messages based on search query
  const filteredMessages = searchQuery.trim()
    ? messages.filter(m =>
        m.content.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : messages;

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const settingsRef = useRef<HTMLDivElement>(null);
  const exportRef = useRef<HTMLDivElement>(null);

  // Click outside handlers for dropdowns
  useClickOutside(settingsRef, () => setShowSettings(false), showSettings);
  useClickOutside(exportRef, () => setShowExportMenu(false), showExportMenu);

  // Auto scroll to bottom on new messages or streaming
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Fetch templates on mount
  useEffect(() => {
    const fetchTemplates = async () => {
      try {
        const templates = await llmApi.listTemplates();
        setTemplates(templates);
      } catch {
        // Use mock templates
      }
    };
    fetchTemplates();
  }, []);

  // Ollama status state
  const [ollamaStatus, setOllamaStatus] = useState<"online" | "offline" | "checking">("checking");

  // Check Ollama status periodically when Ollama is selected
  useEffect(() => {
    if (selectedProvider !== "ollama") {
      setOllamaStatus("online"); // Assume online for other providers
      return;
    }

    const checkStatus = async () => {
      try {
        const status = await llmApi.ollamaStatus();
        setOllamaStatus(status.status === "online" ? "online" : "offline");
      } catch {
        setOllamaStatus("offline");
      }
    };

    checkStatus();
    const interval = setInterval(checkStatus, 30000); // Check every 30s
    return () => clearInterval(interval);
  }, [selectedProvider]);

  // Fetch available providers on mount using the centralized store
  useEffect(() => {
    // Use the store's fetchProviders to populate provider list
    fetchProviders().catch(() => {
      // Silently fail - use default providers from store
    });
  }, [fetchProviders]);

  // Send message with streaming
  const handleSend = useCallback(async (retryMessage?: string) => {
    const messageContent = retryMessage || input.trim();
    if (!messageContent || isLoading) return;

    const userMessage: ChatMessage = {
      role: "user",
      content: messageContent,
      timestamp: new Date().toISOString(),
    };

    // Track last user message for retry
    setLastUserMessage(messageContent);

    // If retrying, remove the last error message first
    if (retryMessage) {
      setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg?.role === "assistant" && lastMsg.content.includes("error") || lastMsg?.content.includes("错误")) {
          return prev.slice(0, -1);
        }
        return prev;
      });
    }

    setMessages((prev) => [...prev, userMessage]);
    if (!retryMessage) setInput("");
    setIsLoading(true);
    setStreamingContent("");

    // Build messages for API - exclude timestamp for API compatibility
    const currentMessages = retryMessage
      ? messages.filter((m, i) => i < messages.length - 1 || m.role !== "assistant")
      : messages;

    // Add system prompt at the beginning if set
    const apiMessages: Array<{ role: string; content: string }> = [];
    if (systemPrompt.trim()) {
      apiMessages.push({ role: "system", content: systemPrompt.trim() });
    }
    apiMessages.push(
      ...currentMessages.map(({ role, content }) => ({ role, content })),
      { role: userMessage.role, content: userMessage.content }
    );

    try {
      await llmApi.chatStream(
        {
          messages: apiMessages,
          provider: selectedProvider,
          model: selectedModel,
          temperature,
          max_tokens: maxTokens,
        },
        // onChunk - called for each streaming token
        (chunk) => {
          setStreamingContent((prev) => prev + chunk);
        },
        // onComplete - called when streaming finishes
        (usage) => {
          // Track usage if available
          if (usage) {
            setLastMessageUsage(usage);
            setSessionUsage((prev) => ({
              totalPromptTokens: prev.totalPromptTokens + usage.promptTokens,
              totalCompletionTokens: prev.totalCompletionTokens + usage.completionTokens,
              totalTokens: prev.totalTokens + usage.totalTokens,
            }));
          } else {
            setLastMessageUsage(null);
          }

          setStreamingContent((prev) => {
            const finalContent = prev.trim();
            if (finalContent) {
              setMessages((msgs) => [
                ...msgs,
                {
                  role: "assistant",
                  content: finalContent,
                  timestamp: new Date().toISOString(),
                  usage: usage,
                },
              ]);
            }
            return "";
          });
          setIsLoading(false);
        },
        // onError - called on error
        (error) => {
          console.error("Chat streaming error:", error);
          setStreamingContent("");
          setMessages((prev) => [
            ...prev,
            {
              role: "assistant",
              content: language === "zh"
                ? `抱歉，处理您的请求时出现错误：${error.message}。请稍后再试。`
                : `Sorry, an error occurred: ${error.message}. Please try again later.`,
              timestamp: new Date().toISOString(),
            },
          ]);
          setIsLoading(false);
        }
      );
    } catch (error) {
      // Fallback for non-streaming or connection errors
      console.error("Chat error:", error);
      setStreamingContent("");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: language === "zh"
            ? "抱歉，无法连接到 AI 服务。请检查网络连接或稍后再试。"
            : "Sorry, unable to connect to AI service. Please check your network connection or try again later.",
          timestamp: new Date().toISOString(),
        },
      ]);
      setIsLoading(false);
    }
  }, [input, isLoading, messages, language, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens]);

  // Keyboard shortcuts (must be after handleSend/handleNewSession definitions)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't trigger shortcuts when typing in input fields
      const target = e.target as HTMLElement;
      const isInputFocused = target.tagName === "INPUT" || target.tagName === "TEXTAREA";

      // Cmd/Ctrl + Enter: Send message (when in textarea)
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter" && isInputFocused) {
        e.preventDefault();
        handleSend();
        return;
      }

      // Skip other shortcuts if input is focused
      if (isInputFocused) return;

      // Cmd/Ctrl + N: New session
      if ((e.metaKey || e.ctrlKey) && e.key === "n") {
        e.preventDefault();
        handleNewSession();
        return;
      }

      // Cmd/Ctrl + K: Focus input
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        inputRef.current?.focus();
        return;
      }

      // Cmd/Ctrl + Shift + S: Toggle settings
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === "s") {
        e.preventDefault();
        setShowSettings((prev) => !prev);
        return;
      }

      // Cmd/Ctrl + Shift + E: Export menu
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === "e") {
        e.preventDefault();
        setShowExportMenu((prev) => !prev);
        return;
      }

      // Cmd/Ctrl + F: Toggle search
      if ((e.metaKey || e.ctrlKey) && e.key === "f") {
        e.preventDefault();
        setShowSearch((prev) => !prev);
        return;
      }

      // Escape: Close all dropdowns
      if (e.key === "Escape") {
        setShowSettings(false);
        setShowExportMenu(false);
        setShowTemplates(false);
        setShowSearch(false);
        setSearchQuery("");
        return;
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleSend, handleNewSession]);

  // Handle template selection
  const handleTemplateSelect = useCallback((template: LLMTemplate) => {
    setInput(template.template);
    setShowTemplates(false);
    inputRef.current?.focus();
  }, []);

  // Copy to clipboard
  const handleCopy = useCallback((content: string) => {
    navigator.clipboard.writeText(content);
  }, []);

  // Clear chat - reset current session
  const handleClear = useCallback(() => {
    setSessions(prev => prev.map(session => {
      if (session.id === currentSessionId) {
        return {
          ...session,
          messages: [{
            role: "assistant" as const,
            content: language === "zh"
              ? "聊天已清空。有什么可以帮助您的？"
              : "Chat cleared. How can I help you?",
            timestamp: new Date().toISOString(),
          }],
          title: language === "zh" ? "新对话" : "New Chat",
          updatedAt: new Date().toISOString(),
        };
      }
      return session;
    }));
    setLastUserMessage(null);
  }, [language, currentSessionId]);

  // Retry last message
  const handleRetry = useCallback(() => {
    if (lastUserMessage && !isLoading) {
      handleSend(lastUserMessage);
    }
  }, [lastUserMessage, isLoading, handleSend]);

  // Export chat to different formats
  const handleExport = useCallback((format: "json" | "md" | "txt") => {
    if (!currentSession) return;

    const sessionTitle = currentSession.title || "chat";
    const timestamp = new Date().toISOString().split("T")[0];
    let content: string;
    let mimeType: string;
    let extension: string;

    switch (format) {
      case "json":
        content = JSON.stringify({
          title: currentSession.title,
          createdAt: currentSession.createdAt,
          updatedAt: currentSession.updatedAt,
          provider: selectedProvider,
          model: selectedModel,
          systemPrompt,
          messages: messages.filter(m => m.role !== "system"),
        }, null, 2);
        mimeType = "application/json";
        extension = "json";
        break;

      case "md":
        content = `# ${currentSession.title}\n\n`;
        content += `> **日期**: ${new Date(currentSession.createdAt).toLocaleString()}\n`;
        content += `> **模型**: ${selectedProvider} / ${selectedModel}\n\n`;
        content += `---\n\n`;
        messages.filter(m => m.role !== "system").forEach(msg => {
          const role = msg.role === "user" ? "用户" : "AI";
          content += `### ${role}\n\n${msg.content}\n\n`;
        });
        mimeType = "text/markdown";
        extension = "md";
        break;

      case "txt":
      default:
        content = `${currentSession.title}\n`;
        content += `${"=".repeat(currentSession.title.length)}\n\n`;
        content += `日期: ${new Date(currentSession.createdAt).toLocaleString()}\n`;
        content += `模型: ${selectedProvider} / ${selectedModel}\n\n`;
        content += `---\n\n`;
        messages.filter(m => m.role !== "system").forEach(msg => {
          const role = msg.role === "user" ? "[用户]" : "[AI]";
          content += `${role}\n${msg.content}\n\n`;
        });
        mimeType = "text/plain";
        extension = "txt";
        break;
    }

    // Create and download file
    const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${sessionTitle.replace(/[^a-zA-Z0-9\u4e00-\u9fa5]/g, "_")}_${timestamp}.${extension}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }, [currentSession, messages, selectedProvider, selectedModel, systemPrompt]);

  // Handle key press
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="relative flex h-[calc(100vh-180px)] gap-4">
      {/* Background Effects - ISDP Purple Theme */}
      <AnimatedGrid
        className="!fixed"
        opacity={0.02}
        color="rgba(167, 139, 250, VAR)"
        animate={true}
      />

      {/* Gradient Overlay */}
      <div
        className="fixed inset-0 pointer-events-none"
        style={{
          background: "radial-gradient(ellipse 80% 50% at 50% -10%, rgba(167, 139, 250, 0.08), transparent 60%)",
        }}
      />

      {/* Session Sidebar */}
      <AnimatePresence mode="wait">
        <SessionSidebar
          sessions={sessions}
          currentSessionId={currentSessionId}
          onSelectSession={handleSelectSession}
          onNewSession={handleNewSession}
          onDeleteSession={handleDeleteSession}
          isOpen={showSidebar}
          onToggle={() => setShowSidebar(!showSidebar)}
        />
      </AnimatePresence>

      {/* Main Chat Area */}
      <motion.div
        className="relative flex-1 flex flex-col overflow-hidden rounded-2xl"
        style={{
          background: "linear-gradient(145deg, rgba(14, 20, 32, 0.92) 0%, rgba(10, 14, 24, 0.88) 100%)",
          backdropFilter: "blur(20px)",
          border: "1px solid rgba(48, 68, 100, 0.5)",
          boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.02)",
        }}
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
      >
        {/* Top edge glow */}
        <div
          className="absolute top-0 left-10 right-10 h-px"
          style={{
            background: "linear-gradient(90deg, transparent, rgba(167, 139, 250, 0.3), transparent)",
          }}
        />

        {/* Chat Header */}
        <div className="relative flex items-center justify-between p-4 border-b border-grid-border/50">
          <div className="flex items-center gap-3">
            <div
              className="p-2.5 rounded-xl relative"
              style={{
                background: "linear-gradient(135deg, rgba(167, 139, 250, 0.2) 0%, rgba(167, 139, 250, 0.1) 100%)",
                boxShadow: "0 0 20px rgba(167, 139, 250, 0.2)",
              }}
            >
              <Brain className="w-5 h-5 text-grid-isdp" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-medium text-grid-text font-display">
                  {language === "zh" ? "AI 调度助手" : "AI Scheduling Assistant"}
                </h2>
                {/* Ollama Status Indicator */}
                {selectedProvider === "ollama" && (
                  <motion.span
                    className={`
                      inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-2xs
                      ${ollamaStatus === "online" ? "bg-grid-success/20 text-grid-success border border-grid-success/30" :
                        ollamaStatus === "offline" ? "bg-grid-error/20 text-grid-error border border-grid-error/30" :
                        "bg-grid-muted/20 text-grid-muted border border-grid-muted/30"}
                    `}
                    title={ollamaStatus === "online" ? "Ollama server online" : ollamaStatus === "offline" ? "Ollama server offline" : "Checking..."}
                    animate={ollamaStatus === "checking" ? { opacity: [0.5, 1, 0.5] } : {}}
                    transition={{ duration: 1, repeat: Infinity }}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${
                      ollamaStatus === "online" ? "bg-grid-success" :
                      ollamaStatus === "offline" ? "bg-grid-error" :
                      "bg-grid-muted"
                    }`} />
                    {ollamaStatus === "checking" ? "..." : ollamaStatus}
                  </motion.span>
                )}
              </div>
              <p className="text-xs text-grid-muted">
                {language === "zh" ? "多供应商 LLM 支持" : "Multi-provider LLM Support"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Search Toggle */}
            <motion.button
              onClick={() => setShowSearch(!showSearch)}
              className="p-2 rounded-lg transition-colors"
              style={{
                background: showSearch ? "rgba(167, 139, 250, 0.15)" : "transparent",
                border: showSearch ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent",
              }}
              whileHover={{
                background: "rgba(167, 139, 250, 0.1)",
              }}
              title={language === "zh" ? "搜索消息" : "Search messages"}
            >
              <Search className={`w-4 h-4 ${showSearch ? "text-grid-isdp" : "text-grid-muted"}`} />
            </motion.button>

            {/* Provider Selector */}
            <ProviderSelector
              selectedProvider={selectedProvider}
              selectedModel={selectedModel}
              availableProviders={availableProviders}
              onProviderChange={setSelectedProvider}
              onModelChange={setSelectedModel}
              isLoading={isLoading}
            />

            {/* Settings Button */}
            <div className="relative" ref={settingsRef}>
              <motion.button
                onClick={() => setShowSettings(!showSettings)}
                className="p-2 rounded-lg transition-colors"
                style={{
                  background: showSettings ? "rgba(167, 139, 250, 0.15)" : "transparent",
                  border: showSettings ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent",
                }}
                whileHover={{
                  background: "rgba(167, 139, 250, 0.1)",
                }}
                title={language === "zh" ? "聊天设置" : "Chat Settings"}
              >
                <Settings className={`w-4 h-4 ${showSettings ? "text-grid-isdp" : "text-grid-muted"}`} />
              </motion.button>
              <AnimatePresence>
                {showSettings && (
                  <ChatSettings
                    systemPrompt={systemPrompt}
                    temperature={temperature}
                    maxTokens={maxTokens}
                    onSystemPromptChange={setSystemPrompt}
                    onTemperatureChange={setTemperature}
                    onMaxTokensChange={setMaxTokens}
                    isOpen={showSettings}
                    onToggle={() => setShowSettings(false)}
                  />
                )}
              </AnimatePresence>
            </div>

            <motion.button
              onClick={() => setShowTemplates(!showTemplates)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors"
              style={{
                background: showTemplates ? "rgba(167, 139, 250, 0.15)" : "transparent",
                border: showTemplates ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent",
              }}
              whileHover={{
                background: "rgba(167, 139, 250, 0.1)",
              }}
            >
              <FileText className={`w-4 h-4 ${showTemplates ? "text-grid-isdp" : "text-grid-muted"}`} />
              <span className={showTemplates ? "text-grid-isdp" : "text-grid-muted"}>
                {language === "zh" ? "模板" : "Templates"}
              </span>
            </motion.button>

            {/* Export Dropdown */}
            <div className="relative" ref={exportRef}>
              <motion.button
                onClick={() => setShowExportMenu(!showExportMenu)}
                className="p-2 rounded-lg transition-colors"
                style={{
                  background: showExportMenu ? "rgba(167, 139, 250, 0.15)" : "transparent",
                  border: showExportMenu ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent",
                }}
                whileHover={{
                  background: "rgba(167, 139, 250, 0.1)",
                }}
                title={language === "zh" ? "导出对话" : "Export chat"}
              >
                <Download className={`w-4 h-4 ${showExportMenu ? "text-grid-isdp" : "text-grid-muted"}`} />
              </motion.button>
              <AnimatePresence>
                {showExportMenu && (
                  <motion.div
                    initial={{ opacity: 0, y: -10, scale: 0.95 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -10, scale: 0.95 }}
                    className="absolute top-full right-0 mt-2 rounded-xl shadow-lg z-50 overflow-hidden"
                    style={{
                      background: "linear-gradient(145deg, rgba(20, 28, 44, 0.98) 0%, rgba(14, 20, 32, 0.95) 100%)",
                      backdropFilter: "blur(20px)",
                      border: "1px solid rgba(48, 68, 100, 0.6)",
                    }}
                  >
                    <div className="p-1">
                      {[
                        { format: "json" as const, label: "JSON", desc: language === "zh" ? "完整数据" : "Full data" },
                        { format: "md" as const, label: "Markdown", desc: language === "zh" ? "格式化文档" : "Formatted" },
                        { format: "txt" as const, label: "Text", desc: language === "zh" ? "纯文本" : "Plain text" },
                      ].map((option) => (
                        <motion.button
                          key={option.format}
                          onClick={() => {
                            handleExport(option.format);
                            setShowExportMenu(false);
                          }}
                          className="w-full flex items-center gap-3 px-3 py-2 text-left rounded transition-colors"
                          whileHover={{
                            background: "rgba(167, 139, 250, 0.1)",
                          }}
                        >
                          <span className="text-sm text-grid-text">{option.label}</span>
                          <span className="text-2xs text-grid-muted">{option.desc}</span>
                        </motion.button>
                      ))}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            <motion.button
              onClick={handleClear}
              className="p-2 rounded-lg text-grid-muted hover:text-grid-error transition-colors"
              whileHover={{
                background: "rgba(255, 55, 90, 0.1)",
              }}
              title={language === "zh" ? "清空聊天" : "Clear chat"}
            >
              <Trash2 className="w-4 h-4" />
            </motion.button>
          </div>
        </div>

        {/* Search Bar */}
        <AnimatePresence>
          {showSearch && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="px-4 py-2 border-b border-grid-border/50 overflow-hidden"
            >
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={language === "zh" ? "搜索消息内容..." : "Search messages..."}
                  className="w-full pl-10 pr-4 py-2 rounded-lg text-sm text-grid-text placeholder-grid-muted focus:outline-none transition-all"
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
                  autoFocus
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery("")}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-grid-muted hover:text-grid-text"
                  >
                    x
                  </button>
                )}
              </div>
              {searchQuery && (
                <p className="text-2xs text-grid-muted mt-1.5">
                  {language === "zh"
                    ? `找到 ${filteredMessages.filter(m => m.role !== "system").length} 条匹配消息`
                    : `Found ${filteredMessages.filter(m => m.role !== "system").length} matching messages`}
                </p>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-6">
          <AnimatePresence mode="popLayout">
            {filteredMessages.filter((m) => m.role !== "system").map((message, index) => (
              <Message
                key={`${currentSessionId}-${index}`}
                message={message}
                onCopy={handleCopy}
                onRetry={message.role === "assistant" && lastUserMessage ? handleRetry : undefined}
              />
            ))}
          </AnimatePresence>

          {/* Streaming message */}
          <AnimatePresence>
            {isLoading && (
              <StreamingMessage
                content={streamingContent}
                isThinking={!streamingContent}
                language={language}
              />
            )}
          </AnimatePresence>

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area - Sci-Fi Design */}
        <div
          className="p-5 border-t border-grid-border/50"
          style={{
            background: "linear-gradient(to top, rgba(10, 14, 24, 0.8) 0%, transparent 100%)",
          }}
        >
          <div className="flex items-end gap-3">
            <div className="flex-1 relative group">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={language === "zh" ? "输入您的问题..." : "Type your message..."}
                className="w-full px-5 py-4 pr-14 rounded-2xl text-grid-text placeholder-grid-muted/70 resize-none focus:outline-none transition-all duration-300"
                style={{
                  background: "rgba(20, 28, 44, 0.8)",
                  backdropFilter: "blur(12px)",
                  border: "1px solid rgba(48, 68, 100, 0.6)",
                }}
                onFocus={(e) => {
                  e.target.style.borderColor = "rgba(167, 139, 250, 0.6)";
                  e.target.style.boxShadow = "0 0 30px rgba(167, 139, 250, 0.2), inset 0 0 20px rgba(167, 139, 250, 0.05)";
                }}
                onBlur={(e) => {
                  e.target.style.borderColor = "rgba(48, 68, 100, 0.6)";
                  e.target.style.boxShadow = "none";
                }}
                rows={2}
              />
              <motion.button
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className="absolute right-3 bottom-3 p-2.5 rounded-xl transition-all duration-200"
                style={{
                  background: input.trim() && !isLoading
                    ? "linear-gradient(135deg, rgb(167, 139, 250) 0%, rgb(139, 92, 246) 100%)"
                    : "rgba(48, 68, 100, 0.5)",
                  color: input.trim() && !isLoading ? "rgb(5, 8, 15)" : "rgb(60, 75, 100)",
                  boxShadow: input.trim() && !isLoading ? "0 0 20px rgba(167, 139, 250, 0.4)" : "none",
                }}
                whileHover={input.trim() && !isLoading ? {
                  scale: 1.05,
                  boxShadow: "0 0 30px rgba(167, 139, 250, 0.6)",
                } : {}}
                whileTap={input.trim() && !isLoading ? { scale: 0.95 } : {}}
              >
                <Send className="w-4 h-4" />
              </motion.button>
            </div>
          </div>
          <div className="flex items-center justify-between mt-3">
            <div className="flex items-center gap-4 text-2xs">
              {/* Token Usage Display */}
              {(sessionUsage.totalTokens > 0 || lastMessageUsage) && (
                <div className="flex items-center gap-2 text-grid-muted">
                  <Zap className="w-3 h-3 text-grid-isdp" />
                  {lastMessageUsage ? (
                    <span title={language === "zh" ? "本次对话" : "This message"}>
                      {lastMessageUsage.totalTokens.toLocaleString()} {language === "zh" ? "令牌" : "tokens"}
                      <span className="text-grid-dim ml-1">
                        ({lastMessageUsage.promptTokens}+ {lastMessageUsage.completionTokens}-)
                      </span>
                    </span>
                  ) : sessionUsage.totalTokens > 0 && (
                    <span title={language === "zh" ? "会话总计" : "Session total"}>
                      {sessionUsage.totalTokens.toLocaleString()} {language === "zh" ? "令牌" : "tokens"}
                    </span>
                  )}
                  {sessionUsage.totalTokens > 0 && lastMessageUsage && (
                    <span className="text-grid-dim border-l border-grid-border/50 pl-2 ml-1" title={language === "zh" ? "会话总计" : "Session total"}>
                      S {sessionUsage.totalTokens.toLocaleString()}
                    </span>
                  )}
                </div>
              )}
              <span className="text-grid-dim">
                {language === "zh"
                  ? "AI 响应仅供参考"
                  : "AI responses are for reference only"}
              </span>
            </div>
            <div className="flex items-center gap-3 text-2xs text-grid-dim">
              <span className="flex items-center gap-1">
                <kbd
                  className="px-1.5 py-0.5 rounded text-grid-muted"
                  style={{
                    background: "rgba(32, 45, 68, 0.5)",
                    border: "1px solid rgba(48, 68, 100, 0.3)",
                  }}
                >
                  Cmd+N
                </kbd>
                {language === "zh" ? "新对话" : "New"}
              </span>
              <span className="flex items-center gap-1">
                <kbd
                  className="px-1.5 py-0.5 rounded text-grid-muted"
                  style={{
                    background: "rgba(32, 45, 68, 0.5)",
                    border: "1px solid rgba(48, 68, 100, 0.3)",
                  }}
                >
                  Cmd+K
                </kbd>
                {language === "zh" ? "输入" : "Focus"}
              </span>
              <span className="flex items-center gap-1">
                <kbd
                  className="px-1.5 py-0.5 rounded text-grid-muted"
                  style={{
                    background: "rgba(32, 45, 68, 0.5)",
                    border: "1px solid rgba(48, 68, 100, 0.3)",
                  }}
                >
                  Esc
                </kbd>
                {language === "zh" ? "关闭" : "Close"}
              </span>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Template Panel */}
      <AnimatePresence>
        {showTemplates && (
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 20 }}
            className="w-96 p-4 overflow-y-auto rounded-2xl"
            style={{
              background: "linear-gradient(145deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)",
              backdropFilter: "blur(20px)",
              border: "1px solid rgba(48, 68, 100, 0.5)",
              boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3)",
            }}
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-medium text-grid-text font-display">
                {language === "zh" ? "提示词模板" : "Prompt Templates"}
              </h3>
              <motion.button
                onClick={() => setShowTemplates(false)}
                className="p-1 rounded text-grid-muted hover:text-grid-text"
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
              >
                <ChevronDown className="w-4 h-4 rotate-90" />
              </motion.button>
            </div>
            <TemplateSelector templates={templates} onSelect={handleTemplateSelect} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default LLMAssistant;
