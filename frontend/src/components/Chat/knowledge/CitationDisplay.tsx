/**
 * CitationDisplay - 引用来源显示组件
 *
 * 显示 RAG 检索结果的引用来源，包括文档名、相关片段等。
 */

import { useState, useCallback } from "react";
import { AnimatePresence, motion } from "framer-motion";
import DOMPurify from "dompurify";

// DOMPurify configuration for safe HTML rendering (highlights)
const DOMPURIFY_HTML_CONFIG = {
  ALLOWED_TAGS: ["mark", "em", "strong", "b", "i", "span"],
  ALLOWED_ATTR: ["class"],
};

// ============================================
// Types
// ============================================

export interface Citation {
  id: string;
  content: string;
  similarity: number;
  document_id: string;
  document_name?: string;
  highlight?: string;
}

export interface CitationDisplayProps {
  /** List of citations */
  citations: Citation[];
  /** Whether the citations are collapsed by default */
  defaultCollapsed?: boolean;
  /** Custom class name */
  className?: string;
}

// ============================================
// Main Component
// ============================================

export function CitationDisplay({
  citations,
  defaultCollapsed = true,
  className = "",
}: CitationDisplayProps) {
  const [isExpanded, setIsExpanded] = useState(!defaultCollapsed);
  const [expandedCitation, setExpandedCitation] = useState<string | null>(null);

  const toggleCitation = useCallback((citationId: string) => {
    setExpandedCitation((prev) => (prev === citationId ? null : citationId));
  }, []);

  if (citations.length === 0) return null;

  // 格式化相似度
  const formatSimilarity = (similarity: number) => {
    return `${Math.round(similarity * 100)}%`;
  };

  // 获取相似度颜色
  const getSimilarityColor = (similarity: number) => {
    if (similarity >= 0.8) return "text-green-600 bg-green-100";
    if (similarity >= 0.6) return "text-yellow-600 bg-yellow-100";
    return "text-gray-600 bg-gray-100";
  };

  return (
    <div className={`rounded-lg border border-grid-border bg-grid-surface/50 ${className}`}>
      {/* Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between px-3 py-2 text-left hover:bg-grid-hover/50 transition-colors rounded-t-lg"
      >
        <div className="flex items-center gap-2">
          <svg
            className="w-4 h-4 text-grid-text-secondary"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
            />
          </svg>
          <span className="text-sm font-medium text-grid-text">
            参考来源
          </span>
          <span className="px-1.5 py-0.5 text-xs bg-grid-hover text-grid-text-secondary rounded">
            {citations.length}
          </span>
        </div>
        <svg
          className={`w-4 h-4 text-grid-text-secondary transition-transform ${
            isExpanded ? "rotate-180" : ""
          }`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </button>

      {/* Content */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-3 pb-3 space-y-2">
              {citations.map((citation, index) => (
                <div
                  key={citation.id}
                  className="rounded-lg border border-grid-border bg-white overflow-hidden"
                >
                  {/* Citation Header */}
                  <button
                    onClick={() => toggleCitation(citation.id)}
                    className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-grid-hover/30 transition-colors"
                  >
                    {/* Index */}
                    <span className="flex-shrink-0 w-5 h-5 flex items-center justify-center text-xs font-medium text-grid-accent bg-grid-accent/10 rounded">
                      {index + 1}
                    </span>

                    {/* Document Name */}
                    <span className="flex-1 text-sm text-grid-text truncate">
                      {citation.document_name || "未知文档"}
                    </span>

                    {/* Similarity Badge */}
                    <span
                      className={`flex-shrink-0 px-1.5 py-0.5 text-xs rounded ${getSimilarityColor(
                        citation.similarity
                      )}`}
                    >
                      {formatSimilarity(citation.similarity)}
                    </span>

                    {/* Expand Icon */}
                    <svg
                      className={`w-4 h-4 text-grid-text-tertiary transition-transform ${
                        expandedCitation === citation.id ? "rotate-180" : ""
                      }`}
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M19 9l-7 7-7-7"
                      />
                    </svg>
                  </button>

                  {/* Citation Content */}
                  <AnimatePresence>
                    {expandedCitation === citation.id && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.15 }}
                        className="overflow-hidden"
                      >
                        <div className="px-3 pb-3 pt-1 border-t border-grid-border">
                          {/* Highlighted content if available */}
                          {citation.highlight ? (
                            <div
                              className="text-sm text-grid-text-secondary leading-relaxed prose prose-sm max-w-none"
                              dangerouslySetInnerHTML={{
                                __html: DOMPurify.sanitize(
                                  citation.highlight,
                                  DOMPURIFY_HTML_CONFIG
                                ),
                              }}
                            />
                          ) : (
                            <p className="text-sm text-grid-text-secondary leading-relaxed">
                              {citation.content}
                            </p>
                          )}
                        </div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default CitationDisplay;
