// ============================================
// Grid AutoPilot - Floating Chat Card
// A draggable, resizable AI assistant card
// ============================================

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence, useDragControls } from "framer-motion";
import {
  Bot,
  User,
  Send,
  Loader2,
  Copy,
  Check,
  Settings,
  Minimize2,
  Maximize2,
  X,
  GripVertical,
  ChevronDown,
  Server,
  Cloud,
  Sparkles,
  RefreshCw,
  Trash2,
  MessageSquare,
} from "lucide-react";
import { useAppStore } from "../../stores/appStore";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import type { ChatMessage } from "../../types";

// ============================================
// Provider Display Config
// ============================================

const providerDisplayInfo: Record<LLMProvider, { name: string; nameZh: string; icon: typeof Server; color: string }> = {
  legacy: { name: "Local vLLM", nameZh: "本地vLLM", icon: Server, color: "text-grid-gmcp" },
  vllm: { name: "vLLM", nameZh: "vLLM服务", icon: Server, color: "text-grid-gmcp" },
  openai: { name: "OpenAI", nameZh: "OpenAI", icon: Cloud, color: "text-green-500" },
  anthropic: { name: "Anthropic", nameZh: "Anthropic", icon: Cloud, color: "text-orange-500" },
  azure_openai: { name: "Azure OpenAI", nameZh: "Azure OpenAI", icon: Cloud, color: "text-blue-500" },
  openai_compatible: { name: "Compatible API", nameZh: "兼容接口", icon: Cloud, color: "text-purple-500" },
  openrouter: { name: "OpenRouter", nameZh: "OpenRouter", icon: Cloud, color: "text-pink-500" },
  ollama: { name: "Ollama", nameZh: "Ollama", icon: Server, color: "text-grid-isdp" },
  deepseek: { name: "DeepSeek", nameZh: "深度求索", icon: Cloud, color: "text-blue-400" },
  kimi: { name: "Kimi", nameZh: "月之暗面", icon: Cloud, color: "text-violet-500" },
  minimax: { name: "MiniMax", nameZh: "MiniMax", icon: Cloud, color: "text-amber-500" },
};

// ============================================
// Storage Key
// ============================================

const FLOATING_CHAT_KEY = "grid-floating-chat-state";

interface FloatingChatState {
  messages: ChatMessage[];
  provider: LLMProvider;
  model: string;
  systemPrompt: string;
  temperature: number;
  maxTokens: number;
}

function loadState(): FloatingChatState | null {
  try {
    const stored = localStorage.getItem(FLOATING_CHAT_KEY);
    return stored ? JSON.parse(stored) : null;
  } catch {
    return null;
  }
}

function saveState(state: FloatingChatState) {
  try {
    localStorage.setItem(FLOATING_CHAT_KEY, JSON.stringify(state));
  } catch {
    // Ignore
  }
}

// ============================================
// Message Component
// ============================================

interface MessageProps {
  message: ChatMessage;
  isCompact?: boolean;
}

