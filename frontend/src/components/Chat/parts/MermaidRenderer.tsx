/**
 * MermaidRenderer - Lazy-loaded Mermaid diagram renderer
 *
 * This component is lazy-loaded to reduce initial bundle size.
 * Mermaid diagrams are rendered client-side using the mermaid library.
 */

import { memo, useEffect, useRef, useState, useId } from "react";
import DOMPurify from "dompurify";

// DOMPurify configuration for safe SVG rendering
const DOMPURIFY_SVG_CONFIG = {
  USE_PROFILES: { svg: true, svgFilters: true },
  ADD_TAGS: ["use", "animate", "animateTransform"],
  FORBID_ATTR: ["onclick", "onload", "onerror", "onmouseover", "onfocus", "onblur"],
};

export interface MermaidRendererProps {
  /** Mermaid diagram code */
  code: string;
  /** Additional class name */
  className?: string;
}

// Mermaid instance type (simplified to avoid import issues)
interface MermaidAPI {
  initialize: (config: Record<string, unknown>) => void;
  parse: (code: string) => Promise<boolean>;
  render: (id: string, code: string) => Promise<{ svg: string }>;
}

// Mermaid instance (lazy loaded)
let mermaidInstance: MermaidAPI | null = null;
let mermaidLoading = false;
const mermaidQueue: Array<() => void> = [];

async function loadMermaid(): Promise<MermaidAPI> {
  if (mermaidInstance) return mermaidInstance;

  if (mermaidLoading) {
    return new Promise((resolve) => {
      mermaidQueue.push(() => resolve(mermaidInstance!));
    });
  }

  mermaidLoading = true;

  try {
    // Dynamic import mermaid (use any to avoid declaration issues since mermaid may not be installed)
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const mermaid = await (import("mermaid") as Promise<any>);
    mermaid.default.initialize({
      startOnLoad: false,
      theme: "dark",
      securityLevel: "strict", // Use strict mode to prevent XSS
      fontFamily: "ui-monospace, monospace",
    });
    mermaidInstance = mermaid.default as MermaidAPI;
    mermaidLoading = false;

    // Resolve queued promises
    mermaidQueue.forEach((resolve) => resolve());
    mermaidQueue.length = 0;

    return mermaidInstance!;
  } catch {
    mermaidLoading = false;
    throw new Error("Failed to load mermaid library");
  }
}

export const MermaidRenderer = memo(function MermaidRenderer({
  code,
  className = "",
}: MermaidRendererProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [svg, setSvg] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const uniqueId = useId().replace(/:/g, "-");

  useEffect(() => {
    let cancelled = false;

    async function renderDiagram() {
      if (!code.trim()) {
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setError("");

        const mermaid = await loadMermaid();

        if (cancelled) return;

        // Validate the diagram first
        const isValid = await mermaid.parse(code);
        if (!isValid) {
          throw new Error("Invalid mermaid syntax");
        }

        // Render the diagram
        const { svg: renderedSvg } = await mermaid.render(
          `mermaid-${uniqueId}`,
          code
        );

        if (cancelled) return;

        setSvg(renderedSvg);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to render diagram");
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    renderDiagram();

    return () => {
      cancelled = true;
    };
  }, [code, uniqueId]);

  if (loading) {
    return (
      <div
        className={`p-4 bg-grid-surface rounded-lg flex items-center justify-center ${className}`}
      >
        <div className="flex items-center gap-2 text-sm text-grid-muted">
          <div className="w-4 h-4 border-2 border-grid-accent/30 border-t-grid-accent rounded-full animate-spin" />
          <span>加载图表...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div
        className={`p-4 bg-grid-surface rounded-lg border border-grid-error/20 ${className}`}
      >
        <div className="text-sm text-grid-error mb-2">图表渲染失败</div>
        <pre className="text-xs text-grid-muted overflow-auto">{error}</pre>
        <details className="mt-2">
          <summary className="text-xs text-grid-muted cursor-pointer">
            查看源代码
          </summary>
          <pre className="mt-2 p-2 bg-grid-panel rounded text-xs overflow-auto">
            {code}
          </pre>
        </details>
      </div>
    );
  }

  // Sanitize SVG output to prevent XSS attacks
  const sanitizedSvg = DOMPurify.sanitize(svg, DOMPURIFY_SVG_CONFIG);

  return (
    <div
      ref={containerRef}
      className={`mermaid-container p-4 bg-grid-surface rounded-lg overflow-auto ${className}`}
      dangerouslySetInnerHTML={{ __html: sanitizedSvg }}
    />
  );
});

export default MermaidRenderer;
