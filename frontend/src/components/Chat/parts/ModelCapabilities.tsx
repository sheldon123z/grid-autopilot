import { useEffect, useState } from "react";
import {
  Image as ImageIcon,
  MessageSquare,
  Wrench,
  FileJson,
  Loader2,
} from "lucide-react";
import { chatApi } from "../../../services/chatApi";
import type { CapabilitiesResponse } from "../../../types/chat";

interface ModelCapabilitiesProps {
  /** Whether to show in compact mode */
  compact?: boolean;
  /** Optional className for styling */
  className?: string;
  /** Callback when capabilities are loaded */
  onCapabilitiesLoaded?: (capabilities: CapabilitiesResponse | null) => void;
  /** Whether to use Chinese language */
  isZh?: boolean;
}

/**
 * Displays the current model's capabilities
 *
 * Shows:
 * - Model name and provider
 * - Vision support (image understanding)
 * - Streaming support
 * - Function calling support
 * - JSON mode support
 * - Context length
 */
export function ModelCapabilities({
  compact = false,
  className = "",
  onCapabilitiesLoaded,
  isZh = true,
}: ModelCapabilitiesProps) {
  const [capabilities, setCapabilities] = useState<CapabilitiesResponse | null>(
    null
  );
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;

    const fetchCapabilities = async () => {
      try {
        setIsLoading(true);
        setError(null);
        const data = await chatApi.getModelCapabilities();
        if (isMounted) {
          setCapabilities(data);
          onCapabilitiesLoaded?.(data);
        }
      } catch (err) {
        if (isMounted) {
          setError(
            err instanceof Error ? err.message : "Failed to load capabilities"
          );
          onCapabilitiesLoaded?.(null);
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    fetchCapabilities();

    return () => {
      isMounted = false;
    };
  }, [onCapabilitiesLoaded]);

  if (isLoading) {
    return (
      <div className={`flex items-center gap-1 text-grid-dim ${className}`}>
        <Loader2 className="w-3 h-3 animate-spin" />
        <span className="text-2xs">{isZh ? "加载中..." : "Loading..."}</span>
      </div>
    );
  }

  if (error || !capabilities) {
    return null; // Silently fail - capabilities are optional
  }

  const { provider, model, capabilities: caps } = capabilities;

  // Format context length for display
  const formatContextLength = (length: number) => {
    if (length >= 1000000) {
      return `${(length / 1000000).toFixed(1)}M`;
    }
    if (length >= 1000) {
      return `${Math.round(length / 1000)}K`;
    }
    return length.toString();
  };

  if (compact) {
    // Compact mode: just show icons
    return (
      <div className={`flex items-center gap-1.5 ${className}`}>
        <span className="text-2xs text-grid-dim font-medium truncate max-w-24">
          {model}
        </span>
        <div className="flex items-center gap-0.5">
          {caps.vision && (
            <span
              className="text-grid-accent"
              title={isZh ? "支持图片理解" : "Vision enabled"}
            >
              <ImageIcon className="w-3 h-3" />
            </span>
          )}
          {caps.function_calling && (
            <span
              className="text-grid-accent"
              title={isZh ? "支持函数调用" : "Function calling"}
            >
              <Wrench className="w-3 h-3" />
            </span>
          )}
        </div>
      </div>
    );
  }

  // Full mode: show detailed info
  return (
    <div className={`bg-grid-panel rounded-lg border border-grid-border p-2 ${className}`}>
      <div className="flex items-center gap-2 mb-1.5">
        <MessageSquare className="w-3.5 h-3.5 text-grid-accent" />
        <span className="text-xs font-medium text-grid-text">{model}</span>
        <span className="text-2xs text-grid-dim">({provider})</span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {caps.vision && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-grid-accent/10 text-grid-accent rounded text-2xs">
            <ImageIcon className="w-3 h-3" />
            {isZh ? "图片理解" : "Vision"}
          </span>
        )}

        {caps.streaming && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-grid-surface text-grid-muted rounded text-2xs">
            <MessageSquare className="w-3 h-3" />
            {isZh ? "流式输出" : "Streaming"}
          </span>
        )}

        {caps.function_calling && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-grid-accent/10 text-grid-accent rounded text-2xs">
            <Wrench className="w-3 h-3" />
            {isZh ? "函数调用" : "Tools"}
          </span>
        )}

        {caps.json_mode && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 bg-grid-surface text-grid-muted rounded text-2xs">
            <FileJson className="w-3 h-3" />
            JSON
          </span>
        )}

        <span className="inline-flex items-center px-1.5 py-0.5 bg-grid-surface text-grid-dim rounded text-2xs">
          {formatContextLength(caps.max_context_length)} tokens
        </span>
      </div>
    </div>
  );
}
