// ============================================
// Grid AutoPilot - Floating Chat Card
// A draggable, resizable AI assistant card with
// performance optimizations for large message lists
// ============================================

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence, useDragControls } from "framer-motion";
import { Bot } from "lucide-react";
import { useAppStore } from "../../stores/appStore";
import { llmApi, type LLMProvider, type LLMProviderInfo } from "../../api/client";
import type { ChatMessage } from "../../types";
import { useMemoryMonitor } from "../../hooks/useMemoryMonitor";

// Import sub-components
import { ChatHeader } from "./parts/ChatHeader";
import { ChatSettings } from "./parts/ChatSettings";
import { ChatBody } from "./parts/ChatBody";
import { ChatInput } from "./parts/ChatInput";

// ============================================
// Storage Key & Memory Configuration
// ============================================

const FLOATING_CHAT_KEY = "grid-floating-chat-state";

/** Maximum messages to keep in memory */
const MAX_MESSAGES = 200;

/** Number of messages to keep when cleanup is triggered */
const CLEANUP_KEEP_COUNT = 100;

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

  // Model capabilities
  const [supportsVision, setSupportsVision] = useState(false);

  // Refs
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const settingsRef = useRef<HTMLDivElement>(null);

  // Memory cleanup function
  const cleanupMessages = useCallback(() => {
    setMessages((prev) => {
      if (prev.length > MAX_MESSAGES) {
        // Keep the most recent messages, preserving the welcome message if it exists
        const hasWelcomeMessage = prev[0]?.role === "assistant" && prev.length > CLEANUP_KEEP_COUNT;
        if (hasWelcomeMessage) {
          return [prev[0], ...prev.slice(-CLEANUP_KEEP_COUNT + 1)];
        }
        return prev.slice(-CLEANUP_KEEP_COUNT);
      }
      return prev;
    });
  }, []);

  // Memory monitoring - triggers cleanup when memory is high
  useMemoryMonitor({
    enabled: true,
    interval: 10000, // Check every 10 seconds
    warningThreshold: 75,
    criticalThreshold: 90,
    onWarning: () => {
      // On warning, clean up if we have many messages
      if (messages.length > MAX_MESSAGES * 0.8) {
        cleanupMessages();
      }
    },
    onCritical: () => {
      // On critical, force cleanup
      cleanupMessages();
    },
  });

  // Persist state
  useEffect(() => {
    // Don't persist if messages exceed a reasonable limit for storage
    const messagesToSave = messages.length > CLEANUP_KEEP_COUNT
      ? messages.slice(-CLEANUP_KEEP_COUNT)
      : messages;

    saveState({
      messages: messagesToSave,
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

  // Toggle settings with ref
  const handleToggleSettings = useCallback(() => {
    setShowSettings((prev) => !prev);
  }, []);

  // Card dimensions
  const cardWidth = isExpanded ? 480 : 360;
  const cardHeight = isExpanded ? 600 : 480;

  // Default position
  const defaultX = initialPosition?.x ?? (typeof window !== "undefined" ? window.innerWidth - cardWidth - 24 : 100);
  const defaultY = initialPosition?.y ?? (typeof window !== "undefined" ? window.innerHeight - cardHeight - 80 : 100);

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
          role="dialog"
          aria-label={isZh ? "AI助手聊天窗口" : "AI assistant chat window"}
        >
          <ChatHeader
            isMinimized={isMinimized}
            isExpanded={isExpanded}
            showSettings={showSettings}
            contextPlatform={contextPlatform}
            isZh={isZh}
            onToggleSettings={handleToggleSettings}
            onClear={handleClear}
            onToggleExpand={() => setIsExpanded(!isExpanded)}
            onToggleMinimize={() => setIsMinimized(!isMinimized)}
            onClose={onClose}
            onDragStart={(e) => dragControls.start(e)}
            onCapabilitiesLoaded={(vision) => setSupportsVision(vision)}
          />

          <ChatSettings
            showSettings={showSettings}
            isMinimized={isMinimized}
            isExpanded={isExpanded}
            isZh={isZh}
            selectedProvider={selectedProvider}
            selectedModel={selectedModel}
            providers={providers}
            systemPrompt={systemPrompt}
            temperature={temperature}
            onProviderChange={setSelectedProvider}
            onModelChange={setSelectedModel}
            onSystemPromptChange={setSystemPrompt}
            onTemperatureChange={setTemperature}
          />

          <ChatBody
            messages={messages}
            isMinimized={isMinimized}
            isExpanded={isExpanded}
            isLoading={isLoading}
            streamingContent={streamingContent}
            isZh={isZh}
          />

          <ChatInput
            value={input}
            isLoading={isLoading}
            isMinimized={isMinimized}
            isZh={isZh}
            supportsVision={supportsVision}
            onChange={setInput}
            onSend={handleSend}
          />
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
