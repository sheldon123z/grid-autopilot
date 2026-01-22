/**
 * CodeRenderer Component
 *
 * Renders code with syntax highlighting and optional live preview.
 */

import { useState } from "react";
import { Code2, Play } from "lucide-react";
import type { Artifact, CodeArtifactData } from "../../../stores/artifactStore";

interface CodeRendererProps {
  artifact: Artifact;
}

/**
 * Simple syntax highlighting (can be replaced with Prism or Shiki later)
 */
function highlightCode(code: string, _language: string): string {
  // For now, just return the code as-is
  // In production, integrate with a syntax highlighter like Prism or Shiki
  return code;
}

/**
 * CodeRenderer with syntax highlighting and preview
 */
export function CodeRenderer({ artifact }: CodeRendererProps) {
  const data = artifact.data as CodeArtifactData;
  const { code, language, showPreview = false, filename } = data;

  const [activeTab, setActiveTab] = useState<"code" | "preview">(
    showPreview ? "preview" : "code"
  );

  const canPreview = language === "html" || language === "jsx" || language === "tsx";

  return (
    <div className="flex flex-col h-full">
      {/* Tabs */}
      <div className="flex items-center gap-2 mb-3 border-b border-grid-border pb-2">
        {/* Code Tab */}
        <button
          onClick={() => setActiveTab("code")}
          className={`
            flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-mono
            transition-colors
            ${
              activeTab === "code"
                ? "bg-cyan-500/20 text-cyan-400"
                : "text-grid-muted hover:text-grid-text hover:bg-grid-surface/50"
            }
          `}
        >
          <Code2 className="w-4 h-4" />
          Code
        </button>

        {/* Preview Tab (if applicable) */}
        {canPreview && (
          <button
            onClick={() => setActiveTab("preview")}
            className={`
              flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-mono
              transition-colors
              ${
                activeTab === "preview"
                  ? "bg-cyan-500/20 text-cyan-400"
                  : "text-grid-muted hover:text-grid-text hover:bg-grid-surface/50"
              }
            `}
          >
            <Play className="w-4 h-4" />
            Preview
          </button>
        )}

        {/* Filename */}
        {filename && (
          <span className="ml-auto text-xs text-grid-muted font-mono">
            {filename}
          </span>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto">
        {activeTab === "code" ? (
          <pre className="p-4 bg-grid-surface/30 rounded-lg overflow-auto">
            <code
              className={`text-sm font-mono language-${language}`}
              dangerouslySetInnerHTML={{
                __html: highlightCode(code, language),
              }}
            />
          </pre>
        ) : (
          <div className="relative">
            {/* Preview iframe for HTML */}
            {language === "html" && (
              <iframe
                srcDoc={code}
                className="w-full h-[400px] bg-white rounded-lg border border-grid-border"
                sandbox="allow-scripts"
                title="Code Preview"
              />
            )}

            {/* Placeholder for JSX/TSX preview */}
            {(language === "jsx" || language === "tsx") && (
              <div className="p-4 bg-yellow-500/10 border border-yellow-500/30 rounded-lg">
                <p className="text-sm text-yellow-400 font-mono">
                  React component preview requires Sandpack integration.
                </p>
                <p className="text-xs text-grid-muted mt-2">
                  Coming in a future update.
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Language Badge */}
      <div className="mt-2 flex items-center gap-2">
        <span className="px-2 py-0.5 bg-grid-surface/50 rounded text-2xs font-mono text-grid-muted uppercase">
          {language}
        </span>
        <span className="text-2xs text-grid-muted font-mono">
          {code.split("\n").length} lines
        </span>
      </div>
    </div>
  );
}

export default CodeRenderer;
