import { Settings, Minimize2, Maximize2, X, GripVertical, Bot, Trash2, ChevronDown, ExternalLink } from "lucide-react";
import { ModelCapabilities } from "./ModelCapabilities";

interface ChatHeaderProps {
  isMinimized: boolean;
  isExpanded: boolean;
  showSettings: boolean;
  contextPlatform?: "gmcp" | "isdp" | "fcds";
  isZh: boolean;
  onToggleSettings: () => void;
  onClear: () => void;
  onToggleExpand: () => void;
  onToggleMinimize: () => void;
  onClose: () => void;
  onDragStart: (e: React.PointerEvent) => void;
  /** Optional callback to open full-featured chat page */
  onOpenFullVersion?: () => void;
  /** Callback when model capabilities are loaded */
  onCapabilitiesLoaded?: (supportsVision: boolean) => void;
}

export function ChatHeader({
  isMinimized,
  isExpanded,
  showSettings,
  contextPlatform,
  isZh,
  onToggleSettings,
  onClear,
  onToggleExpand,
  onToggleMinimize,
  onClose,
  onDragStart,
  onOpenFullVersion,
  onCapabilitiesLoaded,
}: ChatHeaderProps) {
  const platformLabels: Record<string, { label: string; labelZh: string; color: string }> = {
    gmcp: { label: "Data Cognition", labelZh: "数据认知", color: "text-grid-gmcp" },
    isdp: { label: "Scheduling", labelZh: "智能调度", color: "text-grid-isdp" },
    fcds: { label: "Fault Response", labelZh: "故障处置", color: "text-grid-fcds" },
  };

  const handleKeyDown = (e: React.KeyboardEvent, action: () => void) => {
    // Activate on Enter or Space
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      action();
    }
    // Close on Escape
    if (e.key === "Escape") {
      onClose();
    }
  };

  const titleId = "chat-header-title";
  const contextId = "chat-header-context";

  return (
    <header
      className="flex items-center justify-between px-3 py-2 border-b border-grid-border bg-grid-panel/50 cursor-move"
      onPointerDown={onDragStart}
      role="banner"
      aria-labelledby={titleId}
    >
      <div className="flex items-center gap-2">
        <GripVertical
          className="w-4 h-4 text-grid-muted"
          aria-label={isZh ? "拖动手柄" : "Drag handle"}
          role="img"
        />
        <div className="p-1.5 rounded-lg bg-grid-isdp/20" aria-hidden="true">
          <Bot className="w-4 h-4 text-grid-isdp" />
        </div>
        <div>
          <h1 id={titleId} className="text-sm font-medium text-grid-text">
            {isZh ? "AI 助手" : "AI Assistant"}
          </h1>
          {contextPlatform && !isMinimized && (
            <span
              id={contextId}
              className={`text-2xs ml-2 ${platformLabels[contextPlatform]?.color}`}
              role="status"
              aria-label={isZh ? "当前上下文" : "Current context"}
            >
              {isZh ? platformLabels[contextPlatform]?.labelZh : platformLabels[contextPlatform]?.label}
            </span>
          )}
        </div>
        {/* Model capabilities indicator */}
        {!isMinimized && (
          <ModelCapabilities
            compact
            isZh={isZh}
            className="ml-2"
            onCapabilitiesLoaded={(caps) => {
              if (caps && onCapabilitiesLoaded) {
                onCapabilitiesLoaded(caps.capabilities.vision);
              }
            }}
          />
        )}
      </div>

      <nav className="flex items-center gap-1" role="toolbar" aria-label={isZh ? "聊天控制" : "Chat controls"}>
        {!isMinimized && (
          <>
            <button
              onClick={onToggleSettings}
              onKeyDown={(e) => handleKeyDown(e, onToggleSettings)}
              className={`p-1.5 rounded-lg transition-colors focus:outline-none focus:ring-2 focus:ring-grid-accent/50 ${
                showSettings ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"
              }`}
              title={isZh ? "打开设置 (S)" : "Open settings (S)"}
              aria-label={isZh ? "设置" : "Settings"}
              aria-pressed={showSettings}
              aria-keyshortcuts="s"
              type="button"
            >
              <Settings className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
            <button
              onClick={onClear}
              onKeyDown={(e) => handleKeyDown(e, onClear)}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
              title={isZh ? "清空对话历史" : "Clear chat history"}
              aria-label={isZh ? "清空对话" : "Clear chat"}
              type="button"
            >
              <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
            </button>
            <button
              onClick={onToggleExpand}
              onKeyDown={(e) => handleKeyDown(e, onToggleExpand)}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
              title={isExpanded ? (isZh ? "缩小窗口" : "Shrink window") : (isZh ? "放大窗口" : "Expand window")}
              aria-label={isExpanded ? (isZh ? "缩小" : "Shrink") : (isZh ? "放大" : "Expand")}
              aria-pressed={isExpanded}
              type="button"
            >
              {isExpanded ? <Minimize2 className="w-3.5 h-3.5" aria-hidden="true" /> : <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" />}
            </button>
            {onOpenFullVersion && (
              <button
                onClick={onOpenFullVersion}
                onKeyDown={(e) => handleKeyDown(e, onOpenFullVersion)}
                className="p-1.5 rounded-lg text-cyan-400 hover:text-cyan-300 hover:bg-cyan-500/20 transition-colors focus:outline-none focus:ring-2 focus:ring-cyan-500/50"
                title={isZh ? "打开完整版" : "Open full version"}
                aria-label={isZh ? "打开完整版聊天" : "Open full chat"}
                type="button"
              >
                <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
              </button>
            )}
          </>
        )}
        <button
          onClick={onToggleMinimize}
          onKeyDown={(e) => handleKeyDown(e, onToggleMinimize)}
          className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
          title={isMinimized ? (isZh ? "展开聊天" : "Expand chat") : (isZh ? "最小化聊天" : "Minimize chat")}
          aria-label={isMinimized ? (isZh ? "展开" : "Expand") : (isZh ? "最小化" : "Minimize")}
          aria-pressed={isMinimized}
          type="button"
        >
          {isMinimized ? <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" /> : <ChevronDown className="w-3.5 h-3.5" aria-hidden="true" />}
        </button>
        <button
          onClick={onClose}
          onKeyDown={(e) => handleKeyDown(e, onClose)}
          className="p-1.5 rounded-lg text-grid-muted hover:text-grid-error hover:bg-grid-error/10 transition-colors focus:outline-none focus:ring-2 focus:ring-grid-error/50"
          title={isZh ? "关闭聊天 (Escape)" : "Close chat (Escape)"}
          aria-label={isZh ? "关闭" : "Close"}
          aria-keyshortcuts="Escape"
          type="button"
        >
          <X className="w-3.5 h-3.5" aria-hidden="true" />
        </button>
      </nav>
    </header>
  );
}