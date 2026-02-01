/**
 * MarkdownRenderer - High-performance markdown rendering with incremental updates
 *
 * Features:
 * - Incremental rendering for streaming content
 * - Async syntax highlighting with Web Workers (when available)
 * - Render caching for repeated content
 * - Progressive rendering for large documents
 * - Code block copy functionality
 * - Mermaid diagram support (lazy loaded)
 */

import {
  memo,
  useRef,
  useEffect,
  useMemo,
  useState,
  useCallback,
} from "react";
import { Copy, Check, ChevronDown, ChevronUp } from "lucide-react";
import DOMPurify from "dompurify";

// Configure DOMPurify for safe SVG and HTML rendering
const DOMPURIFY_CONFIG = {
  USE_PROFILES: { svg: true, svgFilters: true, html: true },
  ADD_TAGS: ["use", "animate", "animateTransform"],
  FORBID_ATTR: ["onclick", "onload", "onerror", "onmouseover", "onfocus", "onblur"],
};

// ============ Types ============

interface MarkdownRendererProps {
  /** Markdown content to render */
  content: string;
  /** Whether content is still streaming */
  isStreaming?: boolean;
  /** Maximum characters before truncating (0 = no limit) */
  truncateAt?: number;
  /** Enable syntax highlighting for code blocks */
  enableHighlighting?: boolean;
  /** Custom class name */
  className?: string;
}

interface CodeBlockProps {
  code: string;
  language?: string;
  enableHighlighting?: boolean;
}

interface ParsedBlock {
  type: "text" | "code" | "heading" | "list" | "blockquote" | "table";
  content: string;
  language?: string;
  level?: number;
}

// ============ Constants ============

const CHUNK_SIZE = 500; // Characters per chunk for incremental rendering
const HIGHLIGHT_DELAY = 16; // ms delay between highlighting chunks
const RENDER_CACHE = new Map<string, ParsedBlock[]>();
const CACHE_MAX_SIZE = 100;

// Language aliases for syntax highlighting
const LANGUAGE_ALIASES: Record<string, string> = {
  js: "javascript",
  ts: "typescript",
  py: "python",
  rb: "ruby",
  sh: "bash",
  yml: "yaml",
  md: "markdown",
};

// ============ Mermaid Rendering ============

// Simple code block fallback for mermaid
function MermaidCodeBlock({ code }: { code: string }) {
  return (
    <pre className="p-4 bg-grid-surface rounded-lg overflow-auto text-xs">
      <code className="text-grid-muted">{code}</code>
    </pre>
  );
}

