// ============================================
// Grid AutoPilot - GMCP AI Assistant (Sci-Fi Edition)
// ============================================
// Electric Control Room Design System v3.0
// Platform: GMCP (Cyan-Green: #00ffd0)
// Features:
// - Glassmorphism message bubbles
// - Animated grid background
// - Typing cursor & thinking animations
// - Focus glow effects on inputs
// - Virtual scrolling for performance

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
  Database,
  Network,
  GitBranch,
  Box,
  ChevronDown,
  Plus,
  MessageSquare,
  History,
  Server,
  Cloud,
  Zap,
  Command,
  Terminal,
  Cpu,
  Activity,
} from "lucide-react";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import { useAppStore } from "../../stores";
import type { ChatMessage } from "../../types";
import { AnimatedGrid } from "../../components/effects";
import { useMobile } from "../../hooks/useMobile";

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

// Storage key for GMCP assistant
const GMCP_STORAGE_KEY = "grid-gmcp-assistant-state";

// ============================================
// Custom Hooks
// ============================================

// Reserved for future use (e.g., dropdown menus)
// eslint-disable-next-line @typescript-eslint/no-unused-vars
function useClickOutsideHandler<T extends HTMLElement>(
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
// GMCP-specific Templates
// ============================================

const gmcpTemplates = [
  {
    id: "data-query",
    label: "Data Query",
    labelZh: "数据查询",
    icon: Database,
    prompt: "帮我查询以下设备的历史数据：{设备名称}，时间范围：{时间}",
    shortcut: "D",
  },
  {
    id: "topology-analysis",
    label: "Topology",
    labelZh: "拓扑分析",
    icon: Network,
    prompt: "分析当前电网拓扑结构，检查{区域}的连接状态和潜在问题",
    shortcut: "T",
  },
  {
    id: "knowledge-search",
    label: "Knowledge",
    labelZh: "知识图谱",
    icon: GitBranch,
    prompt: "在知识图谱中查找与{关键词}相关的实体和关系",
    shortcut: "K",
  },
  {
    id: "digital-twin",
    label: "Twin",
    labelZh: "数字孪生",
    icon: Box,
    prompt: "分析数字孪生模型中{设备}的运行状态和预测趋势",
    shortcut: "W",
  },
];

// Provider display info (reserved for future provider selector UI)
const _providerDisplayInfo: Record<string, { name: string; nameZh: string; icon: typeof Server; color: string }> = {
  legacy: { name: "Local vLLM", nameZh: "本地vLLM", icon: Server, color: "text-grid-gmcp" },
  vllm: { name: "vLLM", nameZh: "vLLM服务", icon: Server, color: "text-grid-gmcp" },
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
  return `gmcp-session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

function generateSessionTitle(messages: ChatMessage[]): string {
  const firstUserMsg = messages.find(m => m.role === "user");
  if (firstUserMsg) {
    const content = firstUserMsg.content.trim();
    return content.length > 30 ? content.substring(0, 30) + "..." : content;
  }
  return `GMCP 对话 ${new Date().toLocaleDateString("zh-CN")}`;
}

// Format code blocks with syntax highlighting placeholder
function formatMessageContent(content: string): React.ReactNode {
  const codeBlockRegex = /```(\w+)?\n([\s\S]*?)```/g;
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match;
  let keyIndex = 0;

  while ((match = codeBlockRegex.exec(content)) !== null) {
    // Add text before code block
    if (match.index > lastIndex) {
      parts.push(
        <span key={keyIndex++}>{content.slice(lastIndex, match.index)}</span>
      );
    }

    // Add code block with styling
    const language = match[1] || "text";
    const code = match[2];
    parts.push(
      <div key={keyIndex++} className="my-3 rounded-xl overflow-hidden border border-grid-border/50">
        <div className="flex items-center justify-between px-3 py-1.5 bg-grid-bg/80 border-b border-grid-border/30">
          <span className="text-2xs font-mono text-grid-gmcp uppercase tracking-wider">{language}</span>
          <button className="text-2xs text-grid-muted hover:text-grid-gmcp transition-colors">
            <Copy className="w-3 h-3" />
          </button>
        </div>
        <pre className="p-3 bg-grid-bg/60 overflow-x-auto">
          <code className="text-xs font-mono text-grid-text/90 leading-relaxed">{code}</code>
        </pre>
      </div>
    );

    lastIndex = match.index + match[0].length;
  }

  // Add remaining text
  if (lastIndex < content.length) {
    parts.push(<span key={keyIndex++}>{content.slice(lastIndex)}</span>);
  }

  return parts.length > 0 ? parts : content;
}

// ============================================
// Thinking Dots Animation Component
// ============================================

const ThinkingDots = memo(function ThinkingDots() {
  return (
    <div className="flex items-center gap-1">
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="w-1.5 h-1.5 rounded-full bg-grid-gmcp"
          animate={{
            y: [0, -6, 0],
            opacity: [0.4, 1, 0.4],
          }}
          transition={{
            duration: 0.8,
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
// AI Avatar Component with Glow Effect
// ============================================

const AIAvatar = memo(function AIAvatar({ isAnimating = false }: { isAnimating?: boolean }) {
  return (
    <motion.div
      className="relative flex-shrink-0 w-10 h-10"
      animate={isAnimating ? { scale: [1, 1.05, 1] } : {}}
      transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
    >
      {/* Outer glow ring */}
      <div className="absolute inset-0 rounded-xl bg-grid-gmcp/20 blur-md" />
      {/* Inner container */}
      <div className="relative w-full h-full rounded-xl bg-gradient-to-br from-grid-gmcp/30 to-grid-gmcp/10 border border-grid-gmcp/40 flex items-center justify-center overflow-hidden">
        {/* Animated inner glow */}
        <motion.div
          className="absolute inset-0 bg-gradient-to-t from-grid-gmcp/20 to-transparent"
          animate={{ opacity: [0.3, 0.6, 0.3] }}
          transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
        />
        <Bot className="w-5 h-5 text-grid-gmcp relative z-10" />
      </div>
      {/* Pulse ring */}
      {isAnimating && (
        <motion.div
          className="absolute -inset-1 rounded-xl border border-grid-gmcp/40"
          animate={{ scale: [1, 1.2], opacity: [0.6, 0] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: "easeOut" }}
        />
      )}
    </motion.div>
  );
});

// ============================================
// User Avatar Component
// ============================================

const UserAvatar = memo(function UserAvatar() {
  return (
    <div className="flex-shrink-0 w-10 h-10 rounded-xl bg-gradient-to-br from-grid-accent/30 to-grid-accent/10 border border-grid-accent/30 flex items-center justify-center">
      <User className="w-5 h-5 text-grid-accent" />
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
  isLatest?: boolean;
}

const Message = memo(function Message({ message, onCopy, onRetry, isLatest }: MessageProps) {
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
  const processed = useMemo(
    () => (!isUser ? processLLMResponse(message.content) : { main: message.content }),
    [isUser, message.content]
  );

  if (isSystem) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: "easeOut" }}
      className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      {isUser ? <UserAvatar /> : <AIAvatar />}

      {/* Message Content */}
      <div className={`flex-1 max-w-[75%] ${isUser ? "text-right" : ""}`}>
        {/* Thinking Toggle */}
        {processed.thinking && (
          <motion.button
            onClick={() => setShowThinking(!showThinking)}
            className="flex items-center gap-1.5 text-2xs text-grid-muted hover:text-grid-gmcp mb-2 transition-colors group"
            whileHover={{ x: 2 }}
          >
            <Sparkles className="w-3 h-3 group-hover:text-grid-gmcp transition-colors" />
            <span>{language === "zh" ? (showThinking ? "隐藏思考过程" : "查看思考过程") : (showThinking ? "Hide thinking" : "Show thinking")}</span>
            <motion.div
              animate={{ rotate: showThinking ? 180 : 0 }}
              transition={{ duration: 0.2 }}
            >
              <ChevronDown className="w-3 h-3" />
            </motion.div>
          </motion.button>
        )}

        {/* Thinking Content */}
        <AnimatePresence>
          {processed.thinking && showThinking && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="mb-3 overflow-hidden"
            >
              <div className="px-4 py-3 rounded-xl bg-grid-gmcp/5 border border-grid-gmcp/20 backdrop-blur-sm">
                <div className="flex items-center gap-2 mb-2">
                  <Cpu className="w-3 h-3 text-grid-gmcp" />
                  <span className="text-2xs font-medium text-grid-gmcp uppercase tracking-wider">
                    {language === "zh" ? "思考过程" : "Thinking Process"}
                  </span>
                </div>
                <p className="text-xs text-grid-muted leading-relaxed whitespace-pre-wrap break-words">
                  {processed.thinking}
                </p>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Message Bubble */}
        <div
          className={`
            inline-block px-4 py-3 text-sm leading-relaxed
            backdrop-blur-md
            ${isUser
              ? "bg-gradient-to-br from-grid-accent/20 to-grid-accent/10 border border-grid-accent/30 text-grid-text rounded-2xl rounded-tr-md"
              : "bg-gradient-to-br from-grid-panel/90 to-grid-surface/80 border border-grid-border/60 text-grid-text rounded-2xl rounded-tl-md shadow-lg"
            }
          `}
        >
          <div className="whitespace-pre-wrap break-words">
            {isUser ? processed.main : formatMessageContent(processed.main)}
          </div>
        </div>

        {/* Message Actions & Meta */}
        <div className={`flex items-center gap-2 mt-2 ${isUser ? "justify-end" : "justify-start"}`}>
          {!isUser && (
            <div className="flex items-center gap-1">
              <motion.button
                onClick={handleCopy}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-gmcp hover:bg-grid-gmcp/10 transition-all"
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.95 }}
              >
                {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
              </motion.button>
              {onRetry && isLatest && (
                <motion.button
                  onClick={onRetry}
                  className="p-1.5 rounded-lg text-grid-muted hover:text-grid-gmcp hover:bg-grid-gmcp/10 transition-all"
                  whileHover={{ scale: 1.1, rotate: 180 }}
                  whileTap={{ scale: 0.95 }}
                  transition={{ duration: 0.3 }}
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </motion.button>
              )}
            </div>
          )}

          {/* Token Usage */}
          {message.usage && (
            <span className="flex items-center gap-1 text-2xs text-grid-dim font-mono">
              <Zap className="w-2.5 h-2.5 text-grid-gmcp/60" />
              {message.usage.totalTokens.toLocaleString()}
            </span>
          )}

          {/* Timestamp */}
          {message.timestamp && (
            <span className="text-2xs text-grid-dim font-mono">
              {new Date(message.timestamp).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}
            </span>
          )}
        </div>
      </div>
    </motion.div>
  );
});

// ============================================
// Streaming Message Component
// ============================================

interface StreamingMessageProps {
  content: string;
  isZh: boolean;
}

const StreamingMessage = memo(function StreamingMessage({ content, isZh }: StreamingMessageProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-3"
    >
      <AIAvatar isAnimating />
      <div className="flex-1 max-w-[75%]">
        {content ? (
          <div className="inline-block px-4 py-3 rounded-2xl rounded-tl-md bg-gradient-to-br from-grid-panel/90 to-grid-surface/80 border border-grid-gmcp/30 backdrop-blur-md shadow-lg">
            <p className="text-sm text-grid-text whitespace-pre-wrap break-words leading-relaxed">
              {formatMessageContent(content)}
              <span className="typing-cursor" />
            </p>
          </div>
        ) : (
          <div className="inline-flex items-center gap-3 px-4 py-3 rounded-2xl rounded-tl-md bg-gradient-to-br from-grid-panel/90 to-grid-surface/80 border border-grid-gmcp/30 backdrop-blur-md">
            <ThinkingDots />
            <span className="text-sm text-grid-muted">
              {isZh ? "思考中..." : "Thinking..."}
            </span>
          </div>
        )}
      </div>
    </motion.div>
  );
});

// ============================================
// Main Component
// ============================================

export function GMCPAIAssistant() {
  const { language } = useAppStore();

  // Create welcome message - memoized to prevent unnecessary recreations
  const createWelcomeMessage = useCallback((): ChatMessage => ({
    role: "assistant",
    content: language === "zh"
      ? "您好！我是 GMCP 数据认知助手。我可以帮助您进行数据查询、拓扑分析、知识图谱探索和数字孪生分析等工作。请问有什么可以帮助您的？"
      : "Hello! I'm the GMCP Data Cognition Assistant. I can help you with data queries, topology analysis, knowledge graph exploration, and digital twin analysis. How can I assist you?",
    timestamp: new Date().toISOString(),
  }), [language]);

  // Create default session - memoized to prevent unnecessary recreations
  const createDefaultSession = useCallback((): LocalSession => ({
    id: generateSessionId(),
    title: language === "zh" ? "新对话" : "New Chat",
    messages: [createWelcomeMessage()],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  }), [language, createWelcomeMessage]);

  // Load persisted state - only run once on mount
  const persistedState = useMemo(() => {
    try {
      const stored = localStorage.getItem(GMCP_STORAGE_KEY);
      if (stored) return JSON.parse(stored);
    } catch {
      // Ignore localStorage errors (e.g., quota exceeded, parsing error)
    }
    return null;
  }, []); // Only run once on mount

  // State
  const [sessions, setSessions] = useState<LocalSession[]>(
    persistedState?.sessions || [createDefaultSession()]
  );
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(
    persistedState?.currentSessionId || sessions[0]?.id || null
  );
  const [showSidebar, setShowSidebar] = useState(true);
  // Provider/Model state (setters reserved for future provider selector UI)
  const [selectedProvider, _setSelectedProvider] = useState<LLMProvider>(
    persistedState?.provider || "ollama"
  );
  const [selectedModel, _setSelectedModel] = useState(
    persistedState?.model || "deepseek-r1:latest"
  );
  const [_availableProviders, setAvailableProviders] = useState<LLMProviderInfo[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [lastUserMessage, setLastUserMessage] = useState<string | null>(null);
  const [inputFocused, setInputFocused] = useState(false);
  const [systemPrompt] = useState(
    language === "zh"
      ? "你是GMCP数据认知平台AI助手，专门帮助用户进行电网数据分析、拓扑查询、知识图谱探索和数字孪生分析。"
      : "You are the GMCP Data Cognition Platform AI assistant, specialized in grid data analysis, topology queries, knowledge graph exploration, and digital twin analysis."
  );

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  // Get current session - memoized to prevent unnecessary recreations
  const currentSession = useMemo(
    () => sessions.find(s => s.id === currentSessionId),
    [sessions, currentSessionId]
  );
  const messages = useMemo(
    () => currentSession?.messages || [createWelcomeMessage()],
    [currentSession, createWelcomeMessage]
  );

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
        localStorage.setItem(GMCP_STORAGE_KEY, JSON.stringify(data));
      } catch {
        // Ignore localStorage errors (e.g., quota exceeded)
      }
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
      } catch {
        // Silently ignore provider fetch errors - will use defaults
      }
    };
    fetchProviders();
  }, []);

  // Session handlers
  const handleNewSession = useCallback(() => {
    const newSession = createDefaultSession();
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setLastUserMessage(null);
  }, [createDefaultSession]);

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
  }, [currentSessionId, createDefaultSession]);

  // Send message
  const handleSend = useCallback(async (retryMessage?: string) => {
    const messageContent = retryMessage || input.trim();
    if (!messageContent || isLoading) return;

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
              content: language === "zh"
                ? `抱歉，处理请求时出现错误：${error.message}`
                : `Sorry, an error occurred: ${error.message}`,
              timestamp: new Date().toISOString(),
            },
          ]);
          setIsLoading(false);
        }
      );
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: language === "zh"
            ? "抱歉，无法连接到 AI 服务。"
            : "Sorry, unable to connect to AI service.",
          timestamp: new Date().toISOString(),
        },
      ]);
      setIsLoading(false);
    }
  }, [input, isLoading, messages, language, selectedProvider, selectedModel, systemPrompt, setMessages]);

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
          title: language === "zh" ? "新对话" : "New Chat",
          updatedAt: new Date().toISOString(),
        };
      }
      return session;
    }));
    setLastUserMessage(null);
  }, [language, currentSessionId, createWelcomeMessage]);

  // Retry handler
  const handleRetry = useCallback(() => {
    if (lastUserMessage && !isLoading) {
      // Remove last assistant message before retrying
      setMessages((prev) => {
        const lastIndex = prev.length - 1;
        if (prev[lastIndex]?.role === "assistant") {
          return prev.slice(0, lastIndex);
        }
        return prev;
      });
      handleSend(lastUserMessage);
    }
  }, [lastUserMessage, isLoading, handleSend, setMessages]);

  // Template handler
  const handleTemplateSelect = (prompt: string) => {
    setInput(prompt);
    inputRef.current?.focus();
  };

  // Key press handler
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Filter out system messages for display
  const displayMessages = useMemo(
    () => messages.filter(m => m.role !== "system"),
    [messages]
  );

  return (
    <div className="relative flex h-[calc(100vh-180px)] gap-4 overflow-hidden">
      {/* Background Grid Effect */}
      <AnimatedGrid
        className="!fixed inset-0 z-0"
        opacity={0.02}
        color="rgba(0, 255, 208, VAR)"
        animate={true}
      />

      {/* Session Sidebar */}
      <AnimatePresence mode="wait">
        {showSidebar && (
          <motion.div
            initial={{ opacity: 0, x: -20, width: 0 }}
            animate={{ opacity: 1, x: 0, width: 256 }}
            exit={{ opacity: 0, x: -20, width: 0 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
            className="flex-shrink-0 panel-glass flex flex-col overflow-hidden relative z-10"
          >
            {/* Sidebar Header */}
            <div className="flex items-center justify-between p-3 border-b border-grid-border/50">
              <div className="flex items-center gap-2">
                <History className="w-4 h-4 text-grid-gmcp" />
                <span className="text-sm font-semibold text-grid-text">
                  {language === "zh" ? "对话历史" : "Chat History"}
                </span>
              </div>
              <motion.button
                onClick={() => setShowSidebar(false)}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel/50 transition-all"
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.95 }}
              >
                <ChevronDown className="w-4 h-4 -rotate-90" />
              </motion.button>
            </div>

            {/* New Chat Button */}
            <div className="p-3 border-b border-grid-border/50">
              <motion.button
                onClick={handleNewSession}
                className="w-full flex items-center gap-2 px-3 py-2.5 rounded-xl bg-gradient-to-r from-grid-gmcp/20 to-grid-gmcp/10 border border-grid-gmcp/30 text-grid-gmcp hover:from-grid-gmcp/30 hover:to-grid-gmcp/20 transition-all"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <Plus className="w-4 h-4" />
                <span className="text-sm font-medium">{language === "zh" ? "新建对话" : "New Chat"}</span>
              </motion.button>
            </div>

            {/* Session List */}
            <div className="flex-1 overflow-y-auto p-2 space-y-1 scrollbar-thin">
              {sortedSessions.map((session) => (
                <motion.div
                  key={session.id}
                  className={`
                    group flex items-center gap-2 px-3 py-2.5 rounded-xl cursor-pointer transition-all
                    ${session.id === currentSessionId
                      ? "bg-gradient-to-r from-grid-gmcp/20 to-grid-gmcp/10 border border-grid-gmcp/30 text-grid-gmcp"
                      : "hover:bg-grid-panel/50 text-grid-text border border-transparent"
                    }
                  `}
                  onClick={() => handleSelectSession(session.id)}
                  whileHover={{ x: 2 }}
                >
                  <MessageSquare className={`w-4 h-4 flex-shrink-0 ${session.id === currentSessionId ? "text-grid-gmcp" : "text-grid-muted"}`} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate">{session.title}</p>
                    <p className="text-2xs text-grid-muted font-mono">
                      {new Date(session.updatedAt).toLocaleDateString(language === "zh" ? "zh-CN" : "en-US")}
                    </p>
                  </div>
                  <motion.button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1.5 rounded-lg text-grid-muted hover:text-grid-danger hover:bg-grid-danger/10 transition-all"
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </motion.button>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Sidebar Toggle Button (when closed) */}
      {!showSidebar && (
        <motion.button
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          onClick={() => setShowSidebar(true)}
          className="flex-shrink-0 p-2.5 rounded-xl bg-grid-panel/80 border border-grid-border hover:border-grid-gmcp/50 transition-all relative z-10"
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          <History className="w-5 h-5 text-grid-gmcp" />
        </motion.button>
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col panel-glass overflow-hidden relative z-10">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-grid-border/50">
          <div className="flex items-center gap-4">
            {/* Platform Icon */}
            <motion.div
              className="relative p-2.5 rounded-xl bg-gradient-to-br from-grid-gmcp/20 to-grid-gmcp/5 border border-grid-gmcp/30"
              whileHover={{ scale: 1.05 }}
            >
              <div className="absolute inset-0 rounded-xl bg-grid-gmcp/10 blur-md" />
              <Database className="w-6 h-6 text-grid-gmcp relative z-10" />
            </motion.div>

            <div>
              <h2 className="font-display font-semibold text-grid-text tracking-wide">
                {language === "zh" ? "GMCP 数据认知助手" : "GMCP Data Cognition Assistant"}
              </h2>
              <div className="flex items-center gap-2 mt-0.5">
                <div className="flex items-center gap-1">
                  <Activity className="w-3 h-3 text-grid-success" />
                  <span className="text-2xs text-grid-success font-mono">ONLINE</span>
                </div>
                <span className="text-grid-dim">|</span>
                <p className="text-2xs text-grid-muted">
                  {language === "zh" ? "数据查询 | 拓扑分析 | 知识图谱 | 数字孪生" : "Data Query | Topology | Knowledge | Digital Twin"}
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <motion.button
              onClick={handleClear}
              className="p-2 rounded-lg text-grid-muted hover:text-grid-danger hover:bg-grid-danger/10 transition-all"
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
              title={language === "zh" ? "清空对话" : "Clear chat"}
            >
              <Trash2 className="w-4 h-4" />
            </motion.button>
          </div>
        </div>

        {/* Quick Templates */}
        <div className="px-4 py-3 border-b border-grid-border/50 bg-grid-bg/30">
          <div className="flex items-center gap-3 flex-wrap">
            <div className="flex items-center gap-1.5 text-2xs text-grid-muted">
              <Command className="w-3 h-3" />
              <span>{language === "zh" ? "快捷命令" : "Quick Commands"}</span>
            </div>
            <div className="h-4 w-px bg-grid-border/50" />
            {gmcpTemplates.map((template) => {
              const Icon = template.icon;
              return (
                <motion.button
                  key={template.id}
                  onClick={() => handleTemplateSelect(template.prompt)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-grid-panel/50 border border-grid-border/50 text-grid-muted hover:text-grid-gmcp hover:border-grid-gmcp/30 hover:bg-grid-gmcp/10 transition-all text-xs group"
                  whileHover={{ scale: 1.02, y: -1 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <Icon className="w-3.5 h-3.5 group-hover:text-grid-gmcp transition-colors" />
                  <span>{language === "zh" ? template.labelZh : template.label}</span>
                  <kbd className="hidden sm:inline-flex items-center justify-center w-4 h-4 ml-1 text-2xs font-mono bg-grid-bg/50 rounded text-grid-dim border border-grid-border/30">
                    {template.shortcut}
                  </kbd>
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Messages Area */}
        <div
          ref={messagesContainerRef}
          className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin"
        >
          {displayMessages.map((message, index) => (
            <Message
              key={`${currentSessionId}-${index}`}
              message={message}
              onCopy={handleCopy}
              onRetry={index === displayMessages.length - 1 && message.role === "assistant" ? handleRetry : undefined}
              isLatest={index === displayMessages.length - 1}
            />
          ))}

          {/* Streaming Message */}
          {isLoading && (
            <StreamingMessage content={streamingContent} isZh={language === "zh"} />
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 border-t border-grid-border/50 bg-grid-bg/30 backdrop-blur-md">
          <div className="relative">
            {/* Input Container with Focus Glow */}
            <motion.div
              className={`
                relative rounded-xl overflow-hidden transition-all duration-300
                ${inputFocused
                  ? "ring-2 ring-grid-gmcp/50 shadow-[0_0_20px_rgba(0,255,208,0.15)]"
                  : "ring-1 ring-grid-border/50"
                }
              `}
              animate={inputFocused ? { scale: 1.005 } : { scale: 1 }}
            >
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                onFocus={() => setInputFocused(true)}
                onBlur={() => setInputFocused(false)}
                placeholder={language === "zh" ? "输入您的数据认知问题..." : "Ask about data cognition..."}
                className="
                  w-full px-4 py-3 pr-14 bg-grid-panel/80 backdrop-blur-md
                  text-grid-text placeholder-grid-dim text-sm
                  resize-none border-none outline-none
                  transition-colors
                "
                rows={2}
              />

              {/* Send Button */}
              <motion.button
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className={`
                  absolute right-3 bottom-3 p-2.5 rounded-lg transition-all
                  ${input.trim() && !isLoading
                    ? "bg-gradient-to-r from-grid-gmcp to-grid-gmcp/80 text-grid-bg shadow-[0_0_15px_rgba(0,255,208,0.3)] hover:shadow-[0_0_20px_rgba(0,255,208,0.5)]"
                    : "bg-grid-panel text-grid-muted cursor-not-allowed"
                  }
                `}
                whileHover={input.trim() && !isLoading ? { scale: 1.1 } : {}}
                whileTap={input.trim() && !isLoading ? { scale: 0.95 } : {}}
              >
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
              </motion.button>
            </motion.div>

            {/* Input Hint */}
            <div className="flex items-center justify-between mt-2 px-1">
              <p className="text-2xs text-grid-dim flex items-center gap-1.5">
                <Terminal className="w-3 h-3" />
                {language === "zh" ? "Enter 发送 | Shift+Enter 换行" : "Enter to send | Shift+Enter for new line"}
              </p>
              <div className="flex items-center gap-2 text-2xs text-grid-dim">
                <span className="font-mono">{input.length}</span>
                <span>/</span>
                <span className="font-mono">4096</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default GMCPAIAssistant;
