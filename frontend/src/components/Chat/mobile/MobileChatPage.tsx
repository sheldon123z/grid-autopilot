/**
 * MobileChatPage - 移动端全屏对话页面
 *
 * 替代桌面端的 GlobalChatSidebar，提供原生移动端对话体验
 * 特性：
 * - 全屏布局，底部固定输入框
 * - 顶部导航栏带返回按钮
 * - 虚拟键盘自适应
 * - 支持下拉刷新加载历史
 * - Agent Mode 切换
 */

import { useState, useRef, useCallback, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence, PanInfo } from "framer-motion";
import {
  ArrowLeft,
  MoreVertical,
  MessageSquare,
  Bot,
  Settings2,
  Trash2,
  RefreshCw,
  ChevronDown,
  Sparkles,
  Send,
  Paperclip,
  Mic,
  Square,
  Loader2,
} from "lucide-react";
import { useChatStore } from "../../../stores/chatStore";
import { useAppStore } from "../../../stores/appStore";
import { VirtualChatMessageList } from "../VirtualChatMessageList";
import { MobileChatSessionDrawer } from "./MobileChatSessionDrawer";
import { MobileAgentModePanel } from "./MobileAgentModePanel";

// ============================================
// Types
// ============================================

interface MobileChatPageProps {
  /** 返回按钮回调，默认 navigate(-1) */
  onBack?: () => void;
  /** 平台上下文，影响 AI 助手行为 */
  platform?: "gmcp" | "isdp" | "fcds";
  /** 是否作为独立路由页面 */
  standalone?: boolean;
}

// ============================================
// Platform Configuration
// ============================================

const platformConfig = {
  gmcp: {
    name: "数据认知助手",
    nameEn: "GMCP Assistant",
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
    borderColor: "border-grid-gmcp/30",
  },
  isdp: {
    name: "智能调度助手",
    nameEn: "ISDP Assistant",
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
    borderColor: "border-grid-isdp/30",
  },
  fcds: {
    name: "故障处置助手",
    nameEn: "FCDS Assistant",
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
    borderColor: "border-grid-fcds/30",
  },
};

// ============================================
// Mobile Chat Header
// ============================================

interface MobileChatHeaderProps {
  title: string;
  subtitle?: string;
  platform?: "gmcp" | "isdp" | "fcds";
  agentMode: boolean;
  onBack: () => void;
  onSessionsClick: () => void;
  onMenuClick: () => void;
  onAgentModeToggle: () => void;
}

function MobileChatHeader({
  title,
  subtitle,
  platform,
  agentMode,
  onBack,
  onSessionsClick,
  onMenuClick,
  onAgentModeToggle,
}: MobileChatHeaderProps) {
  const config = platform ? platformConfig[platform] : null;

  return (
    <header
      className={`
        sticky top-0 z-30
        bg-grid-surface/95 backdrop-blur-xl
        border-b border-grid-border/60
        safe-area-inset-top
      `}
    >
      <div className="flex items-center h-14 px-2">
        {/* Back Button */}
        <button
          onClick={onBack}
          className="p-2 -ml-1 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel/60"
          aria-label="返回"
        >
          <ArrowLeft size={24} />
        </button>

        {/* Title Section */}
        <button
          onClick={onSessionsClick}
          className="flex-1 flex items-center gap-2 px-2 min-w-0"
        >
          <div
            className={`
              w-10 h-10 rounded-xl flex items-center justify-center
              ${config ? config.bgColor : "bg-grid-accent/10"}
            `}
          >
            <Bot
              size={20}
              className={config ? config.color : "text-grid-accent"}
            />
          </div>
          <div className="flex-1 min-w-0 text-left">
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold text-grid-text truncate">
                {title}
              </h1>
              <ChevronDown size={16} className="text-grid-muted flex-shrink-0" />
            </div>
            {subtitle && (
              <p className="text-xs text-grid-muted truncate">{subtitle}</p>
            )}
          </div>
        </button>

        {/* Agent Mode Toggle */}
        <button
          onClick={onAgentModeToggle}
          className={`
            p-2 rounded-xl transition-colors
            ${agentMode
              ? "text-grid-accent bg-grid-accent/10"
              : "text-grid-muted active:text-grid-text active:bg-grid-panel/60"
            }
          `}
          aria-label={agentMode ? "关闭 Agent 模式" : "开启 Agent 模式"}
        >
          <Sparkles size={22} />
        </button>

        {/* Menu Button */}
        <button
          onClick={onMenuClick}
          className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel/60"
          aria-label="更多选项"
        >
          <MoreVertical size={22} />
        </button>
      </div>
    </header>
  );
}

