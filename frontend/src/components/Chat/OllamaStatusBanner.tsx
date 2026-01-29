/**
 * OllamaStatusBanner - Displays Ollama service status in chat interface
 *
 * Shows a banner when:
 * - Ollama is starting up
 * - Model is being pulled/downloaded
 * - An error occurred
 *
 * Automatically hides when service is ready.
 */

import { useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Loader2,
  AlertCircle,
  CheckCircle2,
  Download,
  Server,
  XCircle,
} from "lucide-react";
import { useChatStore } from "../../stores/chatStore";
import { useAppStore } from "../../stores/appStore";

export function OllamaStatusBanner() {
  const { language } = useAppStore();
  const isZh = language === "zh";

  const ollama = useChatStore((s) => s.ollama);
  const checkOllamaStatus = useChatStore((s) => s.checkOllamaStatus);

  // Check status on mount
  useEffect(() => {
    checkOllamaStatus();
  }, [checkOllamaStatus]);

  // Don't show banner when idle or ready
  if (ollama.status === "idle" || ollama.status === "ready") {
    return null;
  }

  const getStatusConfig = () => {
    switch (ollama.status) {
      case "checking":
        return {
          icon: Loader2,
          iconClass: "animate-spin text-grid-accent",
          bgClass: "bg-grid-accent/10 border-grid-accent/30",
          title: isZh ? "检查 AI 服务状态..." : "Checking AI service...",
          description: null,
        };
      case "starting":
        return {
          icon: Server,
          iconClass: "animate-pulse text-grid-accent",
          bgClass: "bg-grid-accent/10 border-grid-accent/30",
          title: isZh ? "正在启动 AI 服务" : "Starting AI service",
          description: isZh
            ? "首次启动可能需要几秒钟"
            : "First startup may take a few seconds",
        };
      case "pulling":
        return {
          icon: Download,
          iconClass: "animate-bounce text-grid-warning",
          bgClass: "bg-grid-warning/10 border-grid-warning/30",
          title: isZh
            ? `正在下载模型 ${ollama.currentModel || ""}`
            : `Downloading model ${ollama.currentModel || ""}`,
          description: ollama.progress
            ? `${Math.round(ollama.progress)}%`
            : isZh
              ? "这可能需要几分钟..."
              : "This may take a few minutes...",
        };
      case "error":
        return {
          icon: XCircle,
          iconClass: "text-grid-danger",
          bgClass: "bg-grid-danger/10 border-grid-danger/30",
          title: isZh ? "AI 服务启动失败" : "Failed to start AI service",
          description: ollama.message,
        };
      default:
        return null;
    }
  };

  const config = getStatusConfig();
  if (!config) return null;

  const Icon = config.icon;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        className={`
          mx-4 mb-4 p-4 rounded-xl border
          ${config.bgClass}
        `}
      >
        <div className="flex items-start gap-3">
          <div className="flex-shrink-0 mt-0.5">
            <Icon size={20} className={config.iconClass} />
          </div>
          <div className="flex-1 min-w-0">
            <h4 className="text-sm font-medium text-grid-text">
              {config.title}
            </h4>
            {config.description && (
              <p className="mt-1 text-xs text-grid-muted">
                {config.description}
              </p>
            )}

            {/* Progress bar for pulling */}
            {ollama.status === "pulling" && ollama.progress !== null && (
              <div className="mt-2 h-1.5 bg-grid-border rounded-full overflow-hidden">
                <motion.div
                  className="h-full bg-grid-warning rounded-full"
                  initial={{ width: 0 }}
                  animate={{ width: `${ollama.progress}%` }}
                  transition={{ duration: 0.3 }}
                />
              </div>
            )}

            {/* Error action */}
            {ollama.status === "error" && (
              <div className="mt-3 flex gap-2">
                <button
                  onClick={() => checkOllamaStatus()}
                  className="text-xs px-3 py-1.5 rounded-lg bg-grid-panel text-grid-text hover:bg-grid-elevated transition-colors"
                >
                  {isZh ? "重试" : "Retry"}
                </button>
                <a
                  href="https://ollama.ai"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs px-3 py-1.5 rounded-lg text-grid-muted hover:text-grid-text transition-colors"
                >
                  {isZh ? "安装 Ollama" : "Install Ollama"}
                </a>
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}

/**
 * Compact status indicator for header/toolbar
 */
export function OllamaStatusIndicator() {
  const ollama = useChatStore((s) => s.ollama);

  if (ollama.status === "idle") {
    return null;
  }

  const getIndicatorConfig = () => {
    switch (ollama.status) {
      case "ready":
        return {
          icon: CheckCircle2,
          className: "text-grid-success",
          title: "AI Ready",
        };
      case "checking":
      case "starting":
        return {
          icon: Loader2,
          className: "text-grid-accent animate-spin",
          title: "Starting...",
        };
      case "pulling":
        return {
          icon: Download,
          className: "text-grid-warning animate-bounce",
          title: `Downloading ${ollama.progress ? `${Math.round(ollama.progress)}%` : "..."}`,
        };
      case "error":
        return {
          icon: AlertCircle,
          className: "text-grid-danger",
          title: "Service Error",
        };
      default:
        return null;
    }
  };

  const config = getIndicatorConfig();
  if (!config) return null;

  const Icon = config.icon;

  return (
    <div className="flex items-center gap-1.5" title={config.title}>
      <Icon size={14} className={config.className} />
      {ollama.status === "pulling" && ollama.progress !== null && (
        <span className="text-xs text-grid-muted tabular-nums">
          {Math.round(ollama.progress)}%
        </span>
      )}
    </div>
  );
}

export default OllamaStatusBanner;
