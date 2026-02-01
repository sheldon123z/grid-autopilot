// ============================================
// Grid AutoPilot - FCDS AI Assistant (Sci-Fi Enhanced)
// ============================================
// Electric Control Room Design System v3.0
// Platform Theme: FCDS Coral Red (#ff6b8a)
// Features: Glass morphism, animated grid, typing effects

import { useState, useRef, useEffect, useCallback, useMemo, memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useDebouncedCallback } from "use-debounce";
import {
  Bot,
  User,
  Send,
  Loader2,
  Sparkles,
  Copy,
  Check,
  RefreshCw,
  Trash2,
  Shield,
  Bell,
  Activity,
  Eye,
  Zap,
  ChevronDown,
  Plus,
  MessageSquare,
  History,
  Server,
  Cloud,
  AlertTriangle,
  Terminal,
  Cpu,
  ShieldAlert,
  Clock,
} from "lucide-react";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import { useAppStore } from "../../stores";
import { useLocale } from "../../hooks/useLocale";
import type { ChatMessage } from "../../types";
import { AnimatedGrid, DataStream } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";
import { PLATFORM_COLORS } from "../../utils/animations";

// ============================================
// Types
// ============================================

interface LocalSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  createdAt: string;
  updatedAt: string;
}

// Severity levels for fault suggestions
type SeverityLevel = "critical" | "high" | "medium" | "low";

// Storage key for FCDS assistant
const FCDS_STORAGE_KEY = "grid-fcds-assistant-state";

// Use shared FCDS colors from PLATFORM_COLORS
const FCDS_THEME = {
  primary: `rgba(${PLATFORM_COLORS.fcds.primaryRgb}, VAR)`,
  glow: PLATFORM_COLORS.fcds.glow,
  border: `rgba(${PLATFORM_COLORS.fcds.primaryRgb}, 0.3)`,
  bg: `rgba(${PLATFORM_COLORS.fcds.primaryRgb}, 0.1)`,
};

// ============================================
// Custom Hooks
// ============================================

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

// ============================================
// FCDS-specific Templates with Quick Commands
// ============================================

const fcdsTemplates = [
  {
    id: "alarm-analysis",
    label: "Alarm Analysis",
    labelZh: "告警分析",
    icon: Bell,
    prompt: "分析以下告警信息，判断故障类型和严重程度：{告警内容}",
    shortcut: "/alarm",
  },
  {
    id: "fault-diagnosis",
    label: "Fault Diagnosis",
    labelZh: "故障诊断",
    icon: Activity,
    prompt: "根据当前告警情况，诊断{设备/区域}可能的故障原因和影响范围",
    shortcut: "/diag",
  },
  {
    id: "situation-awareness",
    label: "Situation Awareness",
    labelZh: "态势感知",
    icon: Eye,
    prompt: "分析当前电网运行态势，评估{区域}的安全风险等级",
    shortcut: "/sit",
  },
  {
    id: "decision-support",
    label: "Decision Support",
    labelZh: "处置决策",
    icon: Zap,
    prompt: "针对{故障类型}故障，提供处置建议和操作步骤",
    shortcut: "/dec",
  },
];

// Quick commands for input hints
const quickCommands = [
  { cmd: "/alarm", desc: "告警分析" },
  { cmd: "/diag", desc: "故障诊断" },
  { cmd: "/sit", desc: "态势感知" },
  { cmd: "/dec", desc: "处置决策" },
  { cmd: "/help", desc: "帮助" },
];

// Provider display info
const providerDisplayInfo: Record<string, { name: string; nameZh: string; icon: typeof Server; color: string }> = {
  legacy: { name: "Local vLLM", nameZh: "本地vLLM", icon: Server, color: "text-grid-fcds" },
  vllm: { name: "vLLM", nameZh: "vLLM服务", icon: Server, color: "text-grid-fcds" },
  openai: { name: "OpenAI", nameZh: "OpenAI", icon: Cloud, color: "text-green-500" },
  anthropic: { name: "Anthropic", nameZh: "Anthropic", icon: Cloud, color: "text-orange-500" },
  ollama: { name: "Ollama", nameZh: "Ollama", icon: Server, color: "text-grid-isdp" },
  deepseek: { name: "DeepSeek", nameZh: "深度求索", icon: Cloud, color: "text-blue-400" },
  kimi: { name: "Kimi", nameZh: "月之暗面", icon: Cloud, color: "text-violet-500" },
  minimax: { name: "MiniMax", nameZh: "MiniMax", icon: Cloud, color: "text-amber-500" },
};

