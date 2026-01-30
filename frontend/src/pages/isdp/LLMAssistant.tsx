// ============================================
// Grid AutoPilot - ISDP LLM Assistant (Refactored)
// ============================================
// Design System: Electric Control Room v3.0
// Platform Color: ISDP Purple (#a78bfa)

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useDebouncedCallback } from "use-debounce";
import {
  Brain,
  Send,
  Trash2,
  Settings,
  FileText,
  Zap,
  Search,
  ChevronDown,
  Download,
} from "lucide-react";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import { useAppStore, useLLMConfigStore } from "../../stores";
import type { ChatMessage, LLMTemplate } from "../../types";
import { AnimatedGrid } from "../../components/effects";
import { useClickOutside } from "../../hooks";
import {
  Message,
  StreamingMessage,
  TemplateSelector,
  ProviderSelector,
  ChatSettings,
  SessionSidebar,
  mockTemplates,
  type LocalSession,
} from "../../components/llm-chat";

// ============================================
// Constants
// ============================================

const DEFAULT_USER_ID = "demo-user";
const LLM_STORAGE_KEY = "grid-llm-assistant-state";

// ============================================
// Types
// ============================================

interface PersistedState {
  sessions: LocalSession[];
  currentSessionId: string | null;
  provider: LLMProvider;
  model: string;
  systemPrompt?: string;
  temperature?: number;
  maxTokens?: number;
}

// ============================================
// Persistence Utilities
// ============================================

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

