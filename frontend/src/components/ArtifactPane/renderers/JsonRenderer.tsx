/**
 * JsonRenderer Component
 *
 * Renders JSON data with collapsible tree view.
 */

import { useState, useCallback } from "react";
import { ChevronRight, ChevronDown } from "lucide-react";
import type { Artifact, JsonArtifactData } from "../../../stores/artifactStore";

interface JsonRendererProps {
  artifact: Artifact;
}

interface JsonNodeProps {
  keyName: string | null;
  value: unknown;
  depth: number;
  defaultCollapsed: number;
}

/**
 * Recursive JSON node component
 */
function JsonNode({ keyName, value, depth, defaultCollapsed }: JsonNodeProps) {
  const isCollapsible =
    value !== null &&
    typeof value === "object" &&
    (Array.isArray(value) ? value.length > 0 : Object.keys(value).length > 0);

  const [isCollapsed, setIsCollapsed] = useState(depth >= defaultCollapsed);

  const toggleCollapse = useCallback(() => {
    if (isCollapsible) {
      setIsCollapsed(!isCollapsed);
    }
  }, [isCollapsible, isCollapsed]);

  // Determine value type and styling
  const getValueStyle = (val: unknown): { color: string; display: string } => {
    if (val === null) return { color: "text-red-400", display: "null" };
    if (val === undefined) return { color: "text-gray-500", display: "undefined" };
    if (typeof val === "boolean")
      return { color: "text-yellow-400", display: String(val) };
    if (typeof val === "number")
      return { color: "text-cyan-400", display: String(val) };
    if (typeof val === "string")
      return { color: "text-green-400", display: `"${val}"` };
    return { color: "text-grid-text", display: "" };
  };

  // Render primitive value
  if (!isCollapsible) {
    const { color, display } = getValueStyle(value);
    return (
      <div className="flex items-center" style={{ paddingLeft: depth * 16 }}>
        {keyName !== null && (
          <>
            <span className="text-purple-400 font-mono text-sm">"{keyName}"</span>
            <span className="text-grid-muted mx-1">:</span>
          </>
        )}
        <span className={`font-mono text-sm ${color}`}>{display}</span>
      </div>
    );
  }

  const isArray = Array.isArray(value);
  const entries = isArray
    ? (value as unknown[]).map((v, i) => [String(i), v] as [string, unknown])
    : Object.entries(value as Record<string, unknown>);

  const bracketOpen = isArray ? "[" : "{";
  const bracketClose = isArray ? "]" : "}";
  const previewCount = Math.min(3, entries.length);
  const previewItems = entries.slice(0, previewCount);

  return (
    <div>
      {/* Header with toggle */}
      <div
        className="flex items-center cursor-pointer hover:bg-grid-surface/30 rounded"
        style={{ paddingLeft: depth * 16 }}
        onClick={toggleCollapse}
      >
        {/* Collapse indicator */}
        <span className="text-grid-muted mr-1">
          {isCollapsed ? (
            <ChevronRight className="w-3 h-3" />
          ) : (
            <ChevronDown className="w-3 h-3" />
          )}
        </span>

        {/* Key name */}
        {keyName !== null && (
          <>
            <span className="text-purple-400 font-mono text-sm">"{keyName}"</span>
            <span className="text-grid-muted mx-1">:</span>
          </>
        )}

        {/* Bracket and preview */}
        <span className="text-grid-muted font-mono text-sm">{bracketOpen}</span>

        {isCollapsed && (
          <>
            <span className="text-grid-muted/60 font-mono text-xs mx-1">
              {previewItems.map(([k], i) => (
                <span key={k}>
                  {isArray ? `[${k}]` : k}
                  {i < previewItems.length - 1 && ", "}
                </span>
              ))}
              {entries.length > previewCount && ` ...+${entries.length - previewCount}`}
            </span>
            <span className="text-grid-muted font-mono text-sm">{bracketClose}</span>
          </>
        )}
      </div>

      {/* Children */}
      {!isCollapsed && (
        <>
          {entries.map(([k, v]) => (
            <JsonNode
              key={k}
              keyName={isArray ? null : k}
              value={v}
              depth={depth + 1}
              defaultCollapsed={defaultCollapsed}
            />
          ))}
          <div
            className="text-grid-muted font-mono text-sm"
            style={{ paddingLeft: depth * 16 }}
          >
            {bracketClose}
          </div>
        </>
      )}
    </div>
  );
}

/**
 * JsonRenderer with tree view
 */
export function JsonRenderer({ artifact }: JsonRendererProps) {
  const artifactData = artifact.data as JsonArtifactData;
  const { data, defaultCollapsed = 2 } = artifactData;

  return (
    <div className="p-4 bg-grid-surface/30 rounded-lg overflow-auto">
      <JsonNode
        keyName={null}
        value={data}
        depth={0}
        defaultCollapsed={defaultCollapsed}
      />
    </div>
  );
}

export default JsonRenderer;
