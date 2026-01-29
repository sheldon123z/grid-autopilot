/**
 * DocumentList - 文档列表组件
 *
 * 显示知识库中的文档列表，包含解析状态、操作按钮。
 */

import { useEffect, useState, useCallback } from "react";
import { useChatStore } from "@/stores/chatStore";
import { ragflowApi, type Document } from "@/services/ragflowApi";
import { DocumentUploader } from "./DocumentUploader";

// ============================================
// Types
// ============================================

export interface DocumentListProps {
  /** Dataset ID */
  datasetId: string;
  /** Custom class name */
  className?: string;
}

// ============================================
// Constants
// ============================================

const STATUS_CONFIG: Record<
  Document["status"],
  { label: string; color: string; bgColor: string }
> = {
  UNSTART: { label: "待解析", color: "text-gray-600", bgColor: "bg-gray-100" },
  RUNNING: { label: "解析中", color: "text-blue-600", bgColor: "bg-blue-100" },
  DONE: { label: "已完成", color: "text-green-600", bgColor: "bg-green-100" },
  FAIL: { label: "失败", color: "text-red-600", bgColor: "bg-red-100" },
};

// ============================================
// Main Component
// ============================================

export function DocumentList({ datasetId, className = "" }: DocumentListProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [isDeleting, setIsDeleting] = useState<string | null>(null);
  const [isParsing, setIsParsing] = useState(false);

  const documents = useChatStore((state) => state.knowledgeBase.currentDatasetDocuments);
  const isLoading = useChatStore((state) => state.knowledgeBase.isLoadingDocuments);
  const datasets = useChatStore((state) => state.knowledgeBase.datasets);

  const loadDatasetDocuments = useChatStore((state) => state.loadDatasetDocuments);
  const deleteDocument = useChatStore((state) => state.deleteDocument);

  const currentDataset = datasets.find((d) => d.id === datasetId);

  // 加载文档列表
  useEffect(() => {
    loadDatasetDocuments(datasetId);
  }, [datasetId, loadDatasetDocuments]);

  // 过滤文档
  const filteredDocuments = searchQuery
    ? documents.filter((doc) =>
        doc.name.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : documents;

  // 刷新文档列表
  const handleRefresh = useCallback(() => {
    loadDatasetDocuments(datasetId);
  }, [datasetId, loadDatasetDocuments]);

  // 解析所有文档
  const handleParseAll = useCallback(async () => {
    setIsParsing(true);
    try {
      await ragflowApi.parseDocuments(datasetId);
      // 等待一下再刷新，让后端有时间更新状态
      setTimeout(() => {
        loadDatasetDocuments(datasetId);
        setIsParsing(false);
      }, 1000);
    } catch (error) {
      console.error("Parse failed:", error);
      setIsParsing(false);
    }
  }, [datasetId, loadDatasetDocuments]);

  // 删除文档
  const handleDelete = useCallback(
    async (documentId: string) => {
      if (!window.confirm("确定要删除这个文档吗？")) return;

      setIsDeleting(documentId);
      try {
        await deleteDocument(datasetId, documentId);
      } finally {
        setIsDeleting(null);
      }
    },
    [datasetId, deleteDocument]
  );

  // 上传完成回调
  const handleUploadComplete = useCallback(() => {
    loadDatasetDocuments(datasetId);
  }, [datasetId, loadDatasetDocuments]);

  // 格式化文件大小
  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  };

  // 有未解析的文档
  const hasUnparsedDocs = documents.some((d) => d.status === "UNSTART");
  const hasRunningDocs = documents.some((d) => d.status === "RUNNING");

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Header Info */}
      {currentDataset && (
        <div className="px-4 py-3 border-b border-grid-border bg-grid-surface/50">
          <h3 className="font-medium text-grid-text">{currentDataset.name}</h3>
          {currentDataset.description && (
            <p className="text-sm text-grid-text-secondary mt-0.5 line-clamp-2">
              {currentDataset.description}
            </p>
          )}
          <div className="flex items-center gap-4 mt-2 text-xs text-grid-text-tertiary">
            <span>{documents.length} 文档</span>
            <span>{currentDataset.chunk_count} 片段</span>
          </div>
        </div>
      )}

      {/* Upload Section */}
      <div className="px-4 py-3 border-b border-grid-border">
        <DocumentUploader
          datasetId={datasetId}
          onUploadComplete={handleUploadComplete}
        />
      </div>

      {/* Search & Actions */}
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
            placeholder="搜索文档..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 text-sm bg-grid-input border border-grid-border rounded-lg focus:outline-none focus:ring-2 focus:ring-grid-accent focus:border-transparent"
          />
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between">
          <span className="text-xs text-grid-text-secondary">
            {filteredDocuments.length} 个文档
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="p-1.5 text-grid-text-secondary hover:text-grid-text hover:bg-grid-hover rounded transition-colors disabled:opacity-50"
              title="刷新"
            >
              <svg
                className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`}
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
            {(hasUnparsedDocs || hasRunningDocs) && (
              <button
                onClick={handleParseAll}
                disabled={isParsing || hasRunningDocs}
                className="flex items-center gap-1 px-3 py-1.5 text-sm font-medium text-white bg-grid-accent hover:bg-grid-accent-hover rounded-lg transition-colors disabled:opacity-50"
              >
                {isParsing || hasRunningDocs ? (
                  <>
                    <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
                    解析中
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                      />
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    解析全部
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Document List */}
      <div className="flex-1 overflow-y-auto">
        {isLoading && documents.length === 0 ? (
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
        ) : filteredDocuments.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-32 text-grid-text-secondary">
            <span className="text-3xl mb-2">📄</span>
            <p className="text-sm">
              {searchQuery ? "未找到匹配的文档" : "暂无文档，请上传"}
            </p>
          </div>
        ) : (
          <div className="divide-y divide-grid-border">
            {filteredDocuments.map((doc) => {
              const statusConfig = STATUS_CONFIG[doc.status];
              return (
                <div
                  key={doc.id}
                  className="group px-4 py-3 hover:bg-grid-hover/50 transition-colors"
                >
                  <div className="flex items-start gap-3">
                    {/* File Icon */}
                    <div className="flex-shrink-0 mt-0.5">
                      <svg
                        className="w-5 h-5 text-grid-text-secondary"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                        />
                      </svg>
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm text-grid-text truncate">
                          {doc.name}
                        </span>
                        <span
                          className={`flex-shrink-0 px-1.5 py-0.5 text-xs rounded ${statusConfig.bgColor} ${statusConfig.color}`}
                        >
                          {statusConfig.label}
                        </span>
                      </div>

                      {/* Progress for running */}
                      {doc.status === "RUNNING" && (
                        <div className="mt-2">
                          <div className="h-1 bg-grid-border rounded-full overflow-hidden">
                            <div
                              className="h-full bg-blue-500 transition-all duration-300"
                              style={{ width: `${doc.progress}%` }}
                            />
                          </div>
                          {doc.progress_msg && (
                            <p className="text-xs text-grid-text-tertiary mt-1">
                              {doc.progress_msg}
                            </p>
                          )}
                        </div>
                      )}

                      {/* Stats */}
                      <div className="flex items-center gap-4 mt-1 text-xs text-grid-text-tertiary">
                        <span>{formatSize(doc.size)}</span>
                        {doc.chunk_count > 0 && <span>{doc.chunk_count} 片段</span>}
                        {doc.token_count > 0 && <span>{doc.token_count} Token</span>}
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        onClick={() => handleDelete(doc.id)}
                        disabled={isDeleting === doc.id}
                        className="p-1.5 text-grid-text-secondary hover:text-red-600 hover:bg-red-50 rounded transition-colors disabled:opacity-50"
                        title="删除"
                      >
                        {isDeleting === doc.id ? (
                          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
                              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                            />
                          </svg>
                        ) : (
                          <svg
                            className="w-4 h-4"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={2}
                              d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                            />
                          </svg>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentList;
