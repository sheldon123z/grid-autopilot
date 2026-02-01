/**
 * TruncatedText - 长文本截断和展开组件
 *
 * 自动检测文本长度，超过阈值时显示截断内容和展开按钮。
 * 支持字符数和行数两种截断模式。
 */

import React, { useCallback, useMemo, useState } from "react";

// ============================================
// Types
// ============================================

export interface TruncatedTextProps {
  /** Text content to display */
  children: string;
  /** Maximum characters before truncation (default: 500) */
  maxChars?: number;
  /** Maximum lines before truncation (alternative to maxChars) */
  maxLines?: number;
  /** Text to show for expand button */
  expandText?: string;
  /** Text to show for collapse button */
  collapseText?: string;
  /** Whether to show character count */
  showCount?: boolean;
  /** Custom className for the container */
  className?: string;
  /** Custom className for the text */
  textClassName?: string;
  /** Custom className for the button */
  buttonClassName?: string;
  /** Called when expand state changes */
  onExpandChange?: (expanded: boolean) => void;
  /** Render custom expand/collapse button */
  renderButton?: (expanded: boolean, toggle: () => void) => React.ReactNode;
  /** Whether to animate expand/collapse */
  animate?: boolean;
}

// ============================================
// TruncatedText Component
// ============================================

/**
 * Component for truncating long text with expand/collapse functionality
 *
 * @example
 * ```tsx
 * <TruncatedText maxChars={200}>
 *   {longMessage}
 * </TruncatedText>
 *
 * <TruncatedText
 *   maxLines={3}
 *   expandText="Show more"
 *   collapseText="Show less"
 * >
 *   {longMessage}
 * </TruncatedText>
 * ```
 */
export function TruncatedText({
  children,
  maxChars = 500,
  maxLines,
  expandText = "展开全文",
  collapseText = "收起",
  showCount = false,
  className = "",
  textClassName = "",
  buttonClassName = "",
  onExpandChange,
  renderButton,
  animate = true,
}: TruncatedTextProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  // Determine if truncation is needed
  const { shouldTruncate, truncatedText, fullText } = useMemo(() => {
    const text = children || "";

    if (maxLines) {
      // Line-based truncation
      const lines = text.split("\n");
      if (lines.length > maxLines) {
        return {
          shouldTruncate: true,
          truncatedText: lines.slice(0, maxLines).join("\n"),
          fullText: text,
        };
      }
    } else if (text.length > maxChars) {
      // Character-based truncation
      // Find a good break point (word boundary)
      let breakPoint = maxChars;
      const lastSpace = text.lastIndexOf(" ", maxChars);
      if (lastSpace > maxChars * 0.8) {
        breakPoint = lastSpace;
      }

      return {
        shouldTruncate: true,
        truncatedText: text.slice(0, breakPoint),
        fullText: text,
      };
    }

    return {
      shouldTruncate: false,
      truncatedText: text,
      fullText: text,
    };
  }, [children, maxChars, maxLines]);

  const toggle = useCallback(() => {
    setIsExpanded((prev) => {
      const next = !prev;
      onExpandChange?.(next);
      return next;
    });
  }, [onExpandChange]);

  // If no truncation needed, just render the text
  if (!shouldTruncate) {
    return (
      <div className={className}>
        <span className={textClassName}>{fullText}</span>
      </div>
    );
  }

  const displayText = isExpanded ? fullText : truncatedText;
  const remainingChars = fullText.length - truncatedText.length;

  return (
    <div className={className}>
      {/* Text content */}
      <span
        className={`${textClassName} ${animate ? "transition-all duration-200" : ""}`}
      >
        {displayText}
        {!isExpanded && "..."}
      </span>

      {/* Character count */}
      {showCount && !isExpanded && (
        <span className="text-xs text-grid-text-secondary ml-1">
          (+{remainingChars} chars)
        </span>
      )}

      {/* Expand/Collapse button */}
      {renderButton ? (
        renderButton(isExpanded, toggle)
      ) : (
        <button
          onClick={toggle}
          className={`
            ml-2 text-sm text-grid-accent hover:text-grid-accent-hover
            hover:underline focus:outline-none focus:ring-2 focus:ring-grid-accent/50
            rounded px-1 transition-colors
            ${buttonClassName}
          `}
        >
          {isExpanded ? collapseText : expandText}
        </button>
      )}
    </div>
  );
}

// ============================================
// TruncatedMarkdown Component
// ============================================

export interface TruncatedMarkdownProps extends Omit<TruncatedTextProps, "children"> {
  /** Markdown content */
  content: string;
  /** Render function for markdown */
  renderMarkdown: (content: string) => React.ReactNode;
}

/**
 * Truncated markdown content with expand/collapse
 *
 * @example
 * ```tsx
 * <TruncatedMarkdown
 *   content={markdownContent}
 *   maxChars={300}
 *   renderMarkdown={(md) => <ReactMarkdown>{md}</ReactMarkdown>}
 * />
 * ```
 */
