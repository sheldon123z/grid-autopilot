// ============================================
// Grid AutoPilot - GMCP AI Assistant
// ============================================

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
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
  Settings,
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
} from "lucide-react";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import { useAppStore } from "../../stores";
import type { ChatMessage } from "../../types";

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
// GMCP-specific Templates
// ============================================

const gmcpTemplates = [
  {
    id: "data-query",
    label: "Data Query",
    labelZh: "数据查询",
    icon: Database,
    prompt: "帮我查询以下设备的历史数据：{设备名称}，时间范围：{时间}",
  },
  {
    id: "topology-analysis",
    label: "Topology Analysis",
    labelZh: "拓扑分析",
    icon: Network,
    prompt: "分析当前电网拓扑结构，检查{区域}的连接状态和潜在问题",
  },
  {
    id: "knowledge-search",
    label: "Knowledge Graph",
    labelZh: "知识图谱查询",
    icon: GitBranch,
    prompt: "在知识图谱中查找与{关键词}相关的实体和关系",
  },
  {
    id: "digital-twin",
    label: "Digital Twin",
    labelZh: "数字孪生分析",
    icon: Box,
    prompt: "分析数字孪生模型中{设备}的运行状态和预测趋势",
  },
];

// Provider display info
const providerDisplayInfo: Record<string, { name: string; nameZh: string; icon: typeof Server; color: string }> = {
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

// ============================================
// Message Component
// ============================================

interface MessageProps {
  message: ChatMessage;
  onCopy: (content: string) => void;
  onRetry?: () => void;
}

function Message({ message, onCopy, onRetry }: MessageProps) {
  const [copied, setCopied] = useState(false);
  const [showThinking, setShowThinking] = useState(false);
  const { language } = useAppStore();

  const handleCopy = () => {
    onCopy(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isUser = message.role === "user";
  const isSystem = message.role === "system";
  const processed = !isUser ? processLLMResponse(message.content) : { main: message.content };

  if (isSystem) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex gap-4 ${isUser ? "flex-row-reverse" : ""}`}
    >
      <div
        className={`
          flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center
          ${isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-grid-gmcp/20 text-grid-gmcp"}
        `}
      >
        {isUser ? <User className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
      </div>

      <div className={`flex-1 max-w-[75%] ${isUser ? "text-right" : ""}`}>
        {processed.thinking && (
          <button
            onClick={() => setShowThinking(!showThinking)}
            className="flex items-center gap-1 text-2xs text-grid-muted hover:text-grid-text mb-1 transition-colors"
          >
            <Sparkles className="w-3 h-3" />
            {language === "zh" ? (showThinking ? "隐藏思考" : "查看思考") : (showThinking ? "Hide" : "Show")}
            <ChevronDown className={`w-3 h-3 transition-transform ${showThinking ? "rotate-180" : ""}`} />
          </button>
        )}

        {processed.thinking && showThinking && (
          <div className="mb-2 px-3 py-2 rounded-lg bg-grid-bg/50 border border-grid-border text-xs text-grid-muted">
            <p className="whitespace-pre-wrap break-words">{processed.thinking}</p>
          </div>
        )}

        <div
          className={`
            inline-block px-4 py-3 rounded-2xl text-sm
            ${isUser ? "bg-grid-accent/15 text-grid-text rounded-tr-md" : "bg-grid-panel text-grid-text rounded-tl-md"}
          `}
        >
          <p className="whitespace-pre-wrap break-words">{processed.main}</p>
        </div>

        {!isUser && (
          <div className="flex items-center gap-2 mt-2">
            <button
              onClick={handleCopy}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
            {onRetry && (
              <button
                onClick={onRetry}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            )}
            {message.usage && (
              <span className="text-2xs text-grid-dim ml-2 flex items-center gap-1">
                <Zap className="w-2.5 h-2.5" />
                {message.usage.totalTokens.toLocaleString()}
              </span>
            )}
          </div>
        )}

        {message.timestamp && (
          <p className={`text-2xs text-grid-dim mt-1 ${isUser ? "text-right" : ""}`}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Main Component
// ============================================

export function GMCPAIAssistant() {
  const { language } = useAppStore();

  // Create welcome message
  const createWelcomeMessage = (): ChatMessage => ({
    role: "assistant",
    content: language === "zh"
      ? "您好！我是 GMCP 数据认知助手。我可以帮助您进行数据查询、拓扑分析、知识图谱探索和数字孪生分析等工作。请问有什么可以帮助您的？"
      : "Hello! I'm the GMCP Data Cognition Assistant. I can help you with data queries, topology analysis, knowledge graph exploration, and digital twin analysis. How can I assist you?",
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

  // Load persisted state
  const loadPersistedState = () => {
    try {
      const stored = localStorage.getItem(GMCP_STORAGE_KEY);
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
  const [systemPrompt] = useState(
    language === "zh"
      ? "你是GMCP数据认知平台AI助手，专门帮助用户进行电网数据分析、拓扑查询、知识图谱探索和数字孪生分析。"
      : "You are the GMCP Data Cognition Platform AI assistant, specialized in grid data analysis, topology queries, knowledge graph exploration, and digital twin analysis."
  );

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Get current session
  const currentSession = sessions.find(s => s.id === currentSessionId);
  const messages = currentSession?.messages || [createWelcomeMessage()];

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

  // Persist state
  useEffect(() => {
    try {
      localStorage.setItem(GMCP_STORAGE_KEY, JSON.stringify({
        sessions,
        currentSessionId,
        provider: selectedProvider,
        model: selectedModel,
      }));
    } catch {}
  }, [sessions, currentSessionId, selectedProvider, selectedModel]);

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

  // Session handlers
  const handleNewSession = useCallback(() => {
    const newSession = createDefaultSession();
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setLastUserMessage(null);
  }, [language]);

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
  }, [currentSessionId, language]);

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
    } catch (error) {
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
  }, [language, currentSessionId]);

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

  // Key press handler
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const sortedSessions = [...sessions].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  );

  return (
    <div className="flex h-[calc(100vh-180px)] gap-4">
      {/* Session Sidebar */}
      {showSidebar && (
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="w-64 flex-shrink-0 panel flex flex-col overflow-hidden"
        >
          <div className="flex items-center justify-between p-3 border-b border-grid-border">
            <div className="flex items-center gap-2">
              <History className="w-4 h-4 text-grid-muted" />
              <span className="text-sm font-medium text-grid-text">
                {language === "zh" ? "对话历史" : "Chat History"}
              </span>
            </div>
            <button
              onClick={() => setShowSidebar(false)}
              className="p-1 rounded text-grid-muted hover:text-grid-text transition-colors"
            >
              <ChevronDown className="w-4 h-4 -rotate-90" />
            </button>
          </div>

          <div className="p-2 border-b border-grid-border">
            <button
              onClick={handleNewSession}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-grid-gmcp/10 text-grid-gmcp hover:bg-grid-gmcp/20 transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span className="text-sm">{language === "zh" ? "新建对话" : "New Chat"}</span>
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {sortedSessions.map((session) => (
              <div
                key={session.id}
                className={`
                  group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors
                  ${session.id === currentSessionId ? "bg-grid-gmcp/15 text-grid-gmcp" : "hover:bg-grid-panel text-grid-text"}
                `}
                onClick={() => handleSelectSession(session.id)}
              >
                <MessageSquare className="w-4 h-4 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm truncate">{session.title}</p>
                  <p className="text-2xs text-grid-muted">
                    {new Date(session.updatedAt).toLocaleDateString(language === "zh" ? "zh-CN" : "en-US")}
                  </p>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDeleteSession(session.id);
                  }}
                  className="opacity-0 group-hover:opacity-100 p-1 rounded text-grid-muted hover:text-grid-error transition-all"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      {!showSidebar && (
        <button
          onClick={() => setShowSidebar(true)}
          className="flex-shrink-0 p-2 rounded-lg bg-grid-panel border border-grid-border hover:border-grid-border-bright transition-colors"
        >
          <History className="w-5 h-5 text-grid-muted" />
        </button>
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col panel overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-grid-border">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-grid-gmcp/20">
              <Database className="w-5 h-5 text-grid-gmcp" />
            </div>
            <div>
              <h2 className="font-medium text-grid-text">
                {language === "zh" ? "GMCP 数据认知助手" : "GMCP Data Cognition Assistant"}
              </h2>
              <p className="text-xs text-grid-muted">
                {language === "zh" ? "数据查询 · 拓扑分析 · 知识图谱 · 数字孪生" : "Data Query · Topology · Knowledge Graph · Digital Twin"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleClear}
              className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Quick Templates */}
        <div className="px-4 py-3 border-b border-grid-border">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs text-grid-muted mr-1">
              {language === "zh" ? "快捷提示：" : "Quick prompts:"}
            </span>
            {gmcpTemplates.map((template) => {
              const Icon = template.icon;
              return (
                <button
                  key={template.id}
                  onClick={() => handleTemplateSelect(template.prompt)}
                  className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-grid-bg text-grid-muted hover:text-grid-gmcp hover:bg-grid-gmcp/10 transition-colors text-xs"
                >
                  <Icon className="w-3.5 h-3.5" />
                  {language === "zh" ? template.labelZh : template.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          <AnimatePresence>
            {messages.filter((m) => m.role !== "system").map((message, index) => (
              <Message
                key={index}
                message={message}
                onCopy={handleCopy}
                onRetry={message.role === "assistant" && lastUserMessage ? handleRetry : undefined}
              />
            ))}
          </AnimatePresence>

          {isLoading && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex gap-4">
              <div className="flex-shrink-0 w-9 h-9 rounded-xl bg-grid-gmcp/20 flex items-center justify-center">
                <Bot className="w-5 h-5 text-grid-gmcp" />
              </div>
              <div className="flex-1 max-w-[75%]">
                <div className="inline-block px-4 py-3 rounded-2xl rounded-tl-md bg-grid-panel text-sm">
                  {streamingContent ? (
                    <p className="whitespace-pre-wrap break-words text-grid-text">
                      {streamingContent}
                      <span className="inline-block w-2 h-4 ml-0.5 bg-grid-gmcp animate-pulse" />
                    </p>
                  ) : (
                    <div className="flex items-center gap-2">
                      <Loader2 className="w-4 h-4 text-grid-gmcp animate-spin" />
                      <span className="text-grid-muted">
                        {language === "zh" ? "分析中..." : "Analyzing..."}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="p-4 border-t border-grid-border">
          <div className="flex items-end gap-3">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={language === "zh" ? "输入您的数据认知问题..." : "Ask about data cognition..."}
                className="
                  w-full px-4 py-3 pr-12 bg-grid-panel border border-grid-border rounded-xl
                  text-grid-text placeholder-grid-muted resize-none
                  focus:outline-none focus:border-grid-gmcp focus:ring-1 focus:ring-grid-gmcp/50
                  transition-colors
                "
                rows={2}
              />
              <button
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className={`
                  absolute right-3 bottom-3 p-2 rounded-lg transition-colors
                  ${input.trim() && !isLoading
                    ? "bg-grid-gmcp text-white hover:bg-grid-gmcp/80"
                    : "bg-grid-panel text-grid-muted cursor-not-allowed"}
                `}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
          <p className="text-2xs text-grid-dim mt-2">
            {language === "zh" ? "按 Enter 发送，Shift+Enter 换行" : "Press Enter to send, Shift+Enter for new line"}
          </p>
        </div>
      </div>
    </div>
  );
}

export default GMCPAIAssistant;
