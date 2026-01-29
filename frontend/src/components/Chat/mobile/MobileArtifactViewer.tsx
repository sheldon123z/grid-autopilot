/**
 * MobileArtifactViewer - 移动端 Artifact 全屏查看器
 *
 * 替代固定宽度的 ArtifactPane，提供移动端优化的 Artifact 查看体验
 * 特性：
 * - 全屏模态框
 * - 支持缩放手势 (图片/图表)
 * - 代码块水平滚动
 * - 底部操作栏 (复制/下载/分享)
 * - 支持横屏显示
 */

import { useState, useCallback, useRef } from "react";
import { motion, AnimatePresence, PanInfo } from "framer-motion";
import {
  X,
  Copy,
  Download,
  Share2,
  Check,
  ExternalLink,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Code,
  FileJson,
  FileText,
  BarChart3,
  Image,
  Table,
  Network,
} from "lucide-react";
import type { Artifact } from "../../../stores/artifactStore";
import { ArtifactRenderer } from "../../ArtifactPane/ArtifactRenderer";
import { useAppStore } from "../../../stores/appStore";

// ============================================
// Types
// ============================================

interface MobileArtifactViewerProps {
  artifact: Artifact | null;
  isOpen: boolean;
  onClose: () => void;
  onNavigate?: (direction: "prev" | "next") => void;
  canGoBack?: boolean;
  canGoForward?: boolean;
}

// ============================================
// Type Icons
// ============================================

const typeIcons: Record<string, React.ElementType> = {
  code: Code,
  json: FileJson,
  markdown: FileText,
  chart: BarChart3,
  image: Image,
  table: Table,
  topology: Network,
  svg: Image,
};

// ============================================
// Mobile Artifact Header
// ============================================

interface MobileArtifactHeaderProps {
  artifact: Artifact;
  onClose: () => void;
  onNavigate?: (direction: "prev" | "next") => void;
  canGoBack?: boolean;
  canGoForward?: boolean;
}

