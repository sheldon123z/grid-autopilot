/**
 * KnowledgeBaseList - 知识库列表组件
 *
 * 显示所有可用的知识库，支持选择、搜索和创建操作。
 */

import { useState, useMemo, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { KnowledgeBaseCard } from "./KnowledgeBaseCard";
import { CreateKnowledgeBaseDialog } from "./CreateKnowledgeBaseDialog";

// ============================================
// Types
// ============================================

export interface KnowledgeBaseListProps {
  /** Custom class name */
  className?: string;
}

// ============================================
// Main Component
// ============================================

export function KnowledgeBaseList({ className = "" }: KnowledgeBaseListProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [isCreateDialogOpen, setIsCreateDialogOpen] = useState(false);

  const datasets = useChatStore((state) => state.knowledgeBase.datasets);
  const selectedDatasetIds = useChatStore((state) => state.knowledgeBase.selectedDatasetIds);
  const isLoadingDatasets = useChatStore((state) => state.knowledgeBase.isLoadingDatasets);

  const selectDataset = useChatStore((state) => state.selectDataset);
  const deselectDataset = useChatStore((state) => state.deselectDataset);
  const loadDatasetDocuments = useChatStore((state) => state.loadDatasetDocuments);
  const refreshDatasets = useChatStore((state) => state.refreshDatasets);
  const deleteDataset = useChatStore((state) => state.deleteDataset);

  // 搜索过滤
  const filteredDatasets = useMemo(() => {
    if (!searchQuery.trim()) return datasets;
    const query = searchQuery.toLowerCase();
    return datasets.filter(
      (dataset) =>
        dataset.name.toLowerCase().includes(query) ||
        dataset.description?.toLowerCase().includes(query)
    );
  }, [datasets, searchQuery]);

  const handleToggleSelect = useCallback(
    (datasetId: string) => {
      if (selectedDatasetIds.includes(datasetId)) {
        deselectDataset(datasetId);
      } else {
        selectDataset(datasetId);
      }
    },
    [selectedDatasetIds, selectDataset, deselectDataset]
  );

  const handleViewDocuments = useCallback(
    (datasetId: string) => {
      loadDatasetDocuments(datasetId);
    },
    [loadDatasetDocuments]
  );

  const handleDelete = useCallback(
    async (datasetId: string) => {
      if (window.confirm("确定要删除这个知识库吗？此操作不可恢复。")) {
        await deleteDataset(datasetId);
      }
    },
    [deleteDataset]
  );

  const handleCreateSuccess = useCallback(() => {
    setIsCreateDialogOpen(false);
    refreshDatasets();
  }, [refreshDatasets]);

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Search & Actions Bar */}
      <div className="px-4 py-3 border-b border-grid-border space-y-3">
        {/* Search */}
        <div className="relative">
          <svg
            className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-text-secondary"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
          <input
            type="text"
            placeholder="搜索知识库..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent transition-all"
          />
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between">
          <span className="text-xs text-grid-text-secondary">
            {selectedDatasetIds.length > 0
              ? `已选择 ${selectedDatasetIds.length} 个知识库`
              : `共 ${datasets.length} 个知识库`}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={refreshDatasets}
              disabled={isLoadingDatasets}
              className="p-1.5 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded transition-colors disabled:opacity-50"
              title="刷新"
            >
              <svg
                className={`w-4 h-4 ${isLoadingDatasets ? "animate-spin" : ""}`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
            </button>
            <button
              onClick={() => setIsCreateDialogOpen(true)}
              className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-white bg-grid-accent hover:bg-grid-accent-hover rounded-lg transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 4v16m8-8H4"
                />
              </svg>
              新建
            </button>
          </div>
        </div>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto">
        {isLoadingDatasets && datasets.length === 0 ? (
          <div className="flex items-center justify-center h-32">
            <div className="flex items-center gap-2 text-grid-text-secondary">
              <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              <span className="text-sm">加载中...</span>
            </div>
          </div>
        ) : filteredDatasets.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-32 text-grid-text-secondary">
            <span className="text-3xl mb-2">📭</span>
            <p className="text-sm">
              {searchQuery ? "未找到匹配的知识库" : "暂无知识库"}
            </p>
            {!searchQuery && (
              <button
                onClick={() => setIsCreateDialogOpen(true)}
                className="mt-3 text-sm text-grid-accent hover:underline"
              >
                创建第一个知识库
              </button>
            )}
          </div>
        ) : (
          <div className="p-2 space-y-2">
            {filteredDatasets.map((dataset) => (
              <KnowledgeBaseCard
                key={dataset.id}
                dataset={dataset}
                isSelected={selectedDatasetIds.includes(dataset.id)}
                onToggleSelect={() => handleToggleSelect(dataset.id)}
                onViewDocuments={() => handleViewDocuments(dataset.id)}
                onDelete={() => handleDelete(dataset.id)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Create Dialog */}
      <CreateKnowledgeBaseDialog
        isOpen={isCreateDialogOpen}
        onClose={() => setIsCreateDialogOpen(false)}
        onSuccess={handleCreateSuccess}
      />
    </div>
  );
}

export default KnowledgeBaseList;
