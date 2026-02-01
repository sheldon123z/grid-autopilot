/**
 * SandpackRenderer Component
 *
 * Interactive code preview using Sandpack for React/HTML components.
 */

import { useMemo } from "react";
import {
  SandpackProvider,
  SandpackLayout,
  SandpackCodeEditor,
  SandpackPreview,
  SandpackConsole,
} from "@codesandbox/sandpack-react";
import type { SandpackPredefinedTemplate, SandpackFiles } from "@codesandbox/sandpack-react";
import type { Artifact } from "../../../stores/artifactStore";

interface SandpackRendererProps {
  artifact: Artifact;
}

/**
 * Detect template from code content
 */
function detectTemplate(code: string, language?: string): SandpackPredefinedTemplate {
  const lowerCode = code.toLowerCase();

  // Check for React indicators
  if (
    lowerCode.includes("import react") ||
    lowerCode.includes("from 'react'") ||
    lowerCode.includes('from "react"') ||
    lowerCode.includes("usestate") ||
    lowerCode.includes("useeffect") ||
    lowerCode.includes("<>") ||
    /<[A-Z][a-zA-Z]*/.test(code) // JSX component tags
  ) {
    return "react";
  }

  // Check for TypeScript
  if (
    language === "typescript" ||
    language === "tsx" ||
    lowerCode.includes(": string") ||
    lowerCode.includes(": number") ||
    lowerCode.includes("interface ") ||
    lowerCode.includes("type ")
  ) {
    return "react-ts";
  }

  // Check for Vue
  if (
    lowerCode.includes("<template>") ||
    lowerCode.includes("<script setup>") ||
    lowerCode.includes("vue")
  ) {
    return "vue";
  }

  // Check for vanilla JS/HTML
  if (
    lowerCode.includes("<!doctype") ||
    lowerCode.includes("<html") ||
    lowerCode.includes("document.") ||
    language === "html"
  ) {
    return "vanilla";
  }

  // Default to React
  return "react";
}

/**
 * Build Sandpack files from code content
 */
function buildFiles(
  code: string,
  language?: string,
  template?: SandpackPredefinedTemplate
): SandpackFiles {
  const detectedTemplate = template || detectTemplate(code, language);

  switch (detectedTemplate) {
    case "react":
    case "react-ts": {
      // Check if code is a complete component or just JSX
      const hasExport = code.includes("export ");
      const hasDefaultExport = code.includes("export default");
      const hasFunction = code.includes("function ") || code.includes("const ");

      if (hasExport || hasFunction) {
        // Complete component code
        const ext = detectedTemplate === "react-ts" ? "tsx" : "jsx";
        return {
          [`/App.${ext}`]: code,
        };
      } else {
        // Just JSX, wrap in component
        const ext = detectedTemplate === "react-ts" ? "tsx" : "jsx";
        return {
          [`/App.${ext}`]: `export default function App() {
  return (
    ${code}
  );
}`,
        };
      }
    }

    case "vanilla": {
      // Check if it's complete HTML
      if (code.includes("<!doctype") || code.includes("<html")) {
        return {
          "/index.html": code,
        };
      }
      // Just HTML content, wrap it
      return {
        "/index.html": `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    body { font-family: system-ui; padding: 20px; }
  </style>
</head>
<body>
  ${code}
  <script src="/index.js"></script>
</body>
</html>`,
        "/index.js": "",
      };
    }

    case "vue":
      return {
        "/src/App.vue": code,
      };

    default:
      return {
        "/App.jsx": code,
      };
  }
}

/**
 * Dark theme configuration for Sandpack
 */
const darkTheme = {
  colors: {
    surface1: "#111827", // grid-bg
    surface2: "#1f2937", // grid-surface
    surface3: "#374151", // grid-panel
    clickable: "#9ca3af", // grid-muted
    base: "#e5e7eb", // grid-text
    disabled: "#6b7280",
    hover: "#22d3ee", // cyan-400
    accent: "#22d3ee", // cyan-400
    error: "#ef4444",
    errorSurface: "#7f1d1d",
  },
  syntax: {
    plain: "#e5e7eb",
    comment: { color: "#6b7280", fontStyle: "italic" as const },
    keyword: "#f472b6", // pink
    tag: "#22d3ee", // cyan
    punctuation: "#9ca3af",
    definition: "#a78bfa", // purple
    property: "#34d399", // green
    static: "#fbbf24", // yellow
    string: "#34d399", // green
  },
  font: {
    body: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace',
    mono: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, monospace',
    size: "13px",
    lineHeight: "1.5",
  },
};

export function SandpackRenderer({ artifact }: SandpackRendererProps) {
  const { data } = artifact;

  // Ensure we have code type data
  if (data.type !== "code") {
    return (
      <div className="p-4 text-red-400 text-sm font-mono">
        Invalid artifact type for Sandpack: {data.type}
      </div>
    );
  }

  const template = useMemo(() => detectTemplate(data.code, data.language), [
    data.code,
    data.language,
  ]);

  const files = useMemo(
    () => buildFiles(data.code, data.language, template),
    [data.code, data.language, template]
  );

  // Check if preview makes sense for this code
  const showPreview = ["react", "react-ts", "vanilla", "vue"].includes(template);

  return (
    <div className="h-full flex flex-col">
      <SandpackProvider
        template={template}
        files={files}
        theme={darkTheme}
        options={{
          autorun: true,
          autoReload: true,
          recompileMode: "delayed",
          recompileDelay: 500,
        }}
      >
        <SandpackLayout className="!rounded-lg !border-grid-border overflow-hidden">
          <SandpackCodeEditor
            showLineNumbers
            showInlineErrors
            wrapContent
            style={{ height: showPreview ? "50%" : "100%", minHeight: "200px" }}
          />
          {showPreview && (
            <SandpackPreview
              showOpenInCodeSandbox={false}
              showRefreshButton
              style={{ height: "50%", minHeight: "200px" }}
            />
          )}
        </SandpackLayout>

        {/* Console (collapsed by default) */}
        <details className="mt-2">
          <summary className="text-xs text-grid-muted cursor-pointer hover:text-grid-text">
            Console
          </summary>
          <SandpackConsole
            className="!rounded-lg !border-grid-border mt-1"
            style={{ height: "120px" }}
          />
        </details>
      </SandpackProvider>
    </div>
  );
}

export default SandpackRenderer;