// Dynamic mermaid renderer (loads mermaid library on demand)
function MermaidDiagram({ code }: { code: string }) {
  const [svg, setSvg] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const uniqueId = `mermaid-${Date.now()}-${Math.random().toString(36).slice(2)}`;

  useEffect(() => {
    let cancelled = false;

    async function renderDiagram() {
      try {
        setLoading(true);
        setError("");

        // Dynamic import mermaid
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const mermaid = await (import("mermaid") as Promise<any>);
        mermaid.default.initialize({
          startOnLoad: false,
          theme: "dark",
          securityLevel: "loose",
          fontFamily: "ui-monospace, monospace",
        });

        if (cancelled) return;

        // Render the diagram
        const { svg: renderedSvg } = await mermaid.default.render(uniqueId, code);

        if (cancelled) return;
        setSvg(renderedSvg);
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to render diagram");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    renderDiagram();

    return () => {
      cancelled = true;
    };
  }, [code, uniqueId]);

  if (loading) {
    return (
      <div className="p-4 bg-grid-surface rounded-lg flex items-center justify-center">
        <div className="flex items-center gap-2 text-sm text-grid-muted">
          <div className="w-4 h-4 border-2 border-grid-accent/30 border-t-grid-accent rounded-full animate-spin" />
          <span>加载图表...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-grid-surface rounded-lg border border-grid-error/20">
        <div className="text-sm text-grid-error mb-2">图表渲染失败: {error}</div>
        <MermaidCodeBlock code={code} />
      </div>
    );
  }

  // Sanitize SVG output to prevent XSS attacks
  const sanitizedSvg = DOMPurify.sanitize(svg, DOMPURIFY_CONFIG);

  return (
    <div
      className="mermaid-container p-4 bg-grid-surface rounded-lg overflow-auto"
      dangerouslySetInnerHTML={{ __html: sanitizedSvg }}
    />
  );
}

// ============ Utility Functions ============

/**
 * Parse markdown content into structured blocks
 */
function parseMarkdown(content: string): ParsedBlock[] {
  // Check cache first
  const cacheKey = content.slice(0, 100) + content.length;
  if (RENDER_CACHE.has(cacheKey)) {
    return RENDER_CACHE.get(cacheKey)!;
  }

  const blocks: ParsedBlock[] = [];
  const lines = content.split("\n");
  let currentBlock: ParsedBlock | null = null;
  let inCodeBlock = false;
  let codeLanguage = "";

  for (const line of lines) {
    // Code block start/end
    const codeMatch = line.match(/^```(\w*)?$/);
    if (codeMatch) {
      if (inCodeBlock) {
        // End code block
        if (currentBlock) {
          blocks.push(currentBlock);
          currentBlock = null;
        }
        inCodeBlock = false;
        codeLanguage = "";
      } else {
        // Start code block
        if (currentBlock) {
          blocks.push(currentBlock);
        }
        codeLanguage = codeMatch[1] || "";
        currentBlock = {
          type: "code",
          content: "",
          language: LANGUAGE_ALIASES[codeLanguage] || codeLanguage,
        };
        inCodeBlock = true;
      }
      continue;
    }

    if (inCodeBlock && currentBlock) {
      currentBlock.content += (currentBlock.content ? "\n" : "") + line;
      continue;
    }

    // Heading
    const headingMatch = line.match(/^(#{1,6})\s+(.+)$/);
    if (headingMatch) {
      if (currentBlock) blocks.push(currentBlock);
      blocks.push({
        type: "heading",
        content: headingMatch[2],
        level: headingMatch[1].length,
      });
      currentBlock = null;
      continue;
    }

    // Blockquote
    if (line.startsWith("> ")) {
      if (currentBlock?.type !== "blockquote") {
        if (currentBlock) blocks.push(currentBlock);
        currentBlock = { type: "blockquote", content: "" };
      }
      currentBlock.content +=
        (currentBlock.content ? "\n" : "") + line.slice(2);
      continue;
    }

    // List item
    if (line.match(/^[\s]*[-*+]\s+/) || line.match(/^[\s]*\d+\.\s+/)) {
      if (currentBlock?.type !== "list") {
        if (currentBlock) blocks.push(currentBlock);
        currentBlock = { type: "list", content: "" };
      }
      currentBlock.content += (currentBlock.content ? "\n" : "") + line;
      continue;
    }

    // Regular text
    if (line.trim() || currentBlock?.type === "text") {
      if (currentBlock?.type !== "text") {
        if (currentBlock) blocks.push(currentBlock);
        currentBlock = { type: "text", content: "" };
      }
      currentBlock.content += (currentBlock.content ? "\n" : "") + line;
    } else if (currentBlock) {
      blocks.push(currentBlock);
      currentBlock = null;
    }
  }

  if (currentBlock) {
    blocks.push(currentBlock);
  }

  // Cache the result (with size limit)
  if (RENDER_CACHE.size >= CACHE_MAX_SIZE) {
    const firstKey = RENDER_CACHE.keys().next().value;
    if (firstKey) RENDER_CACHE.delete(firstKey);
  }
  RENDER_CACHE.set(cacheKey, blocks);

  return blocks;
}

/**
 * Apply inline markdown formatting
 */
function renderInlineMarkdown(text: string): React.ReactNode {
  // Process inline elements: bold, italic, code, links
  const parts: React.ReactNode[] = [];
  let remaining = text;
  let key = 0;

  while (remaining) {
    // Inline code (backticks)
    const codeMatch = remaining.match(/`([^`]+)`/);
    if (codeMatch && codeMatch.index !== undefined) {
      if (codeMatch.index > 0) {
        parts.push(remaining.slice(0, codeMatch.index));
      }
      parts.push(
        <code
          key={key++}
          className="px-1.5 py-0.5 bg-grid-surface rounded text-sm font-mono"
        >
          {codeMatch[1]}
        </code>
      );
      remaining = remaining.slice(codeMatch.index + codeMatch[0].length);
      continue;
    }

    // Bold (**text** or __text__)
    const boldMatch = remaining.match(/\*\*([^*]+)\*\*|__([^_]+)__/);
    if (boldMatch && boldMatch.index !== undefined) {
      if (boldMatch.index > 0) {
        parts.push(remaining.slice(0, boldMatch.index));
      }
      parts.push(
        <strong key={key++} className="font-semibold">
          {boldMatch[1] || boldMatch[2]}
        </strong>
      );
      remaining = remaining.slice(boldMatch.index + boldMatch[0].length);
      continue;
    }

    // Italic (*text* or _text_)
    const italicMatch = remaining.match(/\*([^*]+)\*|_([^_]+)_/);
    if (italicMatch && italicMatch.index !== undefined) {
      if (italicMatch.index > 0) {
        parts.push(remaining.slice(0, italicMatch.index));
      }
      parts.push(
        <em key={key++} className="italic">
          {italicMatch[1] || italicMatch[2]}
        </em>
      );
      remaining = remaining.slice(italicMatch.index + italicMatch[0].length);
      continue;
    }

    // Links [text](url)
    const linkMatch = remaining.match(/\[([^\]]+)\]\(([^)]+)\)/);
    if (linkMatch && linkMatch.index !== undefined) {
      if (linkMatch.index > 0) {
        parts.push(remaining.slice(0, linkMatch.index));
      }
      parts.push(
        <a
          key={key++}
          href={linkMatch[2]}
          target="_blank"
          rel="noopener noreferrer"
          className="text-grid-accent hover:underline"
        >
          {linkMatch[1]}
        </a>
      );
      remaining = remaining.slice(linkMatch.index + linkMatch[0].length);
      continue;
    }

    // No more matches, add remaining text
    parts.push(remaining);
    break;
  }

  return parts;
}

// ============ Sub-Components ============

/**
 * Code block with copy button and optional syntax highlighting
 */
const CodeBlock = memo(function CodeBlock({
  code,
  language,
  enableHighlighting = true,
}: CodeBlockProps) {
  const [copied, setCopied] = useState(false);
  const [highlightedCode, setHighlightedCode] = useState<string | null>(null);
  const highlightTimeoutRef = useRef<ReturnType<typeof setTimeout> | number>();

  // Async syntax highlighting
  useEffect(() => {
    if (!enableHighlighting || !language) {
      setHighlightedCode(null);
      return;
    }

    // Use requestIdleCallback for non-blocking highlighting
    const scheduleHighlight = () => {
      if ("requestIdleCallback" in window) {
        highlightTimeoutRef.current = window.requestIdleCallback(
          () => {
            // Simple syntax highlighting (can be replaced with Prism/Shiki)
            const highlighted = highlightSyntax(code, language);
            setHighlightedCode(highlighted);
          },
          { timeout: HIGHLIGHT_DELAY * 10 }
        );
      } else {
        highlightTimeoutRef.current = setTimeout(() => {
          const highlighted = highlightSyntax(code, language);
          setHighlightedCode(highlighted);
        }, HIGHLIGHT_DELAY);
      }
    };

    scheduleHighlight();

    return () => {
      if (highlightTimeoutRef.current !== undefined) {
        if ("cancelIdleCallback" in window && typeof highlightTimeoutRef.current === "number") {
          window.cancelIdleCallback(highlightTimeoutRef.current);
        } else {
          clearTimeout(highlightTimeoutRef.current);
        }
      }
    };
  }, [code, language, enableHighlighting]);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Silently fail
    }
  }, [code]);

  // Handle mermaid diagrams
  if (language === "mermaid") {
    return (
      <div className="relative my-2">
        <MermaidDiagram code={code} />
      </div>
    );
  }

  return (
    <div className="relative my-2 group">
      {language && (
        <div className="absolute top-0 left-0 px-2 py-1 text-xs text-grid-muted bg-grid-surface/80 rounded-tl-lg rounded-br-lg">
          {language}
        </div>
      )}
      <button
        onClick={handleCopy}
        className="absolute top-2 right-2 p-1.5 rounded bg-grid-panel/80 opacity-0 group-hover:opacity-100 transition-opacity"
        title={copied ? "已复制" : "复制代码"}
        aria-label={copied ? "已复制" : "复制代码"}
      >
        {copied ? (
          <Check className="w-3.5 h-3.5 text-grid-success" />
        ) : (
          <Copy className="w-3.5 h-3.5 text-grid-muted" />
        )}
      </button>
      <pre className="p-4 pt-7 bg-grid-surface rounded-lg overflow-auto text-xs font-mono">
        {highlightedCode ? (
          <code
            dangerouslySetInnerHTML={{
              __html: DOMPurify.sanitize(highlightedCode, DOMPURIFY_CONFIG),
            }}
          />
        ) : (
          <code>{code}</code>
        )}
      </pre>
    </div>
  );
});

