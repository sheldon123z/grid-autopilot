/**
 * ArtifactRenderer Component
 *
 * Renders different artifact types based on their data.
 */

import { lazy, Suspense } from "react";
import {
  Code2,
  Table2,
  FileJson,
  FileText,
  Image,
  BarChart3,
} from "lucide-react";
import type { Artifact } from "../../stores/artifactStore";

// Lazy load heavy components
const ChartRenderer = lazy(() => import("./renderers/ChartRenderer"));
const CodeRenderer = lazy(() => import("./renderers/CodeRenderer"));
const TableRenderer = lazy(() => import("./renderers/TableRenderer"));
const JsonRenderer = lazy(() => import("./renderers/JsonRenderer"));
const MarkdownRenderer = lazy(() => import("./renderers/MarkdownRenderer"));

interface ArtifactRendererProps {
  artifact: Artifact;
}

/**
 * Loading fallback component
 */
function LoadingFallback({ type }: { type: string }) {
  const icons: Record<string, typeof BarChart3> = {
    chart: BarChart3,
    code: Code2,
    table: Table2,
    json: FileJson,
    markdown: FileText,
    image: Image,
  };

  const Icon = icons[type] || FileText;

  return (
    <div className="flex flex-col items-center justify-center h-64 gap-3">
      <Icon className="w-8 h-8 text-grid-muted animate-pulse" />
      <p className="text-sm text-grid-muted font-mono">Loading {type}...</p>
    </div>
  );
}

/**
 * Error fallback component
 */
function ErrorFallback({ type, error }: { type: string; error?: string }) {
  return (
    <div className="p-4 border border-red-500/50 rounded-lg bg-red-500/10">
      <p className="text-sm text-red-400 font-mono mb-2">
        Failed to render {type}
      </p>
      {error && <p className="text-xs text-red-400/70 font-mono">{error}</p>}
    </div>
  );
}

/**
 * Image renderer (inline, not lazy)
 */
function ImageRenderer({ artifact }: { artifact: Artifact }) {
  const data = artifact.data;
  if (data.type !== "image") return null;

  return (
    <figure className="flex flex-col items-center gap-2">
      <img
        src={data.src}
        alt={data.alt || artifact.title}
        className="max-w-full h-auto rounded-lg border border-grid-border"
      />
      {data.caption && (
        <figcaption className="text-sm text-grid-muted font-mono text-center">
          {data.caption}
        </figcaption>
      )}
    </figure>
  );
}

/**
 * Custom artifact renderer placeholder
 */
function CustomRenderer({ artifact }: { artifact: Artifact }) {
  const data = artifact.data;
  if (data.type !== "custom") return null;

  return (
    <div className="p-4 border border-yellow-500/50 rounded-lg bg-yellow-500/10">
      <p className="text-sm text-yellow-400 font-mono mb-2">
        Custom component: {data.componentName}
      </p>
      <pre className="text-xs text-grid-muted font-mono overflow-auto">
        {JSON.stringify(data.props, null, 2)}
      </pre>
    </div>
  );
}

/**
 * Diagram renderer placeholder
 */
function DiagramRenderer({ artifact }: { artifact: Artifact }) {
  return (
    <div className="p-4 border border-cyan-500/50 rounded-lg bg-cyan-500/10">
      <p className="text-sm text-cyan-400 font-mono mb-2">Diagram: {artifact.title}</p>
      <p className="text-xs text-grid-muted">
        Diagram rendering will be implemented in a future update.
      </p>
    </div>
  );
}

/**
 * Main ArtifactRenderer
 */
export function ArtifactRenderer({ artifact }: ArtifactRendererProps) {
  const { type, data } = artifact;

  switch (type) {
    case "chart":
      return (
        <Suspense fallback={<LoadingFallback type="chart" />}>
          <ChartRenderer artifact={artifact} />
        </Suspense>
      );

    case "code":
      return (
        <Suspense fallback={<LoadingFallback type="code" />}>
          <CodeRenderer artifact={artifact} />
        </Suspense>
      );

    case "table":
      return (
        <Suspense fallback={<LoadingFallback type="table" />}>
          <TableRenderer artifact={artifact} />
        </Suspense>
      );

    case "json":
      return (
        <Suspense fallback={<LoadingFallback type="json" />}>
          <JsonRenderer artifact={artifact} />
        </Suspense>
      );

    case "markdown":
      return (
        <Suspense fallback={<LoadingFallback type="markdown" />}>
          <MarkdownRenderer artifact={artifact} />
        </Suspense>
      );

    case "image":
      return <ImageRenderer artifact={artifact} />;

    case "diagram":
      return <DiagramRenderer artifact={artifact} />;

    case "custom":
      return <CustomRenderer artifact={artifact} />;

    default:
      return (
        <ErrorFallback
          type={type}
          error={`Unknown artifact type: ${type}`}
        />
      );
  }
}

export default ArtifactRenderer;
