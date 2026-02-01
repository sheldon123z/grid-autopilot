/**
 * ArtifactPane Component
 *
 * A resizable sidebar panel for displaying artifacts (charts, code, tables, etc.)
 * Similar to Claude's Artifacts feature.
 */

import { useCallback, useRef, useState } from "react";
import {
  X,
  ChevronLeft,
  ChevronRight,
  Pin,
  PinOff,
  Maximize2,
  Minimize2,
  Copy,
  Download,
} from "lucide-react";
import { useArtifactPane, useArtifactStore } from "../../stores/artifactStore";
import { ArtifactRenderer } from "./ArtifactRenderer";

/**
 * ArtifactPane Component
 */
export function ArtifactPane() {
  const {
    isOpen,
    width,
    activeArtifact,
    close,
    setWidth,
    canGoBack,
    canGoForward,
    goBack,
    goForward,
  } = useArtifactPane();

  const togglePinned = useArtifactStore((s) => s.togglePinned);
  const [isMaximized, setIsMaximized] = useState(false);
  const [isResizing, setIsResizing] = useState(false);
  const paneRef = useRef<HTMLDivElement>(null);

  // Handle resize drag
  const handleResizeStart = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault();
      setIsResizing(true);

      const startX = e.clientX;
      const startWidth = width;

      const handleMouseMove = (moveEvent: MouseEvent) => {
        const delta = startX - moveEvent.clientX;
        const newWidth = startWidth + delta;
        setWidth(newWidth);
      };

      const handleMouseUp = () => {
        setIsResizing(false);
        document.removeEventListener("mousemove", handleMouseMove);
        document.removeEventListener("mouseup", handleMouseUp);
      };

      document.addEventListener("mousemove", handleMouseMove);
      document.addEventListener("mouseup", handleMouseUp);
    },
    [width, setWidth]
  );

  // Copy artifact content to clipboard
  const handleCopy = useCallback(async () => {
    if (!activeArtifact) return;

    let content = "";
    const data = activeArtifact.data;

    if (data.type === "code") {
      content = data.code;
    } else if (data.type === "json") {
      content = JSON.stringify(data.data, null, 2);
    } else if (data.type === "markdown") {
      content = data.content;
    } else if (data.type === "chart") {
      content = JSON.stringify(data.options, null, 2);
    }

    if (content) {
      await navigator.clipboard.writeText(content);
    }
  }, [activeArtifact]);

  // Download artifact as file
  const handleDownload = useCallback(() => {
    if (!activeArtifact) return;

    let content = "";
    let filename = activeArtifact.title || "artifact";
    let mimeType = "text/plain";

    const data = activeArtifact.data;

    if (data.type === "code") {
      content = data.code;
      filename = data.filename || `${filename}.${data.language}`;
      mimeType = "text/plain";
    } else if (data.type === "json") {
      content = JSON.stringify(data.data, null, 2);
      filename = `${filename}.json`;
      mimeType = "application/json";
    } else if (data.type === "markdown") {
      content = data.content;
      filename = `${filename}.md`;
      mimeType = "text/markdown";
    } else if (data.type === "chart") {
      content = JSON.stringify(data.options, null, 2);
      filename = `${filename}-chart.json`;
      mimeType = "application/json";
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
  }, [activeArtifact]);

  if (!isOpen || !activeArtifact) {
    return null;
  }

  const actualWidth = isMaximized ? "100%" : `${width}px`;

  return (
    <div
      ref={paneRef}
      className={`
        fixed top-0 right-0 h-full z-50
        bg-grid-panel border-l border-grid-border
        flex flex-col shadow-2xl
        transition-all duration-200
        ${isResizing ? "select-none" : ""}
      `}
      style={{ width: actualWidth }}
    >
      {/* Resize Handle */}
      {!isMaximized && (
        <div
          className={`
            absolute left-0 top-0 bottom-0 w-1 cursor-col-resize
            hover:bg-cyan-500/50 active:bg-cyan-500
            transition-colors
            ${isResizing ? "bg-cyan-500" : "bg-transparent"}
          `}
          onMouseDown={handleResizeStart}
        />
      )}

      {/* Header */}
      <header className="flex items-center justify-between px-4 py-3 border-b border-grid-border bg-grid-surface/50">
        {/* Left: Navigation and Title */}
        <div className="flex items-center gap-2 min-w-0">
          {/* Navigation Buttons */}
          <div className="flex items-center gap-1">
            <button
              onClick={goBack}
              disabled={!canGoBack}
              className={`
                p-1.5 rounded-md transition-colors
                ${
                  canGoBack
                    ? "hover:bg-grid-surface text-grid-text"
                    : "text-grid-muted cursor-not-allowed"
                }
              `}
              title="Go back"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={goForward}
              disabled={!canGoForward}
              className={`
                p-1.5 rounded-md transition-colors
                ${
                  canGoForward
                    ? "hover:bg-grid-surface text-grid-text"
                    : "text-grid-muted cursor-not-allowed"
                }
              `}
              title="Go forward"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          {/* Title */}
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-xs uppercase tracking-wider text-grid-muted font-mono">
              {activeArtifact.type}
            </span>
            <h2 className="text-sm font-medium text-grid-text truncate">
              {activeArtifact.title}
            </h2>
          </div>
        </div>

        {/* Right: Actions */}
        <div className="flex items-center gap-1">
          {/* Pin */}
          <button
            onClick={() => togglePinned(activeArtifact.id)}
            className={`
              p-1.5 rounded-md transition-colors
              ${
                activeArtifact.pinned
                  ? "bg-cyan-500/20 text-cyan-400"
                  : "hover:bg-grid-surface text-grid-muted"
              }
            `}
            title={activeArtifact.pinned ? "Unpin" : "Pin"}
          >
            {activeArtifact.pinned ? (
              <PinOff className="w-4 h-4" />
            ) : (
              <Pin className="w-4 h-4" />
            )}
          </button>

          {/* Copy */}
          <button
            onClick={handleCopy}
            className="p-1.5 rounded-md hover:bg-grid-surface text-grid-muted transition-colors"
            title="Copy to clipboard"
          >
            <Copy className="w-4 h-4" />
          </button>

          {/* Download */}
          <button
            onClick={handleDownload}
            className="p-1.5 rounded-md hover:bg-grid-surface text-grid-muted transition-colors"
            title="Download"
          >
            <Download className="w-4 h-4" />
          </button>

          {/* Maximize/Minimize */}
          <button
            onClick={() => setIsMaximized(!isMaximized)}
            className="p-1.5 rounded-md hover:bg-grid-surface text-grid-muted transition-colors"
            title={isMaximized ? "Minimize" : "Maximize"}
          >
            {isMaximized ? (
              <Minimize2 className="w-4 h-4" />
            ) : (
              <Maximize2 className="w-4 h-4" />
            )}
          </button>

          {/* Close */}
          <button
            onClick={close}
            className="p-1.5 rounded-md hover:bg-red-500/20 text-grid-muted hover:text-red-400 transition-colors"
            title="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </header>

      {/* Content */}
      <main className="flex-1 overflow-auto p-4">
        <ArtifactRenderer artifact={activeArtifact} />
      </main>
    </div>
  );
}

export default ArtifactPane;