// ============================================
// Utility Functions
// ============================================

function processLLMResponse(content: string): { main: string; thinking?: string } {
  const thinkMatch = content.match(/<think>([\s\S]*?)<\/think>/);
  if (thinkMatch) {
    const thinking = thinkMatch[1].trim();
    const main = content.replace(/<think>[\s\S]*?<\/think>/, "").trim();
    return { main, thinking };
  }
  return { main: content };
}

function generateSessionId(): string {
  return `fcds-session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

function generateSessionTitle(messages: ChatMessage[]): string {
  const firstUserMsg = messages.find(m => m.role === "user");
  if (firstUserMsg) {
    const content = firstUserMsg.content.trim();
    return content.length > 30 ? content.substring(0, 30) + "..." : content;
  }
  return `FCDS 对话 ${new Date().toLocaleDateString("zh-CN")}`;
}

// Parse severity from content
function parseSeverity(content: string): SeverityLevel | null {
  const lowerContent = content.toLowerCase();
  if (lowerContent.includes("紧急") || lowerContent.includes("critical") || lowerContent.includes("严重故障")) {
    return "critical";
  }
  if (lowerContent.includes("重要") || lowerContent.includes("high") || lowerContent.includes("重大")) {
    return "high";
  }
  if (lowerContent.includes("一般") || lowerContent.includes("medium") || lowerContent.includes("中等")) {
    return "medium";
  }
  if (lowerContent.includes("低") || lowerContent.includes("low") || lowerContent.includes("轻微")) {
    return "low";
  }
  return null;
}

// Get severity color classes
function getSeverityClasses(severity: SeverityLevel): { bg: string; border: string; text: string; glow: string } {
  switch (severity) {
    case "critical":
      return {
        bg: "bg-grid-danger/10",
        border: "border-grid-danger/40",
        text: "text-grid-danger",
        glow: "shadow-[0_0_20px_rgba(255,55,90,0.3)]",
      };
    case "high":
      return {
        bg: "bg-orange-500/10",
        border: "border-orange-500/40",
        text: "text-orange-500",
        glow: "shadow-[0_0_15px_rgba(249,115,22,0.25)]",
      };
    case "medium":
      return {
        bg: "bg-grid-warning/10",
        border: "border-grid-warning/40",
        text: "text-grid-warning",
        glow: "shadow-[0_0_12px_rgba(255,200,0,0.2)]",
      };
    case "low":
      return {
        bg: "bg-grid-info/10",
        border: "border-grid-info/40",
        text: "text-grid-info",
        glow: "",
      };
  }
}

// ============================================
// Typing Indicator Component
// ============================================

const TypingIndicator = memo(function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5">
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="w-2 h-2 rounded-full bg-grid-fcds"
          animate={{
            y: [0, -6, 0],
            opacity: [0.4, 1, 0.4],
          }}
          transition={{
            duration: 0.6,
            repeat: Infinity,
            delay: i * 0.15,
            ease: "easeInOut",
          }}
        />
      ))}
    </div>
  );
});

// ============================================
// Code Block Component
// ============================================

interface CodeBlockProps {
  code: string;
  language?: string;
}

const CodeBlock = memo(function CodeBlock({ code, language = "plaintext" }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative my-3 rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-grid-bg/80 border-b border-grid-border/50">
        <span className="text-2xs font-mono text-grid-muted uppercase tracking-wider">{language}</span>
        <button
          onClick={handleCopy}
          className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
        </button>
      </div>
      <pre className="p-4 bg-[#0a0e18] text-grid-text text-sm font-mono overflow-x-auto">
        <code>{code}</code>
      </pre>
    </div>
  );
});

// ============================================
// Fault Suggestion Card Component
// ============================================

interface FaultSuggestionCardProps {
  title: string;
  severity: SeverityLevel;
  steps: string[];
}

const FaultSuggestionCard = memo(function FaultSuggestionCard({ title, severity, steps }: FaultSuggestionCardProps) {
  const classes = getSeverityClasses(severity);
  const { language } = useAppStore();

  const severityLabels: Record<SeverityLevel, { en: string; zh: string }> = {
    critical: { en: "CRITICAL", zh: "紧急" },
    high: { en: "HIGH", zh: "重要" },
    medium: { en: "MEDIUM", zh: "一般" },
    low: { en: "LOW", zh: "低" },
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`
        my-3 rounded-xl overflow-hidden border backdrop-blur-sm
        ${classes.bg} ${classes.border} ${classes.glow}
      `}
    >
      <div className="flex items-center justify-between px-4 py-3 border-b border-inherit">
        <div className="flex items-center gap-2">
          <ShieldAlert className={`w-4 h-4 ${classes.text}`} />
          <span className="font-medium text-grid-text">{title}</span>
        </div>
        <span className={`px-2 py-0.5 text-2xs font-bold font-mono uppercase rounded ${classes.bg} ${classes.text}`}>
          {language === "zh" ? severityLabels[severity].zh : severityLabels[severity].en}
        </span>
      </div>
      <div className="p-4 space-y-2">
        {steps.map((step, index) => (
          <div key={index} className="flex items-start gap-3">
            <span className={`flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-2xs font-bold ${classes.bg} ${classes.text}`}>
              {index + 1}
            </span>
            <span className="text-sm text-grid-text/90">{step}</span>
          </div>
        ))}
      </div>
    </motion.div>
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

  // Memoized processed content
  const processed = useMemo(
    () => (!isUser ? processLLMResponse(message.content) : { main: message.content }),
    [isUser, message.content]
  );

  // Check for code blocks in content
  const hasCodeBlock = processed.main.includes("```");

  // Parse severity for suggestion highlighting
  const severity = useMemo(() => parseSeverity(processed.main), [processed.main]);

  if (isSystem) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className={`flex gap-4 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      <motion.div
        whileHover={{ scale: 1.05 }}
        className={`
          relative flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center
          ${isUser
            ? "bg-gradient-to-br from-grid-accent/30 to-grid-accent/10 text-grid-accent border border-grid-accent/30"
            : "bg-gradient-to-br from-grid-fcds/30 to-grid-fcds/10 text-grid-fcds border border-grid-fcds/30"}
        `}
      >
        {isUser ? <User className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
        {/* AI Glow Effect */}
        {!isUser && (
          <div className="absolute inset-0 rounded-xl bg-grid-fcds/20 animate-pulse-slow" style={{ filter: "blur(8px)" }} />
        )}
      </motion.div>

      <div className={`flex-1 max-w-[80%] ${isUser ? "text-right" : ""}`}>
        {/* Thinking Toggle */}
        {processed.thinking && (
          <motion.button
            whileHover={{ scale: 1.02 }}
            onClick={() => setShowThinking(!showThinking)}
            className="flex items-center gap-1.5 text-2xs text-grid-muted hover:text-grid-fcds mb-2 transition-colors group"
          >
            <Sparkles className="w-3 h-3 group-hover:animate-pulse" />
            <span className="font-mono">
              {language === "zh" ? (showThinking ? "隐藏推理过程" : "查看推理过程") : (showThinking ? "Hide reasoning" : "Show reasoning")}
            </span>
            <ChevronDown className={`w-3 h-3 transition-transform duration-300 ${showThinking ? "rotate-180" : ""}`} />
          </motion.button>
        )}

        {/* Thinking Content */}
        <AnimatePresence>
          {processed.thinking && showThinking && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="mb-3 px-4 py-3 rounded-xl bg-grid-bg/60 border border-grid-border/50 backdrop-blur-sm overflow-hidden"
            >
              <div className="flex items-center gap-2 mb-2">
                <Cpu className="w-3.5 h-3.5 text-grid-fcds" />
                <span className="text-2xs font-mono text-grid-fcds uppercase tracking-wider">Reasoning Chain</span>
              </div>
              <p className="text-xs text-grid-muted whitespace-pre-wrap break-words leading-relaxed font-mono">
                {processed.thinking}
              </p>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Message Bubble with Glass Effect */}
        <motion.div
          whileHover={{ scale: 1.005 }}
          className={`
            relative inline-block px-5 py-4 text-sm backdrop-blur-md
            ${isUser
              ? "bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 text-grid-text rounded-2xl rounded-tr-md border border-grid-accent/25"
              : "bg-gradient-to-br from-grid-panel/90 to-grid-surface/80 text-grid-text rounded-2xl rounded-tl-md border border-grid-border/60"}
            ${severity && !isUser ? getSeverityClasses(severity).glow : ""}
          `}
        >
          {/* Glass shine effect */}
          <div className="absolute inset-0 rounded-inherit overflow-hidden pointer-events-none">
            <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-white/10 to-transparent" />
          </div>

          <p className="relative whitespace-pre-wrap break-words leading-relaxed">{processed.main}</p>
        </motion.div>

        {/* Action Buttons for AI Messages */}
        {!isUser && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
            className="flex items-center gap-2 mt-2"
          >
            <button
              onClick={handleCopy}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel/80 transition-all duration-200 group"
            >
              {copied ? (
                <Check className="w-3.5 h-3.5 text-grid-success" />
              ) : (
                <Copy className="w-3.5 h-3.5 group-hover:scale-110 transition-transform" />
              )}
            </button>
            {onRetry && (
              <button
                onClick={onRetry}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-fcds hover:bg-grid-fcds/10 transition-all duration-200 group"
              >
                <RefreshCw className="w-3.5 h-3.5 group-hover:rotate-180 transition-transform duration-500" />
              </button>
            )}
            {message.usage && (
              <span className="text-2xs text-grid-dim ml-2 flex items-center gap-1 font-mono">
                <Zap className="w-2.5 h-2.5 text-grid-fcds" />
                {message.usage.totalTokens.toLocaleString()}
              </span>
            )}
          </motion.div>
        )}

        {/* Timestamp with monospace font */}
        {message.timestamp && (
          <p className={`text-2xs text-grid-dim mt-1.5 font-mono ${isUser ? "text-right" : ""}`}>
            <Clock className="w-2.5 h-2.5 inline mr-1 opacity-50" />
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </motion.div>
  );
});

// ============================================
// Quick Command Popup Component
// ============================================

interface QuickCommandPopupProps {
  visible: boolean;
  commands: typeof quickCommands;
  selectedIndex: number;
  onSelect: (cmd: string) => void;
}

const QuickCommandPopup = memo(function QuickCommandPopup({ visible, commands, selectedIndex, onSelect }: QuickCommandPopupProps) {
  if (!visible) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 10 }}
      className="absolute bottom-full left-0 mb-2 w-64 p-2 rounded-xl bg-grid-panel/95 border border-grid-border backdrop-blur-lg shadow-xl"
    >
      <div className="text-2xs text-grid-muted px-2 py-1 mb-1 font-mono uppercase tracking-wider">
        Quick Commands
      </div>
      {commands.map((cmd, index) => (
        <button
          key={cmd.cmd}
          onClick={() => onSelect(cmd.cmd)}
          className={`
            w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-all duration-150
            ${index === selectedIndex
              ? "bg-grid-fcds/15 text-grid-fcds"
              : "text-grid-text hover:bg-grid-panel"}
          `}
        >
          <span className="font-mono text-grid-fcds">{cmd.cmd}</span>
          <span className="text-grid-muted text-xs">{cmd.desc}</span>
        </button>
      ))}
    </motion.div>
  );
});

// ============================================
// Main Component
// ============================================

export function FCDSAIAssistant() {
  const { t } = useLocale();
  const { language } = useAppStore();

  // Create welcome message
  const createWelcomeMessage = (): ChatMessage => ({
    role: "assistant",
    content: t('faultAssistant.welcomeMessage'),
    timestamp: new Date().toISOString(),
  });

  // Create default session
  const createDefaultSession = (): LocalSession => ({
    id: generateSessionId(),
    title: t('faultAssistant.newChat'),
    messages: [createWelcomeMessage()],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  });

  // Load persisted state
  const loadPersistedState = () => {
    try {
      const stored = localStorage.getItem(FCDS_STORAGE_KEY);
      if (stored) return JSON.parse(stored);
    } catch {}
    return null;
  };

  const persistedState = loadPersistedState();

  // State
  const [sessions, setSessions] = useState<LocalSession[]>(
    persistedState?.sessions || [createDefaultSession()]
  );
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(
    persistedState?.currentSessionId || sessions[0]?.id || null
  );
  const [showSidebar, setShowSidebar] = useState(true);
  const [selectedProvider, setSelectedProvider] = useState<LLMProvider>(
    persistedState?.provider || "ollama"
  );
  const [selectedModel, setSelectedModel] = useState(
    persistedState?.model || "deepseek-r1:latest"
  );
  const [availableProviders, setAvailableProviders] = useState<LLMProviderInfo[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [lastUserMessage, setLastUserMessage] = useState<string | null>(null);
  const [showQuickCommands, setShowQuickCommands] = useState(false);
  const [quickCommandIndex, setQuickCommandIndex] = useState(0);
  const [systemPrompt] = useState(
    language === "zh"
      ? "你是FCDS故障协同处置系统AI助手，专门帮助调度员进行电网故障告警分析、故障诊断、态势感知和处置决策。你需要快速准确地分析故障情况，提供处置建议，确保电网安全稳定运行。回答时请注明故障严重程度（紧急/重要/一般/低），并提供具体的操作步骤。"
      : "You are the FCDS Fault Collaborative Decision System AI assistant, specialized in helping dispatchers with grid fault alarm analysis, fault diagnosis, situation awareness, and handling decisions. You need to quickly and accurately analyze fault situations, provide handling suggestions, and ensure safe and stable grid operation. Please indicate fault severity (Critical/High/Medium/Low) and provide specific action steps."
  );

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Get current session
  const currentSession = sessions.find(s => s.id === currentSessionId);
  const messages = currentSession?.messages || [createWelcomeMessage()];

  // Memoized sorted sessions
  const sortedSessions = useMemo(
    () => [...sessions].sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()),
    [sessions]
  );

  // Update messages
  const setMessages = useCallback((updater: ChatMessage[] | ((prev: ChatMessage[]) => ChatMessage[])) => {
    setSessions(prevSessions => {
      return prevSessions.map(session => {
        if (session.id === currentSessionId) {
          const newMessages = typeof updater === "function"
            ? updater(session.messages)
            : updater;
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

  // Debounced persist state (300ms delay to reduce localStorage writes)
  const debouncedPersist = useDebouncedCallback(
    (data: { sessions: LocalSession[]; currentSessionId: string | null; provider: LLMProvider; model: string }) => {
      try {
        localStorage.setItem(FCDS_STORAGE_KEY, JSON.stringify(data));
      } catch {}
    },
    300
  );

  // Persist state with debouncing
  useEffect(() => {
    debouncedPersist({
      sessions,
      currentSessionId,
      provider: selectedProvider,
      model: selectedModel,
    });
  }, [sessions, currentSessionId, selectedProvider, selectedModel, debouncedPersist]);

  // Auto scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Fetch providers
  useEffect(() => {
    const fetchProviders = async () => {
      try {
        const response = await llmApi.listProviders();
        if (response.providers?.length) {
          setAvailableProviders(response.providers);
        }
      } catch {}
    };
    fetchProviders();
  }, []);

  // Handle input change for quick commands
  useEffect(() => {
    if (input.startsWith("/") && input.length > 0) {
      setShowQuickCommands(true);
      setQuickCommandIndex(0);
    } else {
      setShowQuickCommands(false);
    }
  }, [input]);

  // Session handlers
  const handleNewSession = useCallback(() => {
    const newSession = createDefaultSession();
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setLastUserMessage(null);
  }, [t]);

  const handleSelectSession = useCallback((sessionId: string) => {
    setCurrentSessionId(sessionId);
    setLastUserMessage(null);
  }, []);

  const handleDeleteSession = useCallback((sessionId: string) => {
    setSessions(prev => {
      const filtered = prev.filter(s => s.id !== sessionId);
      if (sessionId === currentSessionId) {
        if (filtered.length === 0) {
          const newSession = createDefaultSession();
          setCurrentSessionId(newSession.id);
          return [newSession];
        }
        setCurrentSessionId(filtered[0].id);
      }
      return filtered;
    });
  }, [currentSessionId, t]);

  // Quick command handler
  const handleQuickCommand = (cmd: string) => {
    const template = fcdsTemplates.find(t => t.shortcut === cmd);
    if (template) {
      setInput(template.prompt);
    } else if (cmd === "/help") {
      setInput(language === "zh" ? "请介绍你的功能和使用方法" : "Please introduce your functions and usage");
    }
    setShowQuickCommands(false);
    inputRef.current?.focus();
  };

  // Send message
  const handleSend = useCallback(async (retryMessage?: string) => {
    const messageContent = retryMessage || input.trim();
    if (!messageContent || isLoading) return;

    // Check for quick commands
    if (messageContent.startsWith("/")) {
      const cmd = messageContent.split(" ")[0];
      handleQuickCommand(cmd);
      return;
    }

    const userMessage: ChatMessage = {
      role: "user",
      content: messageContent,
      timestamp: new Date().toISOString(),
    };

    setLastUserMessage(messageContent);
    setMessages((prev) => [...prev, userMessage]);
    if (!retryMessage) setInput("");
    setIsLoading(true);
    setStreamingContent("");

    const apiMessages: Array<{ role: string; content: string }> = [];
    if (systemPrompt.trim()) {
      apiMessages.push({ role: "system", content: systemPrompt.trim() });
    }
    apiMessages.push(
      ...messages.map(({ role, content }) => ({ role, content })),
      { role: userMessage.role, content: userMessage.content }
    );

    try {
      await llmApi.chatStream(
        {
          messages: apiMessages,
          provider: selectedProvider,
          model: selectedModel,
          temperature: 0.7,
          max_tokens: 4096,
        },
        (chunk) => setStreamingContent((prev) => prev + chunk),
        (usage) => {
          setStreamingContent((prev) => {
            const finalContent = prev.trim();
            if (finalContent) {
              setMessages((msgs) => [
                ...msgs,
                {
                  role: "assistant",
                  content: finalContent,
                  timestamp: new Date().toISOString(),
                  usage,
                },
              ]);
            }
            return "";
          });
          setIsLoading(false);
        },
        (error) => {
          console.error("Chat error:", error);
          setStreamingContent("");
          setMessages((prev) => [
            ...prev,
            {
              role: "assistant",
              content: `${t('faultAssistant.errorMessage')}: ${error.message}`,
              timestamp: new Date().toISOString(),
            },
          ]);
          setIsLoading(false);
        }
      );
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: t('faultAssistant.connectionError'),
          timestamp: new Date().toISOString(),
        },
      ]);
      setIsLoading(false);
    }
  }, [input, isLoading, messages, t, selectedProvider, selectedModel, systemPrompt, setMessages]);

  // Copy handler
  const handleCopy = useCallback((content: string) => {
    navigator.clipboard.writeText(content);
  }, []);

  // Clear chat
  const handleClear = useCallback(() => {
    setSessions(prev => prev.map(session => {
      if (session.id === currentSessionId) {
        return {
          ...session,
          messages: [createWelcomeMessage()],
          title: t('faultAssistant.newChat'),
          updatedAt: new Date().toISOString(),
        };
      }
      return session;
    }));
    setLastUserMessage(null);
  }, [t, currentSessionId]);

  // Retry handler
  const handleRetry = useCallback(() => {
    if (lastUserMessage && !isLoading) {
      handleSend(lastUserMessage);
    }
  }, [lastUserMessage, isLoading, handleSend]);

  // Template handler
  const handleTemplateSelect = (prompt: string) => {
    setInput(prompt);
    inputRef.current?.focus();
  };

  // Key press handler with quick command navigation
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (showQuickCommands) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setQuickCommandIndex(prev => (prev + 1) % quickCommands.length);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setQuickCommandIndex(prev => (prev - 1 + quickCommands.length) % quickCommands.length);
      } else if (e.key === "Tab" || e.key === "Enter") {
        e.preventDefault();
        handleQuickCommand(quickCommands[quickCommandIndex].cmd);
      } else if (e.key === "Escape") {
        setShowQuickCommands(false);
      }
      return;
    }

    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="relative flex h-[calc(100vh-180px)] gap-4">
      {/* Animated Background Grid - Weakened */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden rounded-2xl">
        <AnimatedGrid
          opacity={0.015}
          color="rgba(255, 107, 138, VAR)"
          animate={true}
        />
        {/* Subtle coral gradient overlay */}
        <div
          className="absolute inset-0"
          style={{
            background: "radial-gradient(ellipse 80% 50% at 50% -10%, rgba(255, 107, 138, 0.08), transparent 60%)",
          }}
        />
      </div>

      {/* Session Sidebar */}
      <AnimatePresence>
        {showSidebar && (
          <motion.div
            initial={{ opacity: 0, x: -20, width: 0 }}
            animate={{ opacity: 1, x: 0, width: 256 }}
            exit={{ opacity: 0, x: -20, width: 0 }}
            transition={{ duration: 0.3 }}
            className="relative flex-shrink-0 panel-glass flex flex-col overflow-hidden z-10"
          >
            {/* Sidebar Header */}
            <div className="flex items-center justify-between p-4 border-b border-grid-border/50">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-lg bg-grid-fcds/15">
                  <History className="w-4 h-4 text-grid-fcds" />
                </div>
                <span className="text-sm font-semibold text-grid-text">
                  {t('faultAssistant.chatHistory')}
                </span>
              </div>
              <button
                onClick={() => setShowSidebar(false)}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-all duration-200"
              >
                <ChevronDown className="w-4 h-4 -rotate-90" />
              </button>
            </div>

            {/* New Session Button */}
            <div className="p-3 border-b border-grid-border/50">
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={handleNewSession}
                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-grid-fcds/20 to-grid-fcds/10 text-grid-fcds border border-grid-fcds/30 hover:from-grid-fcds/30 hover:to-grid-fcds/15 transition-all duration-200 font-medium"
              >
                <Plus className="w-4 h-4" />
                <span className="text-sm">{t('faultAssistant.newSession')}</span>
              </motion.button>
            </div>

            {/* Session List */}
            <div className="flex-1 overflow-y-auto p-2 space-y-1 scrollbar-thin">
              {sortedSessions.map((session, index) => (
                <motion.div
                  key={session.id}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.03 }}
                  className={`
                    group flex items-center gap-2 px-3 py-2.5 rounded-xl cursor-pointer transition-all duration-200
                    ${session.id === currentSessionId
                      ? "bg-gradient-to-r from-grid-fcds/20 to-grid-fcds/5 text-grid-fcds border border-grid-fcds/25"
                      : "hover:bg-grid-panel/70 text-grid-text border border-transparent"}
                  `}
                  onClick={() => handleSelectSession(session.id)}
                >
                  <MessageSquare className="w-4 h-4 flex-shrink-0 opacity-70" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate font-medium">{session.title}</p>
                    <p className="text-2xs text-grid-muted font-mono">
                      {new Date(session.updatedAt).toLocaleDateString(language === "zh" ? "zh-CN" : "en-US")}
                    </p>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg text-grid-muted hover:text-grid-danger hover:bg-grid-danger/10 transition-all duration-200"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Sidebar Toggle (when hidden) */}
      {!showSidebar && (
        <motion.button
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          whileHover={{ scale: 1.05 }}
          onClick={() => setShowSidebar(true)}
          className="flex-shrink-0 p-3 rounded-xl bg-grid-panel/80 border border-grid-border hover:border-grid-fcds/50 hover:bg-grid-fcds/10 transition-all duration-200 backdrop-blur-sm z-10"
        >
          <History className="w-5 h-5 text-grid-muted" />
        </motion.button>
      )}

      {/* Main Chat Area */}
      <div className="relative flex-1 flex flex-col panel-glass overflow-hidden z-10">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-grid-border/50">
          <div className="flex items-center gap-4">
            <motion.div
              whileHover={{ scale: 1.05, rotate: 5 }}
              className="relative p-2.5 rounded-xl bg-gradient-to-br from-grid-fcds/25 to-grid-fcds/10 border border-grid-fcds/30"
            >
              <Shield className="w-6 h-6 text-grid-fcds" />
              {/* Glow effect */}
              <div className="absolute inset-0 rounded-xl bg-grid-fcds/30 blur-lg" />
            </motion.div>
            <div>
              <h2 className="font-display font-semibold text-grid-text text-lg tracking-wide">
                {t('faultAssistant.title')}
              </h2>
              <p className="text-xs text-grid-muted">
                {t('faultAssistant.subtitle')}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <motion.button
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={handleClear}
              className="p-2.5 rounded-xl text-grid-muted hover:text-grid-danger hover:bg-grid-danger/10 transition-all duration-200"
              title={language === "zh" ? "清空对话" : "Clear chat"}
            >
              <Trash2 className="w-4 h-4" />
            </motion.button>
          </div>
        </div>

        {/* Quick Templates */}
        <div className="px-4 py-3 border-b border-grid-border/50 bg-grid-bg/30">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs text-grid-muted mr-1 font-medium">
              {t('faultAssistant.templates')}:
            </span>
            {fcdsTemplates.map((template) => {
              const Icon = template.icon;
              return (
                <motion.button
                  key={template.id}
                  whileHover={{ scale: 1.03, y: -1 }}
                  whileTap={{ scale: 0.97 }}
                  onClick={() => handleTemplateSelect(template.prompt)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-grid-panel/60 text-grid-muted hover:text-grid-fcds hover:bg-grid-fcds/10 hover:border-grid-fcds/30 border border-transparent transition-all duration-200 text-xs font-medium"
                >
                  <Icon className="w-3.5 h-3.5" />
                  {language === "zh" ? template.labelZh : template.label}
                  <span className="text-2xs text-grid-dim font-mono ml-1">{template.shortcut}</span>
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-5 scrollbar-thin">
          <AnimatePresence mode="popLayout">
            {messages.filter((m) => m.role !== "system").map((message, index) => (
              <Message
                key={`${message.timestamp}-${index}`}
                message={message}
                onCopy={handleCopy}
                onRetry={message.role === "assistant" && lastUserMessage ? handleRetry : undefined}
              />
            ))}
          </AnimatePresence>

          {/* Loading/Streaming State */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex gap-4"
            >
              <div className="relative flex-shrink-0 w-10 h-10 rounded-xl bg-gradient-to-br from-grid-fcds/30 to-grid-fcds/10 flex items-center justify-center border border-grid-fcds/30">
                <Bot className="w-5 h-5 text-grid-fcds" />
                <div className="absolute inset-0 rounded-xl bg-grid-fcds/20 animate-pulse" style={{ filter: "blur(8px)" }} />
              </div>
              <div className="flex-1 max-w-[80%]">
                <div className="inline-block px-5 py-4 rounded-2xl rounded-tl-md bg-gradient-to-br from-grid-panel/90 to-grid-surface/80 border border-grid-border/60 backdrop-blur-md">
                  {streamingContent ? (
                    <div className="text-sm text-grid-text whitespace-pre-wrap break-words leading-relaxed">
                      {streamingContent}
                      <span className="inline-block w-0.5 h-4 ml-1 bg-grid-fcds animate-pulse" />
                    </div>
                  ) : (
                    <div className="flex items-center gap-3">
                      <TypingIndicator />
                      <span className="text-sm text-grid-muted">
                        {t('faultAssistant.diagnosing')}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 border-t border-grid-border/50 bg-grid-bg/30">
          <div className="flex items-end gap-3">
            <div className="flex-1 relative">
              {/* Quick Commands Popup */}
              <AnimatePresence>
                {showQuickCommands && (
                  <QuickCommandPopup
                    visible={showQuickCommands}
                    commands={quickCommands}
                    selectedIndex={quickCommandIndex}
                    onSelect={handleQuickCommand}
                  />
                )}
              </AnimatePresence>

              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={t('faultAssistant.inputPlaceholder')}
                className="
                  w-full px-4 py-3.5 pr-14 bg-grid-bg/70 border border-grid-border/70 rounded-xl
                  text-grid-text placeholder-grid-muted resize-none backdrop-blur-sm
                  focus:outline-none focus:border-grid-fcds/60 focus:ring-2 focus:ring-grid-fcds/20
                  focus:shadow-[0_0_20px_rgba(255,107,138,0.15)]
                  transition-all duration-200 font-body
                "
                rows={2}
              />
              <motion.button
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className={`
                  absolute right-3 bottom-3 p-2.5 rounded-xl transition-all duration-200
                  ${input.trim() && !isLoading
                    ? "bg-gradient-to-r from-grid-fcds to-grid-fcds/80 text-white shadow-lg shadow-grid-fcds/30 hover:shadow-grid-fcds/50"
                    : "bg-grid-panel text-grid-muted cursor-not-allowed opacity-50"}
                `}
              >
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
              </motion.button>
            </div>
          </div>
          <div className="flex items-center justify-between mt-2">
            <p className="text-2xs text-grid-dim font-mono">
              {t('faultAssistant.sendHint')}
            </p>
            <p className="text-2xs text-grid-dim font-mono">
              <Terminal className="w-3 h-3 inline mr-1" />
              {language === "zh" ? "输入 / 查看快捷命令" : "Type / for commands"}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default FCDSAIAssistant;