export function TruncatedMarkdown({
  content,
  maxChars = 500,
  maxLines,
  expandText = "展开全文",
  collapseText = "收起",
  showCount = false,
  className = "",
  textClassName = "",
  buttonClassName = "",
  onExpandChange,
  renderButton,
  renderMarkdown,
}: TruncatedMarkdownProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  // Determine if truncation is needed
  const { shouldTruncate, truncatedContent, fullContent } = useMemo(() => {
    const text = content || "";

    if (maxLines) {
      const lines = text.split("\n");
      if (lines.length > maxLines) {
        return {
          shouldTruncate: true,
          truncatedContent: lines.slice(0, maxLines).join("\n"),
          fullContent: text,
        };
      }
    } else if (text.length > maxChars) {
      // For markdown, try to find a good break point
      let breakPoint = maxChars;

      // Don't break in the middle of a code block
      const codeBlockStart = text.lastIndexOf("```", maxChars);
      const codeBlockEnd = text.indexOf("```", codeBlockStart + 3);
      if (codeBlockStart !== -1 && (codeBlockEnd === -1 || codeBlockEnd > maxChars)) {
        breakPoint = codeBlockStart;
      }

      // Try to break at paragraph
      const lastParagraph = text.lastIndexOf("\n\n", breakPoint);
      if (lastParagraph > breakPoint * 0.7) {
        breakPoint = lastParagraph;
      }

      return {
        shouldTruncate: true,
        truncatedContent: text.slice(0, breakPoint),
        fullContent: text,
      };
    }

    return {
      shouldTruncate: false,
      truncatedContent: text,
      fullContent: text,
    };
  }, [content, maxChars, maxLines]);

  const toggle = useCallback(() => {
    setIsExpanded((prev) => {
      const next = !prev;
      onExpandChange?.(next);
      return next;
    });
  }, [onExpandChange]);

  if (!shouldTruncate) {
    return (
      <div className={className}>
        <div className={textClassName}>{renderMarkdown(fullContent)}</div>
      </div>
    );
  }

  const displayContent = isExpanded ? fullContent : truncatedContent;
  const remainingChars = fullContent.length - truncatedContent.length;

  return (
    <div className={className}>
      <div className={textClassName}>
        {renderMarkdown(displayContent)}
        {!isExpanded && (
          <span className="text-grid-text-secondary">...</span>
        )}
      </div>

      <div className="mt-2 flex items-center gap-2">
        {showCount && !isExpanded && (
          <span className="text-xs text-grid-text-secondary">
            (+{remainingChars} chars)
          </span>
        )}

        {renderButton ? (
          renderButton(isExpanded, toggle)
        ) : (
          <button
            onClick={toggle}
            className={`
              text-sm text-grid-accent hover:text-grid-accent-hover
              hover:underline focus:outline-none focus:ring-2 focus:ring-grid-accent/50
              rounded px-1 transition-colors
              ${buttonClassName}
            `}
          >
            {isExpanded ? collapseText : expandText}
          </button>
        )}
      </div>
    </div>
  );
}

// ============================================
// useTruncation Hook
// ============================================

export interface UseTruncationOptions {
  /** Maximum characters */
  maxChars?: number;
  /** Maximum lines */
  maxLines?: number;
  /** Initial expanded state */
  initialExpanded?: boolean;
}

export interface UseTruncationResult {
  /** Whether text is expanded */
  isExpanded: boolean;
  /** Whether truncation is needed */
  shouldTruncate: boolean;
  /** Truncated text */
  truncatedText: string;
  /** Full text */
  fullText: string;
  /** Toggle expanded state */
  toggle: () => void;
  /** Set expanded state */
  setExpanded: (expanded: boolean) => void;
}

/**
 * Hook for custom truncation implementations
 */
export function useTruncation(
  text: string,
  options: UseTruncationOptions = {}
): UseTruncationResult {
  const { maxChars = 500, maxLines, initialExpanded = false } = options;

  const [isExpanded, setIsExpanded] = useState(initialExpanded);

  const { shouldTruncate, truncatedText, fullText } = useMemo(() => {
    if (maxLines) {
      const lines = text.split("\n");
      if (lines.length > maxLines) {
        return {
          shouldTruncate: true,
          truncatedText: lines.slice(0, maxLines).join("\n"),
          fullText: text,
        };
      }
    } else if (text.length > maxChars) {
      let breakPoint = maxChars;
      const lastSpace = text.lastIndexOf(" ", maxChars);
      if (lastSpace > maxChars * 0.8) {
        breakPoint = lastSpace;
      }

      return {
        shouldTruncate: true,
        truncatedText: text.slice(0, breakPoint),
        fullText: text,
      };
    }

    return {
      shouldTruncate: false,
      truncatedText: text,
      fullText: text,
    };
  }, [text, maxChars, maxLines]);

  const toggle = useCallback(() => {
    setIsExpanded((prev) => !prev);
  }, []);

  return {
    isExpanded,
    shouldTruncate,
    truncatedText,
    fullText,
    toggle,
    setExpanded: setIsExpanded,
  };
}

export default TruncatedText;