// ============================================
// Mobile Chat Input
// ============================================

interface MobileChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  onStop?: () => void;
  isLoading: boolean;
  isStreaming: boolean;
  agentMode: boolean;
  placeholder?: string;
}

function MobileChatInput({
  value,
  onChange,
  onSend,
  onStop,
  isLoading,
  isStreaming,
  agentMode,
  placeholder = "输入消息...",
}: MobileChatInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [isFocused, setIsFocused] = useState(false);

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.min(textarea.scrollHeight, 120)}px`;
    }
  }, [value]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  const handleSendOrStop = () => {
    if (isStreaming && onStop) {
      onStop();
    } else {
      onSend();
    }
  };

  return (
    <div
      className={`
        sticky bottom-0 z-20
        bg-grid-surface/95 backdrop-blur-xl
        border-t border-grid-border/60
        safe-area-inset-bottom
        transition-all duration-200
      `}
    >
      {/* Agent Mode Indicator */}
      {agentMode && (
        <div className="flex items-center gap-2 px-4 py-2 bg-grid-accent/5 border-b border-grid-accent/20">
          <Sparkles size={14} className="text-grid-accent" />
          <span className="text-xs text-grid-accent font-medium">
            Agent 模式已启用 - 多步骤任务自动执行
          </span>
        </div>
      )}

      <div className="p-3">
        <div
          className={`
            flex items-end gap-2 p-2 rounded-2xl
            bg-grid-panel border
            transition-colors duration-200
            ${isFocused ? "border-grid-accent/50" : "border-grid-border"}
          `}
        >
          {/* Attachment Button */}
          <button
            className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-bg/60"
            aria-label="添加附件"
          >
            <Paperclip size={20} />
          </button>

          {/* Input */}
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setIsFocused(false)}
            placeholder={placeholder}
            rows={1}
            className={`
              flex-1 py-2 px-1 bg-transparent
              text-base text-grid-text placeholder-grid-muted
              resize-none outline-none
              max-h-[120px]
            `}
            style={{ fontSize: "16px" }} // Prevent iOS zoom
            disabled={isLoading && !isStreaming}
          />

          {/* Voice Button (when empty) */}
          {!value.trim() && !isStreaming && (
            <button
              className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-bg/60"
              aria-label="语音输入"
            >
              <Mic size={20} />
            </button>
          )}

          {/* Send/Stop Button */}
          <button
            onClick={handleSendOrStop}
            disabled={(!value.trim() && !isStreaming) || (isLoading && !isStreaming)}
            className={`
              p-2.5 rounded-xl transition-all
              ${isStreaming
                ? "bg-grid-danger text-white"
                : value.trim()
                  ? "bg-grid-accent text-grid-bg"
                  : "bg-grid-border text-grid-muted"
              }
              disabled:opacity-50 disabled:cursor-not-allowed
            `}
            aria-label={isStreaming ? "停止生成" : "发送消息"}
          >
            {isStreaming ? (
              <Square size={20} />
            ) : isLoading ? (
              <Loader2 size={20} className="animate-spin" />
            ) : (
              <Send size={20} />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================
// Mobile Chat Menu Sheet
// ============================================

interface MobileChatMenuSheetProps {
  isOpen: boolean;
  onClose: () => void;
  onClearChat: () => void;
  onOpenSettings: () => void;
  onNewChat: () => void;
}

function MobileChatMenuSheet({
  isOpen,
  onClose,
  onClearChat,
  onOpenSettings,
  onNewChat,
}: MobileChatMenuSheetProps) {
  const handleClear = () => {
    onClearChat();
    onClose();
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/50 z-40"
          />

          {/* Menu Sheet */}
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            className={`
              fixed bottom-0 left-0 right-0 z-50
              bg-grid-surface rounded-t-3xl
              border-t border-grid-border/60
              safe-area-inset-bottom
            `}
          >
            {/* Handle */}
            <div className="flex justify-center py-3">
              <div className="w-10 h-1 bg-grid-border rounded-full" />
            </div>

            {/* Menu Items */}
            <div className="px-4 pb-4 space-y-1">
              <button
                onClick={() => {
                  onNewChat();
                  onClose();
                }}
                className="flex items-center gap-4 w-full p-4 rounded-xl text-grid-text active:bg-grid-panel"
              >
                <MessageSquare size={22} className="text-grid-accent" />
                <span className="text-base font-medium">新建对话</span>
              </button>

              <button
                onClick={handleClear}
                className="flex items-center gap-4 w-full p-4 rounded-xl text-grid-text active:bg-grid-panel"
              >
                <Trash2 size={22} className="text-grid-muted" />
                <span className="text-base font-medium">清空当前对话</span>
              </button>

              <button
                onClick={() => {
                  onOpenSettings();
                  onClose();
                }}
                className="flex items-center gap-4 w-full p-4 rounded-xl text-grid-text active:bg-grid-panel"
              >
                <Settings2 size={22} className="text-grid-muted" />
                <span className="text-base font-medium">对话设置</span>
              </button>
            </div>

            {/* Cancel Button */}
            <div className="px-4 pb-4">
              <button
                onClick={onClose}
                className="w-full p-4 rounded-xl bg-grid-panel text-grid-muted font-medium active:bg-grid-elevated"
              >
                取消
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

// ============================================
// Pull to Refresh Indicator
// ============================================

interface PullToRefreshProps {
  isPulling: boolean;
  isRefreshing: boolean;
  pullProgress: number;
}

function PullToRefreshIndicator({
  isPulling,
  isRefreshing,
  pullProgress,
}: PullToRefreshProps) {
  if (!isPulling && !isRefreshing) return null;

  return (
    <div
      className={`
        absolute top-0 left-0 right-0 flex justify-center py-4
        transition-opacity duration-200
        ${isPulling || isRefreshing ? "opacity-100" : "opacity-0"}
      `}
      style={{
        transform: `translateY(${Math.min(pullProgress * 60, 60)}px)`,
      }}
    >
      <div
        className={`
          w-8 h-8 rounded-full bg-grid-panel border border-grid-border
          flex items-center justify-center
        `}
      >
        <RefreshCw
          size={18}
          className={`
            text-grid-accent
            ${isRefreshing ? "animate-spin" : ""}
          `}
          style={{
            transform: isRefreshing
              ? undefined
              : `rotate(${pullProgress * 360}deg)`,
          }}
        />
      </div>
    </div>
  );
}

// ============================================
// Main MobileChatPage Component
// ============================================

export function MobileChatPage({
  onBack,
  platform,
  standalone: _standalone = true,
}: MobileChatPageProps) {
  const navigate = useNavigate();
  const { language } = useAppStore();
  const isZh = language === "zh";

  // Chat Store
  const sessions = useChatStore((s) => s.sessions);
  const activeSessionId = useChatStore((s) => s.activeSessionId);
  const messages = useChatStore((s) => s.messages);
  const isLoading = useChatStore((s) => s.isLoading);
  const streamingMessageId = useChatStore((s) => s.streamingMessageId);
  const sendMessage = useChatStore((s) => s.sendMessage);
  const createSession = useChatStore((s) => s.createSession);
  const loadMessages = useChatStore((s) => s.loadMessages);

  // Local State
  const [input, setInput] = useState("");
  const [agentMode, setAgentMode] = useState(false);
  const [showSessionDrawer, setShowSessionDrawer] = useState(false);
  const [showMenuSheet, setShowMenuSheet] = useState(false);
  const [showAgentPanel, setShowAgentPanel] = useState(false);

  // Pull to Refresh
  const [isPulling, setIsPulling] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [pullProgress, setPullProgress] = useState(0);

  // Get current session
  const activeSession = sessions.find((s) => s.id === activeSessionId);
  const config = platform ? platformConfig[platform] : null;

  // Title
  const title = activeSession?.title || (config
    ? (isZh ? config.name : config.nameEn)
    : (isZh ? "AI 助手" : "AI Assistant"));

  // Handlers
  const handleBack = useCallback(() => {
    if (onBack) {
      onBack();
    } else {
      navigate(-1);
    }
  }, [onBack, navigate]);

  const handleSend = useCallback(async () => {
    if (!input.trim() || isLoading) return;
    const content = input.trim();
    setInput("");
    await sendMessage(content, activeSessionId || undefined);
  }, [input, isLoading, sendMessage, activeSessionId]);

  const handleStop = useCallback(() => {
    // TODO: Implement streaming stop
  }, []);

  const handleNewChat = useCallback(() => {
    createSession(
      platform
        ? (isZh ? platformConfig[platform].name : platformConfig[platform].nameEn)
        : undefined
    );
  }, [createSession, platform, isZh]);

  const handleClearChat = useCallback(() => {
    if (activeSessionId) {
      // Reload messages to refresh the chat (no clearMessages method in store)
      loadMessages(activeSessionId);
    }
  }, [activeSessionId, loadMessages]);

  const handleAgentModeToggle = useCallback(() => {
    if (agentMode) {
      setAgentMode(false);
    } else {
      setShowAgentPanel(true);
    }
  }, [agentMode]);

  // Pull to refresh handler
  const handlePanEnd = useCallback(
    async (_event: MouseEvent | TouchEvent | PointerEvent, _info: PanInfo) => {
      if (isPulling && pullProgress >= 1) {
        setIsRefreshing(true);
        // Simulate refresh - replace with actual data fetch
        await new Promise((resolve) => setTimeout(resolve, 1000));
        setIsRefreshing(false);
      }
      setIsPulling(false);
      setPullProgress(0);
    },
    [isPulling, pullProgress]
  );

  return (
    <div className="flex flex-col h-screen bg-grid-bg">
      {/* Header */}
      <MobileChatHeader
        title={title}
        subtitle={activeSession ? `${(activeSessionId ? messages[activeSessionId]?.length : 0) || 0} 条消息` : undefined}
        platform={platform}
        agentMode={agentMode}
        onBack={handleBack}
        onSessionsClick={() => setShowSessionDrawer(true)}
        onMenuClick={() => setShowMenuSheet(true)}
        onAgentModeToggle={handleAgentModeToggle}
      />

      {/* Message List */}
      <motion.div
        className="flex-1 overflow-hidden relative"
        onPan={(_, info) => {
          if (info.offset.y > 0 && info.point.y < 100) {
            setIsPulling(true);
            setPullProgress(Math.min(info.offset.y / 80, 1));
          }
        }}
        onPanEnd={handlePanEnd}
      >
        <PullToRefreshIndicator
          isPulling={isPulling}
          isRefreshing={isRefreshing}
          pullProgress={pullProgress}
        />

        <VirtualChatMessageList
          messages={activeSessionId ? (messages[activeSessionId] || []) : []}
          isLoading={isLoading}
          streamingContent={
            streamingMessageId
              ? messages[activeSessionId || ""]?.find((m) => m.id === streamingMessageId)?.content
              : undefined
          }
          isCompact={true}
        />
      </motion.div>

      {/* Input */}
      <MobileChatInput
        value={input}
        onChange={setInput}
        onSend={handleSend}
        onStop={handleStop}
        isLoading={isLoading}
        isStreaming={!!streamingMessageId}
        agentMode={agentMode}
        placeholder={
          agentMode
            ? (isZh ? "描述你的任务..." : "Describe your task...")
            : (isZh ? "输入消息..." : "Type a message...")
        }
      />

      {/* Session Drawer */}
      <MobileChatSessionDrawer
        isOpen={showSessionDrawer}
        onClose={() => setShowSessionDrawer(false)}
        onSelectSession={(id) => {
          useChatStore.getState().setActiveSession(id);
          setShowSessionDrawer(false);
        }}
      />

      {/* Menu Sheet */}
      <MobileChatMenuSheet
        isOpen={showMenuSheet}
        onClose={() => setShowMenuSheet(false)}
        onClearChat={handleClearChat}
        onOpenSettings={() => {
          // TODO: Navigate to chat settings
        }}
        onNewChat={handleNewChat}
      />

      {/* Agent Mode Panel */}
      <MobileAgentModePanel
        isOpen={showAgentPanel}
        agentMode={agentMode}
        onToggle={(enabled) => {
          setAgentMode(enabled);
          if (!enabled) {
            setShowAgentPanel(false);
          }
        }}
        onClose={() => setShowAgentPanel(false)}
      />
    </div>
  );
}

export default MobileChatPage;