function MobileArtifactHeader({
  artifact,
  onClose,
  onNavigate,
  canGoBack,
  canGoForward,
}: MobileArtifactHeaderProps) {
  const TypeIcon = typeIcons[artifact.type] || FileText;

  return (
    <header
      className={`
        sticky top-0 z-10
        bg-grid-surface/95 backdrop-blur-xl
        border-b border-grid-border/60
        safe-area-inset-top
      `}
    >
      <div className="flex items-center h-14 px-2">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="p-2 -ml-1 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel/60"
          aria-label="关闭"
        >
          <X size={24} />
        </button>

        {/* Navigation */}
        {onNavigate && (
          <div className="flex items-center gap-1 ml-1">
            <button
              onClick={() => onNavigate("prev")}
              disabled={!canGoBack}
              className={`
                p-1.5 rounded-lg
                ${canGoBack
                  ? "text-grid-muted active:text-grid-text active:bg-grid-panel/60"
                  : "text-grid-dim cursor-not-allowed"
                }
              `}
              aria-label="上一个"
            >
              <ChevronLeft size={20} />
            </button>
            <button
              onClick={() => onNavigate("next")}
              disabled={!canGoForward}
              className={`
                p-1.5 rounded-lg
                ${canGoForward
                  ? "text-grid-muted active:text-grid-text active:bg-grid-panel/60"
                  : "text-grid-dim cursor-not-allowed"
                }
              `}
              aria-label="下一个"
            >
              <ChevronRight size={20} />
            </button>
          </div>
        )}

        {/* Title */}
        <div className="flex-1 flex items-center gap-2 px-3 min-w-0">
          <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-grid-panel flex items-center justify-center">
            <TypeIcon size={16} className="text-grid-accent" />
          </div>
          <div className="min-w-0">
            <h1 className="text-sm font-medium text-grid-text truncate">
              {artifact.title}
            </h1>
            <p className="text-xs text-grid-muted uppercase tracking-wider">
              {artifact.type}
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}

// ============================================
// Mobile Artifact Actions
// ============================================

interface MobileArtifactActionsProps {
  artifact: Artifact;
  onCopy: () => void;
  onDownload: () => void;
  onShare: () => void;
  copied: boolean;
}

function MobileArtifactActions({
  artifact,
  onCopy,
  onDownload,
  onShare,
  copied,
}: MobileArtifactActionsProps) {
  const { language } = useAppStore();
  const isZh = language === "zh";

  // Check if content is shareable/copyable
  const canCopy = ["code", "json", "markdown"].includes(artifact.type);
  const canDownload = ["code", "json", "markdown", "image", "svg"].includes(
    artifact.type
  );
  const canShare = typeof navigator.share === "function";

  return (
    <div
      className={`
        sticky bottom-0 z-10
        bg-grid-surface/95 backdrop-blur-xl
        border-t border-grid-border/60
        safe-area-inset-bottom
      `}
    >
      <div className="flex items-center justify-around p-3">
        {/* Copy */}
        {canCopy && (
          <button
            onClick={onCopy}
            className="flex flex-col items-center gap-1 p-3 rounded-xl active:bg-grid-panel/60"
          >
            {copied ? (
              <Check size={22} className="text-grid-success" />
            ) : (
              <Copy size={22} className="text-grid-muted" />
            )}
            <span className="text-xs text-grid-muted">
              {copied ? (isZh ? "已复制" : "Copied") : (isZh ? "复制" : "Copy")}
            </span>
          </button>
        )}

        {/* Download */}
        {canDownload && (
          <button
            onClick={onDownload}
            className="flex flex-col items-center gap-1 p-3 rounded-xl active:bg-grid-panel/60"
          >
            <Download size={22} className="text-grid-muted" />
            <span className="text-xs text-grid-muted">
              {isZh ? "下载" : "Download"}
            </span>
          </button>
        )}

        {/* Share */}
        {canShare && (
          <button
            onClick={onShare}
            className="flex flex-col items-center gap-1 p-3 rounded-xl active:bg-grid-panel/60"
          >
            <Share2 size={22} className="text-grid-muted" />
            <span className="text-xs text-grid-muted">
              {isZh ? "分享" : "Share"}
            </span>
          </button>
        )}

        {/* Open External (for images with src) */}
        {artifact.data.type === "image" && artifact.data.src && (
          <a
            href={artifact.data.src}
            target="_blank"
            rel="noopener noreferrer"
            className="flex flex-col items-center gap-1 p-3 rounded-xl active:bg-grid-panel/60"
          >
            <ExternalLink size={22} className="text-grid-muted" />
            <span className="text-xs text-grid-muted">
              {isZh ? "打开" : "Open"}
            </span>
          </a>
        )}
      </div>
    </div>
  );
}

// ============================================
// Zoomable Content Wrapper
// ============================================

interface ZoomableContentProps {
  children: React.ReactNode;
  type: string;
}

function ZoomableContent({ children, type }: ZoomableContentProps) {
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);

  // Check if zoomable
  const isZoomable = ["image", "chart", "svg", "topology"].includes(type);

  const handleZoomIn = useCallback(() => {
    setScale((s) => Math.min(s + 0.25, 3));
  }, []);

  const handleZoomOut = useCallback(() => {
    setScale((s) => Math.max(s - 0.25, 0.5));
  }, []);

  const handleReset = useCallback(() => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  }, []);

  const handlePan = useCallback((_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
    if (scale > 1) {
      setPosition((p) => ({
        x: p.x + info.delta.x,
        y: p.y + info.delta.y,
      }));
    }
  }, [scale]);

  if (!isZoomable) {
    return <div className="p-4 overflow-auto">{children}</div>;
  }

  return (
    <div className="relative flex-1 overflow-hidden">
      {/* Zoom Controls */}
      <div className="absolute top-3 right-3 z-10 flex items-center gap-1 bg-grid-surface/80 backdrop-blur-sm rounded-xl border border-grid-border/60 p-1">
        <button
          onClick={handleZoomOut}
          disabled={scale <= 0.5}
          className="p-2 rounded-lg text-grid-muted active:text-grid-text active:bg-grid-panel disabled:opacity-50"
        >
          <ZoomOut size={18} />
        </button>
        <span className="text-xs text-grid-muted font-mono px-2">
          {Math.round(scale * 100)}%
        </span>
        <button
          onClick={handleZoomIn}
          disabled={scale >= 3}
          className="p-2 rounded-lg text-grid-muted active:text-grid-text active:bg-grid-panel disabled:opacity-50"
        >
          <ZoomIn size={18} />
        </button>
        <div className="w-px h-5 bg-grid-border" />
        <button
          onClick={handleReset}
          className="p-2 rounded-lg text-grid-muted active:text-grid-text active:bg-grid-panel"
        >
          <RotateCcw size={18} />
        </button>
      </div>

      {/* Zoomable Content */}
      <motion.div
        ref={containerRef}
        className="w-full h-full flex items-center justify-center p-4"
        style={{
          scale,
          x: position.x,
          y: position.y,
        }}
        drag={scale > 1}
        dragConstraints={containerRef}
        dragElastic={0.1}
        onPan={handlePan}
      >
        {children}
      </motion.div>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function MobileArtifactViewer({
  artifact,
  isOpen,
  onClose,
  onNavigate,
  canGoBack,
  canGoForward,
}: MobileArtifactViewerProps) {
  const [copied, setCopied] = useState(false);

  // Copy to clipboard
  const handleCopy = useCallback(async () => {
    if (!artifact) return;

    let content = "";
    const data = artifact.data;

    if (data.type === "code") {
      content = data.code;
    } else if (data.type === "json") {
      content = JSON.stringify(data.data, null, 2);
    } else if (data.type === "markdown") {
      content = data.content;
    }

    if (content) {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }, [artifact]);

  // Download file
  const handleDownload = useCallback(() => {
    if (!artifact) return;

    let content = "";
    let filename = artifact.title || "artifact";
    let mimeType = "text/plain";

    const data = artifact.data;

    if (data.type === "code") {
      content = data.code;
      filename = data.filename || `${filename}.${data.language}`;
    } else if (data.type === "json") {
      content = JSON.stringify(data.data, null, 2);
      filename = `${filename}.json`;
      mimeType = "application/json";
    } else if (data.type === "markdown") {
      content = data.content;
      filename = `${filename}.md`;
      mimeType = "text/markdown";
    }

    if (content) {
      const blob = new Blob([content], { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    }
  }, [artifact]);

  // Share
  const handleShare = useCallback(async () => {
    if (!artifact || typeof navigator.share !== "function") return;

    try {
      await navigator.share({
        title: artifact.title,
        text: `${artifact.type}: ${artifact.title}`,
      });
    } catch {
      // User cancelled or share failed
    }
  }, [artifact]);

  // Swipe down to close
  const handleDragEnd = useCallback(
    (_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
      if (info.velocity.y > 500 || info.offset.y > 150) {
        onClose();
      }
    },
    [onClose]
  );

  return (
    <AnimatePresence>
      {isOpen && artifact && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 bg-grid-bg"
        >
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            drag="y"
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.3 }}
            onDragEnd={handleDragEnd}
            className="h-full flex flex-col"
          >
            {/* Header */}
            <MobileArtifactHeader
              artifact={artifact}
              onClose={onClose}
              onNavigate={onNavigate}
              canGoBack={canGoBack}
              canGoForward={canGoForward}
            />

            {/* Content */}
            <ZoomableContent type={artifact.type}>
              <div className="w-full max-w-full">
                <ArtifactRenderer artifact={artifact} />
              </div>
            </ZoomableContent>

            {/* Actions */}
            <MobileArtifactActions
              artifact={artifact}
              onCopy={handleCopy}
              onDownload={handleDownload}
              onShare={handleShare}
              copied={copied}
            />
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export default MobileArtifactViewer;
