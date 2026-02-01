/**
 * KnowledgeBaseSelector - 知识库选择器组件
 *
 * 用于聊天输入框中快速选择关联的知识库。
 */

import { useState, useRef, useEffect, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";

// ============================================
// Types
// ============================================

export interface KnowledgeBaseSelectorProps {
  /** Custom class name */
  className?: string;
  /** Compact mode for mobile */
  compact?: boolean;
}

// ============================================
// Main Component
// ============================================

export function KnowledgeBaseSelector({
  className = "",
  compact = false,
}: KnowledgeBaseSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const datasets = useChatStore((state) => state.knowledgeBase.datasets);
  const selectedDatasetIds = useChatStore((state) => state.knowledgeBase.selectedDatasetIds);
  const status = useChatStore((state) => state.knowledgeBase.status);

  const selectDataset = useChatStore((state) => state.selectDataset);
  const deselectDataset = useChatStore((state) => state.deselectDataset);
  const openKnowledgeBasePanel = useChatStore((state) => state.openKnowledgeBasePanel);
  const loadDatasets = useChatStore((state) => state.loadDatasets);

  // 首次点击时加载数据集
  const handleOpen = useCallback(() => {
    if (status === "idle") {
      loadDatasets();
    }
    setIsOpen(true);
  }, [status, loadDatasets]);

  // 点击外部关闭
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    if (isOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [isOpen]);

  const handleToggle = useCallback(
    (datasetId: string) => {
      if (selectedDatasetIds.includes(datasetId)) {
        deselectDataset(datasetId);
      } else {
        selectDataset(datasetId);
      }
    },
    [selectedDatasetIds, selectDataset, deselectDataset]
  );

  const selectedCount = selectedDatasetIds.length;
  const hasSelection = selectedCount > 0;

  return (
    <div ref={dropdownRef} className={`relative ${className}`}>
      {/* Trigger Button */}
      <button
        onClick={handleOpen}
        className={`flex items-center gap-1.5 px-2 py-1.5 text-sm rounded-lg transition-colors ${
          hasSelection
            ? "bg-grid-accent/10 text-grid-accent hover:bg-grid-accent/20"
            : "text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover"
        }`}
        title={hasSelection ? `已选择 ${selectedCount} 个知识库` : "选择知识库"}
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"
          />
        </svg>
        {!compact && (
          <span>
            {hasSelection ? `${selectedCount} 个知识库` : "知识库"}
          </span>
        )}
        {hasSelection && (
          <span className="flex items-center justify-center w-4 h-4 text-xs font-medium bg-grid-accent text-white rounded-full">
            {selectedCount}
          </span>
        )}
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="absolute bottom-full left-0 mb-2 w-64 bg-grid-surface border border-grid-border rounded-lg shadow-lg z-50">
          {/* Header */}
          <div className="flex items-center justify-between px-3 py-2 border-b border-grid-border">
            <span className="text-sm font-medium text-grid-text">选择知识库</span>
            <button
              onClick={() => {
                setIsOpen(false);
                openKnowledgeBasePanel();
              }}
              className="text-xs text-grid-accent hover:underline"
            >
              管理
            </button>
          </div>

          {/* List */}
          <div className="max-h-48 overflow-y-auto">
            {datasets.length === 0 ? (
              <div className="px-3 py-4 text-center text-sm text-grid-text-secondary">
                <p>暂无知识库</p>
                <button
                  onClick={() => {
                    setIsOpen(false);
                    openKnowledgeBasePanel();
                  }}
                  className="mt-2 text-grid-accent hover:underline"
                >
                  创建知识库
                </button>
              </div>
            ) : (
              <div className="py-1">
                {datasets.map((dataset) => {
                  const isSelected = selectedDatasetIds.includes(dataset.id);
                  return (
                    <button
                      key={dataset.id}
                      onClick={() => handleToggle(dataset.id)}
                      className={`w-full flex items-center gap-3 px-3 py-2 text-left hover:bg-grid-hover transition-colors ${
                        isSelected ? "bg-grid-accent/5" : ""
                      }`}
                    >
                      {/* Checkbox */}
                      <div
                        className={`w-4 h-4 rounded border-2 flex items-center justify-center transition-colors ${
                          isSelected
                            ? "border-grid-accent bg-grid-accent"
                            : "border-grid-border"
                        }`}
                      >
                        {isSelected && (
                          <svg
                            className="w-2.5 h-2.5 text-white"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={3}
                              d="M5 13l4 4L19 7"
                            />
                          </svg>
                        )}
                      </div>

                      {/* Info */}
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-grid-text truncate">
                          {dataset.name}
                        </div>
                        <div className="text-xs text-grid-text-tertiary">
                          {dataset.document_count} 文档 · {dataset.chunk_count} 片段
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Footer */}
          {hasSelection && (
            <div className="px-3 py-2 border-t border-grid-border">
              <p className="text-xs text-grid-text-secondary">
                已选择的知识库将用于增强 AI 回答
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default KnowledgeBaseSelector;
