/**
 * ImageRenderer Component
 *
 * Renders image artifacts with zoom and caption support.
 */

import { useState, useCallback, useRef, useEffect } from "react";
import { ZoomIn, ZoomOut, RotateCcw, Download, Maximize2 } from "lucide-react";
import type { Artifact } from "../../../stores/artifactStore";

interface ImageRendererProps {
  artifact: Artifact;
}

interface ImageData {
  type: "image";
  src: string;
  alt?: string;
  caption?: string;
  width?: number;
  height?: number;
}

export function ImageRenderer({ artifact }: ImageRendererProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { data, title } = artifact;

  // Validate data type
  if (data.type !== "image") {
    return (
      <div className="p-4 text-red-400 text-sm font-mono">
        Invalid artifact type for ImageRenderer: {data.type}
      </div>
    );
  }

  const imageData = data as ImageData;

  // Zoom controls
  const handleZoomIn = useCallback(() => {
    setScale((s) => Math.min(s * 1.25, 5));
  }, []);

  const handleZoomOut = useCallback(() => {
    setScale((s) => Math.max(s / 1.25, 0.25));
  }, []);

  const handleReset = useCallback(() => {
    setScale(1);
  }, []);

  const handleDownload = useCallback(() => {
    const link = document.createElement("a");
    link.href = imageData.src;
    link.download = imageData.alt || title || "image";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }, [imageData.src, imageData.alt, title]);

  const handleFullscreen = useCallback(() => {
    if (!containerRef.current) return;
    if (document.fullscreenElement) {
      document.exitFullscreen();
    } else {
      containerRef.current.requestFullscreen();
    }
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

  return (
    <div className="flex flex-col h-full" ref={containerRef}>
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
          onClick={handleReset}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Reset Zoom"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
        <div className="w-px h-4 bg-grid-border mx-1" />
        <button
          onClick={handleDownload}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Download"
        >
          <Download className="w-4 h-4" />
        </button>
        <button
          onClick={handleFullscreen}
          className="p-1.5 hover:bg-grid-surface rounded transition-colors"
          title="Fullscreen"
        >
          <Maximize2 className="w-4 h-4" />
        </button>
        <span className="ml-2 text-xs text-grid-muted">
          {Math.round(scale * 100)}%
        </span>
      </div>

      {/* Image Container */}
      <div className="flex-1 overflow-auto flex items-center justify-center p-4 bg-grid-panel/30">
        {error ? (
          <div className="text-red-400 text-sm font-mono">{error}</div>
        ) : (
          <figure className="flex flex-col items-center gap-2">
            <img
              src={imageData.src}
              alt={imageData.alt || title}
              onLoad={() => setIsLoaded(true)}
              onError={() => setError("Failed to load image")}
              className={`
                max-w-full transition-transform duration-200
                ${isLoaded ? "opacity-100" : "opacity-0"}
              `}
              style={{
                transform: `scale(${scale})`,
                transformOrigin: "center center",
              }}
            />
            {!isLoaded && !error && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-8 h-8 border-2 border-grid-border border-t-cyan-400 rounded-full animate-spin" />
              </div>
            )}
            {imageData.caption && isLoaded && (
              <figcaption className="text-sm text-grid-muted font-mono text-center max-w-md">
                {imageData.caption}
              </figcaption>
            )}
          </figure>
        )}
      </div>
    </div>
  );
}

export default ImageRenderer;