function Message({ message, isCompact }: MessageProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (message.role === "system") return null;

  return (
    <div className={`flex gap-2 ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`
          flex-shrink-0 rounded-lg flex items-center justify-center
          ${isCompact ? "w-6 h-6" : "w-8 h-8"}
          ${isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-grid-isdp/20 text-grid-isdp"}
        `}
      >
        {isUser ? <User className={isCompact ? "w-3 h-3" : "w-4 h-4"} /> : <Bot className={isCompact ? "w-3 h-3" : "w-4 h-4"} />}
      </div>
      <div className={`flex-1 max-w-[80%] ${isUser ? "text-right" : ""}`}>
        <div
          className={`
            inline-block px-3 py-2 rounded-xl text-xs
            ${isUser ? "bg-grid-accent/15 text-grid-text rounded-tr-sm" : "bg-grid-panel text-grid-text rounded-tl-sm"}
          `}
        >
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>
        {!isUser && (
          <button
            onClick={handleCopy}
            className="mt-0.5 p-1 rounded text-grid-muted hover:text-grid-text transition-colors"
          >
            {copied ? <Check className="w-3 h-3 text-grid-success" /> : <Copy className="w-3 h-3" />}
          </button>
        )}
      </div>
    </div>
  );
}

// ============================================
// Provider Dropdown
// ============================================

interface ProviderDropdownProps {
  selectedProvider: LLMProvider;
  selectedModel: string;
  providers: LLMProviderInfo[];
  onProviderChange: (provider: LLMProvider) => void;
  onModelChange: (model: string) => void;
  isCompact?: boolean;
}

function ProviderDropdown({
  selectedProvider,
  selectedModel,
  providers,
  onProviderChange,
  onModelChange,
  isCompact,
}: ProviderDropdownProps) {
  const { locale } = useAppStore();
  const isZh = locale.startsWith("zh");
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    if (isOpen) document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [isOpen]);

  const currentInfo = providerDisplayInfo[selectedProvider];
  const Icon = currentInfo?.icon || Server;

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`
          flex items-center gap-1.5 px-2 py-1 rounded-lg text-xs transition-colors
          ${isOpen ? "bg-grid-panel border-grid-accent" : "bg-grid-bg border-grid-border"}
          border hover:border-grid-border-bright
        `}
      >
        <Icon className={`w-3 h-3 ${currentInfo?.color}`} />
        {!isCompact && <span className="text-grid-text">{isZh ? currentInfo?.nameZh : currentInfo?.name}</span>}
        <ChevronDown className={`w-3 h-3 text-grid-muted transition-transform ${isOpen ? "rotate-180" : ""}`} />
      </button>

      {isOpen && (
        <div className="absolute top-full left-0 mt-1 w-56 bg-grid-panel border border-grid-border rounded-lg shadow-lg z-50 overflow-hidden">
          <div className="max-h-48 overflow-y-auto">
            {providers.map((provider) => {
              const info = providerDisplayInfo[provider.id];
              const ProviderIcon = info?.icon || Server;
              const isSelected = provider.id === selectedProvider;

              return (
                <div key={provider.id} className="border-b border-grid-border last:border-b-0">
                  <button
                    onClick={() => {
                      onProviderChange(provider.id);
                      if (provider.models.length > 0) {
                        onModelChange(provider.models[0].id);
                      }
                    }}
                    className={`
                      w-full flex items-center gap-2 px-3 py-2 text-left transition-colors
                      ${isSelected ? "bg-grid-accent/10" : "hover:bg-grid-bg"}
                    `}
                  >
                    <ProviderIcon className={`w-3.5 h-3.5 ${info?.color}`} />
                    <span className={`text-xs ${isSelected ? "text-grid-accent font-medium" : "text-grid-text"}`}>
                      {isZh ? info?.nameZh : info?.name}
                    </span>
                    {isSelected && <Check className="w-3 h-3 text-grid-accent ml-auto" />}
                  </button>

                  {isSelected && provider.models.length > 0 && (
                    <div className="bg-grid-bg/50 px-3 py-1.5 space-y-0.5">
                      {provider.models.slice(0, 5).map((model) => (
                        <button
                          key={model.id}
                          onClick={() => {
                            onModelChange(model.id);
                            setIsOpen(false);
                          }}
                          className={`
                            w-full flex items-center gap-1.5 px-2 py-1 rounded text-left text-2xs transition-colors
                            ${selectedModel === model.id ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"}
                          `}
                        >
                          <Sparkles className="w-2.5 h-2.5" />
                          <span className="flex-1 truncate">{model.name || model.id}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

// ============================================
// Floating Chat Card Component
// ============================================

interface FloatingChatCardProps {
  isOpen: boolean;
  onClose: () => void;
  initialPosition?: { x: number; y: number };
  contextPlatform?: "gmcp" | "isdp" | "fcds";
}

export function FloatingChatCard({ isOpen, onClose, initialPosition, contextPlatform }: FloatingChatCardProps) {
  const { locale } = useAppStore();
  const isZh = locale.startsWith("zh");
  const dragControls = useDragControls();

  // Load persisted state
  const persistedState = loadState();

  // State
  const [isMinimized, setIsMinimized] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>(
    persistedState?.messages || [
      {
        role: "assistant",
        content: isZh
          ? "您好！我是 AI 助手，有什么可以帮助您的？"
          : "Hello! I'm your AI assistant. How can I help you?",
        timestamp: new Date().toISOString(),
      },
    ]
  );
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [showSettings, setShowSettings] = useState(false);

  // Provider state
  const [selectedProvider, setSelectedProvider] = useState<LLMProvider>(persistedState?.provider || "ollama");
  const [selectedModel, setSelectedModel] = useState(persistedState?.model || "deepseek-r1:latest");
  const [providers, setProviders] = useState<LLMProviderInfo[]>([]);

  // Settings
  const [systemPrompt, setSystemPrompt] = useState(
    persistedState?.systemPrompt || (isZh ? "你是一个智能助手，帮助用户解答问题。" : "You are a helpful AI assistant.")
  );
  const [temperature, setTemperature] = useState(persistedState?.temperature ?? 0.7);
  const [maxTokens, setMaxTokens] = useState(persistedState?.maxTokens ?? 2048);

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const settingsRef = useRef<HTMLDivElement>(null);

  // Click outside for settings
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (settingsRef.current && !settingsRef.current.contains(e.target as Node)) {
        setShowSettings(false);
      }
    };
    if (showSettings) document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [showSettings]);

  // Auto scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Persist state
  useEffect(() => {
    saveState({
      messages,
      provider: selectedProvider,
      model: selectedModel,
      systemPrompt,
      temperature,
      maxTokens,
    });
  }, [messages, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens]);

  // Fetch providers
  useEffect(() => {
    const fetchProviders = async () => {
      try {
        const response = await llmApi.listProviders();
        if (response.providers) {
          setProviders(response.providers);
        }
      } catch {
        // Use defaults
      }
    };
    fetchProviders();
  }, []);

  // Send message
  const handleSend = useCallback(async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      role: "user",
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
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
          temperature,
          max_tokens: maxTokens,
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
              content: isZh
                ? `抱歉，发生错误：${error.message}`
                : `Sorry, an error occurred: ${error.message}`,
              timestamp: new Date().toISOString(),
            },
          ]);
          setIsLoading(false);
        }
      );
    } catch (error) {
      setStreamingContent("");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: isZh ? "无法连接到 AI 服务" : "Unable to connect to AI service",
          timestamp: new Date().toISOString(),
        },
      ]);
      setIsLoading(false);
    }
  }, [input, isLoading, messages, isZh, selectedProvider, selectedModel, systemPrompt, temperature, maxTokens]);

  // Handle key press
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Clear chat
  const handleClear = () => {
    setMessages([
      {
        role: "assistant",
        content: isZh ? "对话已清空，有什么可以帮助您的？" : "Chat cleared. How can I help you?",
        timestamp: new Date().toISOString(),
      },
    ]);
  };

  // Card dimensions
  const cardWidth = isExpanded ? 480 : 360;
  const cardHeight = isExpanded ? 600 : 480;

  // Default position
  const defaultX = initialPosition?.x ?? (typeof window !== "undefined" ? window.innerWidth - cardWidth - 24 : 100);
  const defaultY = initialPosition?.y ?? (typeof window !== "undefined" ? window.innerHeight - cardHeight - 80 : 100);

  // Platform context info
  const platformLabels: Record<string, { label: string; labelZh: string; color: string }> = {
    gmcp: { label: "Data Cognition", labelZh: "数据认知", color: "text-grid-gmcp" },
    isdp: { label: "Scheduling", labelZh: "智能调度", color: "text-grid-isdp" },
    fcds: { label: "Fault Response", labelZh: "故障处置", color: "text-grid-fcds" },
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          drag
          dragControls={dragControls}
          dragMomentum={false}
          dragElastic={0}
          initial={{ opacity: 0, scale: 0.95, x: defaultX, y: defaultY }}
          animate={{
            opacity: 1,
            scale: 1,
            width: isMinimized ? 280 : cardWidth,
            height: isMinimized ? 48 : cardHeight,
          }}
          exit={{ opacity: 0, scale: 0.95 }}
          transition={{ type: "spring", stiffness: 300, damping: 30 }}
          className="fixed z-50 bg-grid-surface/95 backdrop-blur-md border border-grid-border rounded-xl shadow-2xl overflow-hidden flex flex-col"
          style={{ x: defaultX, y: defaultY }}
        >
          {/* Header - Draggable */}
          <div
            className="flex items-center justify-between px-3 py-2 border-b border-grid-border bg-grid-panel/50 cursor-move"
            onPointerDown={(e) => dragControls.start(e)}
          >
            <div className="flex items-center gap-2">
              <GripVertical className="w-4 h-4 text-grid-muted" />
              <div className="p-1.5 rounded-lg bg-grid-isdp/20">
                <Bot className="w-4 h-4 text-grid-isdp" />
              </div>
              <div>
                <span className="text-sm font-medium text-grid-text">
                  {isZh ? "AI 助手" : "AI Assistant"}
                </span>
                {contextPlatform && !isMinimized && (
                  <span className={`text-2xs ml-2 ${platformLabels[contextPlatform]?.color}`}>
                    {isZh ? platformLabels[contextPlatform]?.labelZh : platformLabels[contextPlatform]?.label}
                  </span>
                )}
              </div>
            </div>

            <div className="flex items-center gap-1">
              {!isMinimized && (
                <>
                  <button
                    onClick={() => setShowSettings(!showSettings)}
                    className={`p-1.5 rounded-lg transition-colors ${
                      showSettings ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"
                    }`}
                    title={isZh ? "设置" : "Settings"}
                  >
                    <Settings className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={handleClear}
                    className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                    title={isZh ? "清空" : "Clear"}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => setIsExpanded(!isExpanded)}
                    className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                    title={isExpanded ? (isZh ? "缩小" : "Shrink") : (isZh ? "放大" : "Expand")}
                  >
                    {isExpanded ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
                  </button>
                </>
              )}
              <button
                onClick={() => setIsMinimized(!isMinimized)}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                title={isMinimized ? (isZh ? "展开" : "Expand") : (isZh ? "最小化" : "Minimize")}
              >
                {isMinimized ? <Maximize2 className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              </button>
              <button
                onClick={onClose}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-error hover:bg-grid-error/10 transition-colors"
                title={isZh ? "关闭" : "Close"}
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Settings Panel */}
          <AnimatePresence>
            {showSettings && !isMinimized && (
              <motion.div
                ref={settingsRef}
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                className="border-b border-grid-border bg-grid-bg/50 overflow-hidden"
              >
                <div className="p-3 space-y-3">
                  {/* Provider Selection */}
                  <div className="flex items-center justify-between">
                    <span className="text-2xs text-grid-muted">{isZh ? "模型" : "Model"}</span>
                    <ProviderDropdown
                      selectedProvider={selectedProvider}
                      selectedModel={selectedModel}
                      providers={providers}
                      onProviderChange={setSelectedProvider}
                      onModelChange={setSelectedModel}
                      isCompact={!isExpanded}
                    />
                  </div>

                  {/* Temperature */}
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-2xs text-grid-muted">{isZh ? "温度" : "Temperature"}</span>
                      <span className="text-2xs text-grid-text font-mono">{temperature.toFixed(1)}</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="2"
                      step="0.1"
                      value={temperature}
                      onChange={(e) => setTemperature(parseFloat(e.target.value))}
                      className="w-full h-1 bg-grid-bg rounded appearance-none cursor-pointer accent-grid-accent"
                    />
                  </div>

                  {/* System Prompt */}
                  <div>
                    <span className="text-2xs text-grid-muted block mb-1">{isZh ? "系统提示" : "System Prompt"}</span>
                    <textarea
                      value={systemPrompt}
                      onChange={(e) => setSystemPrompt(e.target.value)}
                      className="w-full px-2 py-1.5 bg-grid-panel border border-grid-border rounded text-xs text-grid-text resize-none focus:outline-none focus:border-grid-accent"
                      rows={2}
                    />
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Messages */}
          {!isMinimized && (
            <div className="flex-1 overflow-y-auto p-3 space-y-3">
              {messages.filter((m) => m.role !== "system").map((message, index) => (
                <Message key={index} message={message} isCompact={!isExpanded} />
              ))}

              {/* Loading/Streaming */}
              {isLoading && (
                <div className="flex gap-2">
                  <div className="w-6 h-6 rounded-lg bg-grid-isdp/20 flex items-center justify-center">
                    <Bot className="w-3 h-3 text-grid-isdp" />
                  </div>
                  <div className="flex-1 max-w-[80%]">
                    <div className="inline-block px-3 py-2 rounded-xl rounded-tl-sm bg-grid-panel text-xs">
                      {streamingContent ? (
                        <p className="whitespace-pre-wrap break-words text-grid-text">
                          {streamingContent}
                          <span className="inline-block w-1.5 h-3 ml-0.5 bg-grid-accent animate-pulse" />
                        </p>
                      ) : (
                        <div className="flex items-center gap-1.5">
                          <Loader2 className="w-3 h-3 text-grid-isdp animate-spin" />
                          <span className="text-grid-muted">{isZh ? "思考中..." : "Thinking..."}</span>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}

          {/* Input */}
          {!isMinimized && (
            <div className="p-3 border-t border-grid-border bg-grid-surface/80">
              <div className="relative">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyPress}
                  placeholder={isZh ? "输入问题..." : "Type your message..."}
                  className="w-full px-3 py-2 pr-10 bg-grid-panel border border-grid-border rounded-lg text-xs text-grid-text placeholder-grid-muted resize-none focus:outline-none focus:border-grid-accent"
                  rows={2}
                />
                <button
                  onClick={handleSend}
                  disabled={!input.trim() || isLoading}
                  className={`
                    absolute right-2 bottom-2 p-1.5 rounded-lg transition-colors
                    ${input.trim() && !isLoading
                      ? "bg-grid-accent text-grid-bg hover:bg-grid-accent-bright"
                      : "bg-grid-panel text-grid-muted cursor-not-allowed"
                    }
                  `}
                >
                  <Send className="w-3.5 h-3.5" />
                </button>
              </div>
              <div className="flex items-center justify-between mt-1.5">
                <span className="text-2xs text-grid-dim">
                  {isZh ? "Enter 发送" : "Enter to send"}
                </span>
                <span className="text-2xs text-grid-dim">
                  {isZh ? "AI 响应仅供参考" : "AI responses for reference"}
                </span>
              </div>
            </div>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ============================================
// Floating Chat Button Component
// ============================================

interface FloatingChatButtonProps {
  onClick: () => void;
  isActive?: boolean;
  platform?: "gmcp" | "isdp" | "fcds";
}

export function FloatingChatButton({ onClick, isActive, platform }: FloatingChatButtonProps) {
  const { locale } = useAppStore();
  const isZh = locale.startsWith("zh");

  const platformColors: Record<string, string> = {
    gmcp: "bg-grid-gmcp hover:bg-grid-gmcp/80",
    isdp: "bg-grid-isdp hover:bg-grid-isdp/80",
    fcds: "bg-grid-fcds hover:bg-grid-fcds/80",
  };

  const platformLabels: Record<string, { en: string; zh: string }> = {
    gmcp: { en: "GMCP Assistant", zh: "数据认知助手" },
    isdp: { en: "ISDP Assistant", zh: "智能调度助手" },
    fcds: { en: "FCDS Assistant", zh: "故障处置助手" },
  };

  return (
    <motion.button
      onClick={onClick}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      className={`
        fixed right-6 bottom-20 z-50 px-4 py-2.5 rounded-full flex items-center gap-2 shadow-lg transition-colors
        ${isActive
          ? "bg-grid-accent text-grid-bg"
          : platform
            ? `${platformColors[platform]} text-white`
            : "bg-grid-panel text-grid-accent hover:bg-grid-elevated"
        }
      `}
      title={platform ? (isZh ? platformLabels[platform]?.zh : platformLabels[platform]?.en) : (isZh ? "AI 助手" : "AI Assistant")}
    >
      <Bot className="w-5 h-5" />
      <span className="text-sm font-medium">
        {platform ? (isZh ? platformLabels[platform]?.zh : platformLabels[platform]?.en) : (isZh ? "AI 助手" : "AI Assistant")}
      </span>
    </motion.button>
  );
}

export default FloatingChatCard;