/**
 * Simple syntax highlighter (can be replaced with Prism/Shiki for better results)
 */
function highlightSyntax(code: string, language: string): string {
  // Basic keyword highlighting for common languages
  const keywords: Record<string, string[]> = {
    javascript: [
      "const",
      "let",
      "var",
      "function",
      "return",
      "if",
      "else",
      "for",
      "while",
      "class",
      "import",
      "export",
      "default",
      "async",
      "await",
      "try",
      "catch",
      "throw",
      "new",
      "this",
      "true",
      "false",
      "null",
      "undefined",
    ],
    typescript: [
      "const",
      "let",
      "var",
      "function",
      "return",
      "if",
      "else",
      "for",
      "while",
      "class",
      "import",
      "export",
      "default",
      "async",
      "await",
      "try",
      "catch",
      "throw",
      "new",
      "this",
      "true",
      "false",
      "null",
      "undefined",
      "interface",
      "type",
      "extends",
      "implements",
      "public",
      "private",
      "protected",
    ],
    python: [
      "def",
      "class",
      "return",
      "if",
      "elif",
      "else",
      "for",
      "while",
      "import",
      "from",
      "as",
      "try",
      "except",
      "raise",
      "with",
      "True",
      "False",
      "None",
      "and",
      "or",
      "not",
      "in",
      "is",
      "lambda",
      "async",
      "await",
    ],
    sql: [
      "SELECT",
      "FROM",
      "WHERE",
      "INSERT",
      "UPDATE",
      "DELETE",
      "CREATE",
      "DROP",
      "ALTER",
      "TABLE",
      "INDEX",
      "JOIN",
      "LEFT",
      "RIGHT",
      "INNER",
      "OUTER",
      "ON",
      "AND",
      "OR",
      "NOT",
      "NULL",
      "AS",
      "ORDER",
      "BY",
      "GROUP",
      "HAVING",
      "LIMIT",
    ],
  };

  const langKeywords = keywords[language] || [];
  if (langKeywords.length === 0) return escapeHtml(code);

  let result = escapeHtml(code);

  // Highlight strings (double and single quotes)
  result = result.replace(
    /(&quot;[^&]*&quot;|'[^']*'|`[^`]*`)/g,
    '<span class="text-grid-success">$1</span>'
  );

  // Highlight comments
  result = result.replace(
    /(\/\/.*$|#.*$|\/\*[\s\S]*?\*\/)/gm,
    '<span class="text-grid-muted">$1</span>'
  );

  // Highlight numbers
  result = result.replace(
    /\b(\d+\.?\d*)\b/g,
    '<span class="text-grid-warning">$1</span>'
  );

  // Highlight keywords
  for (const keyword of langKeywords) {
    const regex = new RegExp(`\\b(${keyword})\\b`, "g");
    result = result.replace(
      regex,
      '<span class="text-grid-accent font-medium">$1</span>'
    );
  }

  return result;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// ============ Main Component ============

export const MarkdownRenderer = memo(function MarkdownRenderer({
  content,
  isStreaming = false,
  truncateAt = 0,
  enableHighlighting = true,
  className = "",
}: MarkdownRendererProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [renderedChunks, setRenderedChunks] = useState<number>(0);
  const chunkTimeoutRef = useRef<number>();

  // Check if content should be truncated
  const shouldTruncate = truncateAt > 0 && content.length > truncateAt;
  const displayContent =
    shouldTruncate && !isExpanded ? content.slice(0, truncateAt) : content;

  // Parse markdown blocks
  const blocks = useMemo(
    () => parseMarkdown(displayContent),
    [displayContent]
  );

  // Incremental rendering for streaming content
  useEffect(() => {
    if (!isStreaming) {
      setRenderedChunks(blocks.length);
      return;
    }

    // Incrementally reveal chunks during streaming
    const totalChunks = Math.ceil(content.length / CHUNK_SIZE);
    setRenderedChunks(Math.min(blocks.length, totalChunks));

    const scheduleNextChunk = () => {
      chunkTimeoutRef.current = window.setTimeout(() => {
        setRenderedChunks((prev) => Math.min(prev + 1, blocks.length));
      }, HIGHLIGHT_DELAY * 2);
    };

    if (renderedChunks < blocks.length) {
      scheduleNextChunk();
    }

    return () => {
      if (chunkTimeoutRef.current) {
        clearTimeout(chunkTimeoutRef.current);
      }
    };
  }, [isStreaming, content.length, blocks.length, renderedChunks]);

  // Render a single block
  const renderBlock = (block: ParsedBlock, index: number): React.ReactNode => {
    switch (block.type) {
      case "code":
        return (
          <CodeBlock
            key={index}
            code={block.content}
            language={block.language}
            enableHighlighting={enableHighlighting}
          />
        );

      case "heading": {
        const level = Math.min(Math.max(block.level ?? 1, 1), 6);
        const HeadingTag = `h${level}` as "h1" | "h2" | "h3" | "h4" | "h5" | "h6";
        const headingClasses: Record<number, string> = {
          1: "text-xl font-bold mt-4 mb-2",
          2: "text-lg font-bold mt-3 mb-2",
          3: "text-base font-semibold mt-3 mb-1",
          4: "text-sm font-semibold mt-2 mb-1",
          5: "text-sm font-medium mt-2 mb-1",
          6: "text-xs font-medium mt-2 mb-1",
        };
        return (
          <HeadingTag
            key={index}
            className={headingClasses[level] || headingClasses[3]}
          >
            {renderInlineMarkdown(block.content)}
          </HeadingTag>
        );
      }

      case "blockquote":
        return (
          <blockquote
            key={index}
            className="border-l-4 border-grid-accent/50 pl-4 my-2 text-grid-muted italic"
          >
            {block.content.split("\n").map((line, i) => (
              <p key={i}>{renderInlineMarkdown(line)}</p>
            ))}
          </blockquote>
        );

      case "list":
        return (
          <ul key={index} className="list-disc list-inside my-2 space-y-1">
            {block.content.split("\n").map((line, i) => {
              const trimmed = line.replace(/^[\s]*[-*+]\s+/, "").replace(/^\d+\.\s+/, "");
              return (
                <li key={i} className="text-sm">
                  {renderInlineMarkdown(trimmed)}
                </li>
              );
            })}
          </ul>
        );

      case "text":
      default:
        return (
          <div key={index} className="my-1">
            {block.content.split("\n\n").map((paragraph, i) => (
              <p key={i} className="mb-2 last:mb-0">
                {renderInlineMarkdown(paragraph)}
              </p>
            ))}
          </div>
        );
    }
  };

  return (
    <div className={`markdown-content ${className}`}>
      {blocks.slice(0, renderedChunks).map(renderBlock)}

      {/* Streaming indicator */}
      {isStreaming && renderedChunks < blocks.length && (
        <span className="inline-block w-1.5 h-4 ml-0.5 bg-grid-accent animate-pulse" />
      )}

      {/* Truncation toggle */}
      {shouldTruncate && (
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="flex items-center gap-1 mt-2 text-xs text-grid-accent hover:text-grid-accent/80 transition-colors"
        >
          {isExpanded ? (
            <>
              <ChevronUp className="w-3 h-3" />
              收起
            </>
          ) : (
            <>
              <ChevronDown className="w-3 h-3" />
              展开更多 ({content.length - truncateAt} 字符)
            </>
          )}
        </button>
      )}
    </div>
  );
});

export default MarkdownRenderer;