function saveState(state: PersistedState): void {
  try {
    localStorage.setItem(LLM_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage errors
  }
}

function generateSessionId(): string {
  return `session-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

function generateSessionTitle(messages: ChatMessage[]): string {
  const firstUserMsg = messages.find(m => m.role === "user");
  if (firstUserMsg) {
    const content = firstUserMsg.content.trim();
    return content.length > 30 ? content.substring(0, 30) + "..." : content;
  }
  return `对话 ${new Date().toLocaleDateString("zh-CN")}`;
}

// ============================================
// LLM Assistant Page
// ============================================

export function LLMAssistant(): JSX.Element {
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
  const createWelcomeMessage = useCallback((): ChatMessage => ({
    role: "assistant",
    content: language === "zh"
      ? "您好！我是 Grid AutoPilot AI 助手。我可以帮助您进行故障诊断、调度计划编排、票据生成等工作。请问有什么可以帮助您的？"
      : "Hello! I'm the Grid AutoPilot AI assistant. I can help you with fault diagnosis, scheduling plans, ticket generation, and more. How can I assist you today?",
    timestamp: new Date().toISOString(),
  }), [language]);

  // Create default session
  const createDefaultSession = useCallback((): LocalSession => ({
    id: generateSessionId(),
    title: language === "zh" ? "新对话" : "New Chat",
    messages: [createWelcomeMessage()],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  }), [language, createWelcomeMessage]);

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

  // Token usage tracking
  const [sessionUsage, setSessionUsage] = useState({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
  const [lastMessageUsage, setLastMessageUsage] = useState<{ promptTokens: number; completionTokens: number; totalTokens: number } | null>(null);

  // Chat settings state
  const [showSettings, setShowSettings] = useState(false);
  const [systemPrompt, setSystemPrompt] = useState(
    persistedState?.systemPrompt || defaultSettings.systemPrompt || (language === "zh"
      ? "你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
      : "You are a Grid AutoPilot dispatcher assistant, helping operators analyze and handle grid-related issues.")
  );
  const [temperature, setTemperature] = useState(persistedState?.temperature ?? defaultSettings.temperature ?? 0.7);
  const [maxTokens, setMaxTokens] = useState(persistedState?.maxTokens ?? defaultSettings.maxTokens ?? 4096);

  // Export and search state
  const [showExportMenu, setShowExportMenu] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [showSearch, setShowSearch] = useState(false);

  // Filter messages based on search query
  const filteredMessages = searchQuery.trim()
    ? messages.filter(m => m.content.toLowerCase().includes(searchQuery.toLowerCase()))
    : messages;

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const settingsRef = useRef<HTMLDivElement>(null);
  const exportRef = useRef<HTMLDivElement>(null);

  // Click outside handlers
  useClickOutside(settingsRef, () => setShowSettings(false), showSettings);
  useClickOutside(exportRef, () => setShowExportMenu(false), showExportMenu);

  // Debounced persist state
  const debouncedSaveState = useDebouncedCallback((state: PersistedState) => saveState(state), 300);

  // Persist state when it changes
  useEffect(() => {
    debouncedSaveState({
      sessions,
      currentSessionId,
      provider: selectedProvider,
      model: selectedModel,
      systemPrompt,
      temperature,
      maxTokens,
    });
  }, [sessions, currentSessionId, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens, debouncedSaveState]);

  // Auto scroll to bottom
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

  // Check Ollama status periodically
  useEffect(() => {
    if (selectedProvider !== "ollama") {
      setOllamaStatus("online");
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
    const interval = setInterval(checkStatus, 30000);
    return () => clearInterval(interval);
  }, [selectedProvider]);

  // Fetch available providers on mount
  useEffect(() => {
    fetchProviders().catch(() => {});
  }, [fetchProviders]);

  // Session management handlers
  const handleNewSession = useCallback(() => {
    const newSession = createDefaultSession();
    setSessions(prev => [newSession, ...prev]);
    setCurrentSessionId(newSession.id);
    setLastUserMessage(null);
    setSessionUsage({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
    setLastMessageUsage(null);
  }, [createDefaultSession]);

  const handleSelectSession = useCallback((sessionId: string) => {
    setCurrentSessionId(sessionId);
    setLastUserMessage(null);
    setSessionUsage({ totalPromptTokens: 0, totalCompletionTokens: 0, totalTokens: 0 });
    setLastMessageUsage(null);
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

  // Send message with streaming
  const handleSend = useCallback(async (retryMessage?: string) => {
    const messageContent = retryMessage || input.trim();
    if (!messageContent || isLoading) return;

    const userMessage: ChatMessage = {
      role: "user",
      content: messageContent,
      timestamp: new Date().toISOString(),
    };

    setLastUserMessage(messageContent);

    if (retryMessage) {
      setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg?.role === "assistant" && (lastMsg.content.includes("error") || lastMsg.content.includes("错误"))) {
          return prev.slice(0, -1);
        }
        return prev;
      });
    }

    setMessages((prev) => [...prev, userMessage]);
    if (!retryMessage) setInput("");
    setIsLoading(true);
    setStreamingContent("");

    const currentMessages = retryMessage
      ? messages.filter((_, i) => i < messages.length - 1)
      : messages;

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
        (chunk) => {
          setStreamingContent((prev) => prev + chunk);
        },
        (usage) => {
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
  }, [input, isLoading, messages, language, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens, setMessages]);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      const isInputFocused = target.tagName === "INPUT" || target.tagName === "TEXTAREA";

      if ((e.metaKey || e.ctrlKey) && e.key === "Enter" && isInputFocused) {
        e.preventDefault();
        handleSend();
        return;
      }

      if (isInputFocused) return;

      if ((e.metaKey || e.ctrlKey) && e.key === "n") {
        e.preventDefault();
        handleNewSession();
        return;
      }

      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        inputRef.current?.focus();
        return;
      }

      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === "s") {
        e.preventDefault();
        setShowSettings((prev) => !prev);
        return;
      }

      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === "e") {
        e.preventDefault();
        setShowExportMenu((prev) => !prev);
        return;
      }

      if ((e.metaKey || e.ctrlKey) && e.key === "f") {
        e.preventDefault();
        setShowSearch((prev) => !prev);
        return;
      }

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

  const handleTemplateSelect = useCallback((template: LLMTemplate) => {
    setInput(template.template);
    setShowTemplates(false);
    inputRef.current?.focus();
  }, []);

  const handleCopy = useCallback((content: string) => {
    navigator.clipboard.writeText(content);
  }, []);

  const handleClear = useCallback(() => {
    setSessions(prev => prev.map(session => {
      if (session.id === currentSessionId) {
        return {
          ...session,
          messages: [{
            role: "assistant" as const,
            content: language === "zh" ? "聊天已清空。有什么可以帮助您的？" : "Chat cleared. How can I help you?",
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

  const handleRetry = useCallback(() => {
    if (lastUserMessage && !isLoading) {
      handleSend(lastUserMessage);
    }
  }, [lastUserMessage, isLoading, handleSend]);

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

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="relative flex h-[calc(100vh-180px)] gap-4">
      {/* Background Effects - ISDP Purple Theme */}
      <AnimatedGrid className="!fixed" opacity={0.02} color="rgba(167, 139, 250, VAR)" animate={true} />
      <div className="fixed inset-0 pointer-events-none" style={{ background: "radial-gradient(ellipse 80% 50% at 50% -10%, rgba(167, 139, 250, 0.08), transparent 60%)" }} />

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
        <div className="absolute top-0 left-10 right-10 h-px" style={{ background: "linear-gradient(90deg, transparent, rgba(167, 139, 250, 0.3), transparent)" }} />

        {/* Chat Header */}
        <div className="relative flex items-center justify-between p-4 border-b border-grid-border/50">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl relative" style={{ background: "linear-gradient(135deg, rgba(167, 139, 250, 0.2) 0%, rgba(167, 139, 250, 0.1) 100%)", boxShadow: "0 0 20px rgba(167, 139, 250, 0.2)" }}>
              <Brain className="w-5 h-5 text-grid-isdp" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-medium text-grid-text font-display">
                  {language === "zh" ? "AI 调度助手" : "AI Scheduling Assistant"}
                </h2>
                {selectedProvider === "ollama" && (
                  <motion.span
                    className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-2xs ${
                      ollamaStatus === "online" ? "bg-grid-success/20 text-grid-success border border-grid-success/30" :
                      ollamaStatus === "offline" ? "bg-grid-error/20 text-grid-error border border-grid-error/30" :
                      "bg-grid-muted/20 text-grid-muted border border-grid-muted/30"
                    }`}
                    animate={ollamaStatus === "checking" ? { opacity: [0.5, 1, 0.5] } : {}}
                    transition={{ duration: 1, repeat: Infinity }}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${ollamaStatus === "online" ? "bg-grid-success" : ollamaStatus === "offline" ? "bg-grid-error" : "bg-grid-muted"}`} />
                    {ollamaStatus === "checking" ? "..." : ollamaStatus}
                  </motion.span>
                )}
              </div>
              <p className="text-xs text-grid-muted">{language === "zh" ? "多供应商 LLM 支持" : "Multi-provider LLM Support"}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Search Toggle */}
            <motion.button
              onClick={() => setShowSearch(!showSearch)}
              className="p-2 rounded-lg transition-colors"
              style={{ background: showSearch ? "rgba(167, 139, 250, 0.15)" : "transparent", border: showSearch ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent" }}
              whileHover={{ background: "rgba(167, 139, 250, 0.1)" }}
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
                style={{ background: showSettings ? "rgba(167, 139, 250, 0.15)" : "transparent", border: showSettings ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent" }}
                whileHover={{ background: "rgba(167, 139, 250, 0.1)" }}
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
              style={{ background: showTemplates ? "rgba(167, 139, 250, 0.15)" : "transparent", border: showTemplates ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent" }}
              whileHover={{ background: "rgba(167, 139, 250, 0.1)" }}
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
                style={{ background: showExportMenu ? "rgba(167, 139, 250, 0.15)" : "transparent", border: showExportMenu ? "1px solid rgba(167, 139, 250, 0.3)" : "1px solid transparent" }}
                whileHover={{ background: "rgba(167, 139, 250, 0.1)" }}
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
                    style={{ background: "linear-gradient(145deg, rgba(20, 28, 44, 0.98) 0%, rgba(14, 20, 32, 0.95) 100%)", backdropFilter: "blur(20px)", border: "1px solid rgba(48, 68, 100, 0.6)" }}
                  >
                    <div className="p-1">
                      {[
                        { format: "json" as const, label: "JSON", desc: language === "zh" ? "完整数据" : "Full data" },
                        { format: "md" as const, label: "Markdown", desc: language === "zh" ? "格式化文档" : "Formatted" },
                        { format: "txt" as const, label: "Text", desc: language === "zh" ? "纯文本" : "Plain text" },
                      ].map((option) => (
                        <motion.button
                          key={option.format}
                          onClick={() => { handleExport(option.format); setShowExportMenu(false); }}
                          className="w-full flex items-center gap-3 px-3 py-2 text-left rounded transition-colors"
                          whileHover={{ background: "rgba(167, 139, 250, 0.1)" }}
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
              whileHover={{ background: "rgba(255, 55, 90, 0.1)" }}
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
                  style={{ background: "rgba(5, 8, 15, 0.6)", border: "1px solid rgba(48, 68, 100, 0.5)" }}
                  autoFocus
                />
                {searchQuery && (
                  <button onClick={() => setSearchQuery("")} className="absolute right-3 top-1/2 -translate-y-1/2 text-grid-muted hover:text-grid-text">x</button>
                )}
              </div>
              {searchQuery && (
                <p className="text-2xs text-grid-muted mt-1.5">
                  {language === "zh" ? `找到 ${filteredMessages.filter(m => m.role !== "system").length} 条匹配消息` : `Found ${filteredMessages.filter(m => m.role !== "system").length} matching messages`}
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

          <AnimatePresence>
            {isLoading && (
              <StreamingMessage content={streamingContent} isThinking={!streamingContent} language={language} />
            )}
          </AnimatePresence>

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-5 border-t border-grid-border/50" style={{ background: "linear-gradient(to top, rgba(10, 14, 24, 0.8) 0%, transparent 100%)" }}>
          <div className="flex items-end gap-3">
            <div className="flex-1 relative group">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={language === "zh" ? "输入您的问题..." : "Type your message..."}
                className="w-full px-5 py-4 pr-14 rounded-2xl text-grid-text placeholder-grid-muted/70 resize-none focus:outline-none transition-all duration-300"
                style={{ background: "rgba(20, 28, 44, 0.8)", backdropFilter: "blur(12px)", border: "1px solid rgba(48, 68, 100, 0.6)" }}
                rows={2}
              />
              <motion.button
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className="absolute right-3 bottom-3 p-2.5 rounded-xl transition-all duration-200"
                style={{
                  background: input.trim() && !isLoading ? "linear-gradient(135deg, rgb(167, 139, 250) 0%, rgb(139, 92, 246) 100%)" : "rgba(48, 68, 100, 0.5)",
                  color: input.trim() && !isLoading ? "rgb(5, 8, 15)" : "rgb(60, 75, 100)",
                  boxShadow: input.trim() && !isLoading ? "0 0 20px rgba(167, 139, 250, 0.4)" : "none",
                }}
                whileHover={input.trim() && !isLoading ? { scale: 1.05, boxShadow: "0 0 30px rgba(167, 139, 250, 0.6)" } : {}}
                whileTap={input.trim() && !isLoading ? { scale: 0.95 } : {}}
              >
                <Send className="w-4 h-4" />
              </motion.button>
            </div>
          </div>
          <div className="flex items-center justify-between mt-3">
            <div className="flex items-center gap-4 text-2xs">
              {(sessionUsage.totalTokens > 0 || lastMessageUsage) && (
                <div className="flex items-center gap-2 text-grid-muted">
                  <Zap className="w-3 h-3 text-grid-isdp" />
                  {lastMessageUsage ? (
                    <span>
                      {lastMessageUsage.totalTokens.toLocaleString()} {language === "zh" ? "令牌" : "tokens"}
                      <span className="text-grid-dim ml-1">({lastMessageUsage.promptTokens}+ {lastMessageUsage.completionTokens}-)</span>
                    </span>
                  ) : sessionUsage.totalTokens > 0 && (
                    <span>{sessionUsage.totalTokens.toLocaleString()} {language === "zh" ? "令牌" : "tokens"}</span>
                  )}
                  {sessionUsage.totalTokens > 0 && lastMessageUsage && (
                    <span className="text-grid-dim border-l border-grid-border/50 pl-2 ml-1">S {sessionUsage.totalTokens.toLocaleString()}</span>
                  )}
                </div>
              )}
              <span className="text-grid-dim">{language === "zh" ? "AI 响应仅供参考" : "AI responses are for reference only"}</span>
            </div>
            <div className="flex items-center gap-3 text-2xs text-grid-dim">
              <span className="flex items-center gap-1">
                <kbd className="px-1.5 py-0.5 rounded text-grid-muted" style={{ background: "rgba(32, 45, 68, 0.5)", border: "1px solid rgba(48, 68, 100, 0.3)" }}>Cmd+N</kbd>
                {language === "zh" ? "新对话" : "New"}
              </span>
              <span className="flex items-center gap-1">
                <kbd className="px-1.5 py-0.5 rounded text-grid-muted" style={{ background: "rgba(32, 45, 68, 0.5)", border: "1px solid rgba(48, 68, 100, 0.3)" }}>Cmd+K</kbd>
                {language === "zh" ? "输入" : "Focus"}
              </span>
              <span className="flex items-center gap-1">
                <kbd className="px-1.5 py-0.5 rounded text-grid-muted" style={{ background: "rgba(32, 45, 68, 0.5)", border: "1px solid rgba(48, 68, 100, 0.3)" }}>Esc</kbd>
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
            style={{ background: "linear-gradient(145deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)", backdropFilter: "blur(20px)", border: "1px solid rgba(48, 68, 100, 0.5)", boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3)" }}
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-medium text-grid-text font-display">{language === "zh" ? "提示词模板" : "Prompt Templates"}</h3>
              <motion.button onClick={() => setShowTemplates(false)} className="p-1 rounded text-grid-muted hover:text-grid-text" whileHover={{ scale: 1.1 }} whileTap={{ scale: 0.9 }}>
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
