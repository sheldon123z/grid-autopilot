/**
 * SvgRenderer Component
 *
 * Renders SVG content with zoom/pan controls.
 */

import { useState, useRef, useCallback, useEffect } from "react";
import { ZoomIn, ZoomOut, Maximize2, RotateCcw } from "lucide-react";
import DOMPurify from "dompurify";
import type { Artifact } from "../../../stores/artifactStore";

// DOMPurify configuration for safe SVG rendering
const DOMPURIFY_SVG_CONFIG = {
  USE_PROFILES: { svg: true, svgFilters: true },
  ADD_TAGS: ["use", "animate", "animateTransform", "foreignObject"],
  FORBID_ATTR: ["onclick", "onload", "onerror", "onmouseover", "onfocus", "onblur"],
};

interface SvgRendererProps {
  artifact: Artifact;
}

interface SvgData {
  type: "image";
  src: string; // Can be SVG string or data URL
  alt?: string;
  width?: number;
  height?: number;
}

export function SvgRenderer({ artifact }: SvgRendererProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

  const { data, title } = artifact;

  // Get SVG content
  const getSvgContent = useCallback((): string | null => {
    if (data.type !== "image") return null;

    const imgData = data as SvgData;
    const src = imgData.src;

    // Check if it's SVG string
    if (src.trim().startsWith("<svg") || src.trim().startsWith("<?xml")) {
      return src;
    }

    // Check if it's data URL
    if (src.startsWith("data:image/svg+xml")) {
      // Base64 encoded
      if (src.includes("base64,")) {
        const base64 = src.split("base64,")[1];
        try {
          return atob(base64);
        } catch {
          return null;
        }
      }
      // URL encoded
      const encoded = src.split(",")[1];
      try {
        return decodeURIComponent(encoded);
      } catch {
        return null;
      }
    }

    return null;
  }, [data]);

  const svgContent = getSvgContent();

  // Zoom controls
  const handleZoomIn = useCallback(() => {
    setScale((s) => Math.min(s * 1.25, 5));
  }, []);

  const handleZoomOut = useCallback(() => {
    setScale((s) => Math.max(s / 1.25, 0.25));
  }, []);

  const handleReset = useCallback(() => {
    setScale(1);
    setPosition({ x: 0, y: 0 });
  }, []);

  const handleFitToContainer = useCallback(() => {
    if (!containerRef.current) return;
    // Just reset for now; proper fit calculation would need SVG dimensions
    handleReset();
  }, [handleReset]);

  // Pan handling
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    setIsDragging(true);
    setDragStart({ x: e.clientX - position.x, y: e.clientY - position.y });
  }, [position]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!isDragging) return;
    setPosition({
      x: e.clientX - dragStart.x,
      y: e.clientY - dragStart.y,
    });
  }, [isDragging, dragStart]);

  const handleMouseUp = useCallback(() => {
    setIsDragging(false);
  }, []);

  // Wheel zoom
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const handleWheel = (e: WheelEvent) => {
      e.preventDefault();
      const delta = e.deltaY > 0 ? 0.9 : 1.1;
      setScale((s) => Math.min(Math.max(s * delta, 0.25), 5));
    };

    container.addEventListener("wheel", handleWheel, { passive: false });
    return () => container.removeEventListener("wheel", handleWheel);
  }, []);

  if (!svgContent) {
    // If it's a URL to SVG file, render as img
    if (data.type === "image") {
      const imgData = data as SvgData;
      return (
        <div className="flex flex-col items-center justify-center h-full">
          <img
            src={imgData.src}
            alt={imgData.alt || title}
            className="max-w-full max-h-full object-contain"
          />
        </div>
      );
    }

    return (
      <div className="p-4 text-red-400 text-sm font-mono">
        Unable to render SVG content
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Controls */}
      <div className="flex items-center gap-1 p-2 border-b border-grid-border bg-grid-surface/50">
        <button
          onClick={handleZoomIn}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Zoom In"
        >
          <ZoomIn className="w-4 h-4" />
        </button>
        <button
          onClick={handleZoomOut}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Zoom Out"
        >
          <ZoomOut className="w-4 h-4" />
        </button>
        <button
          onClick={handleFitToContainer}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Fit to View"
        >
          <Maximize2 className="w-4 h-4" />
        </button>
        <button
          onClick={handleReset}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Reset View"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
        <span className="ml-2 text-xs text-grid-muted">
          {Math.round(scale * 100)}%
        </span>
      </div>

      {/* SVG Container */}
      <div
        ref={containerRef}
        className={`flex-1 overflow-hidden ${isDragging ? "cursor-grabbing" : "cursor-grab"}`}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        <div
          className="w-full h-full flex items-center justify-center"
          style={{
            transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
            transformOrigin: "center center",
            transition: isDragging ? "none" : "transform 0.1s ease-out",
          }}
        >
          <div
            className="svg-container"
            dangerouslySetInnerHTML={{
              __html: DOMPurify.sanitize(svgContent, DOMPURIFY_SVG_CONFIG),
            }}
            style={{
              display: "inline-block",
            }}
          />
        </div>
      </div>
    </div>
  );
}

export default SvgRenderer;
