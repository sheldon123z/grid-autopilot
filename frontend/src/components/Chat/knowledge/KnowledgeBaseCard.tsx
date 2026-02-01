/**
 * KnowledgeBaseCard - 单个知识库卡片组件
 *
 * 显示知识库的基本信息，支持选择、查看文档、删除等操作。
 */

import type { Dataset } from "@/services/ragflowApi";

// ============================================
// Types
// ============================================

export interface KnowledgeBaseCardProps {
  /** Dataset data */
  dataset: Dataset;
  /** Whether this dataset is selected for chat context */
  isSelected: boolean;
  /** Toggle selection callback */
  onToggleSelect: () => void;
  /** View documents callback */
  onViewDocuments: () => void;
  /** Delete callback */
  onDelete: () => void;
}

// ============================================
// Constants
// ============================================

const CHUNK_METHOD_LABELS: Record<string, string> = {
  naive: "通用",
  qa: "问答对",
  paper: "论文",
  book: "书籍",
  laws: "法规",
  table: "表格",
  "knowledge-graph": "知识图谱",
};

// ============================================
// Main Component
// ============================================

export function KnowledgeBaseCard({
  dataset,
  isSelected,
  onToggleSelect,
  onViewDocuments,
  onDelete,
}: KnowledgeBaseCardProps) {
  const chunkMethodLabel = CHUNK_METHOD_LABELS[dataset.chunk_method] || dataset.chunk_method;

  // 格式化日期
  const formattedDate = new Date(dataset.update_date || dataset.create_date).toLocaleDateString(
    "zh-CN",
    {
      month: "short",
      day: "numeric",
    }
  );

  return (
    <div
      className={`group relative p-3 rounded-lg border transition-all cursor-pointer ${
        isSelected
          ? "border-grid-accent bg-grid-accent/5 shadow-sm"
          : "border-grid-border bg-grid-surface hover:border-grid-border-hover hover:shadow-sm"
      }`}
      onClick={onToggleSelect}
    >
      <div className="flex items-start gap-3">
        {/* Selection Checkbox */}
        <div
          className={`mt-0.5 w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${
            isSelected
              ? "border-grid-accent bg-grid-accent"
              : "border-grid-border group-hover:border-grid-text-secondary"
          }`}
        >
          {isSelected && (
            <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
            </svg>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-medium text-grid-text truncate">{dataset.name}</h3>
            <span className="flex-shrink-0 px-1.5 py-0.5 text-xs rounded bg-grid-hover text-grid-text-secondary">
              {chunkMethodLabel}
            </span>
          </div>

          {/* Description */}
          {dataset.description && (
            <p className="text-sm text-grid-text-secondary line-clamp-2 mb-2">
              {dataset.description}
            </p>
          )}

          {/* Stats */}
          <div className="flex items-center gap-4 text-xs text-grid-text-tertiary">
            <span className="flex items-center gap-1">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              {dataset.document_count} 文档
            </span>
            <span className="flex items-center gap-1">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 6h16M4 10h16M4 14h16M4 18h16"
                />
              </svg>
              {dataset.chunk_count} 片段
            </span>
            <span className="flex items-center gap-1">
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              {formattedDate}
            </span>
          </div>
        </div>

        {/* Actions (visible on hover) */}
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onViewDocuments();
            }}
            className="p-1.5 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded transition-colors"
            title="查看文档"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
              />
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
              />
            </svg>
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="p-1.5 text-grid-text-secondary hover:text-red-600 hover:bg-red-50 rounded transition-colors"
            title="删除"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
}

export default KnowledgeBaseCard;
