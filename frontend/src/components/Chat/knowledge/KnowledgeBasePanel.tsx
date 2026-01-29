/**
 * KnowledgeBasePanel - 知识库管理侧边栏面板
 *
 * 提供知识库的浏览、选择、管理功能。
 * 可从聊天界面侧边滑出。
 */

import { useEffect, useCallback } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useChatStore } from "@/stores/chatStore";
import { KnowledgeBaseList } from "./KnowledgeBaseList";
import { DocumentList } from "./DocumentList";

// ============================================
// Types
// ============================================

export interface KnowledgeBasePanelProps {
  /** Custom class name */
  className?: string;
  /** Panel width in pixels */
  width?: number;
}

// ============================================
// Main Component
// ============================================

export function KnowledgeBasePanel({
  className = "",
  width = 360,
}: KnowledgeBasePanelProps) {
  const isPanelOpen = useChatStore((state) => state.knowledgeBase.isPanelOpen);
  const viewingDatasetId = useChatStore((state) => state.knowledgeBase.viewingDatasetId);
  const health = useChatStore((state) => state.knowledgeBase.health);
  const status = useChatStore((state) => state.knowledgeBase.status);
  const errorMessage = useChatStore((state) => state.knowledgeBase.errorMessage);

  const closeKnowledgeBasePanel = useChatStore((state) => state.closeKnowledgeBasePanel);
  const checkKnowledgeBaseHealth = useChatStore((state) => state.checkKnowledgeBaseHealth);
  const loadDatasets = useChatStore((state) => state.loadDatasets);
  const setViewingDataset = useChatStore((state) => state.setViewingDataset);

  // 初始化：检查健康状态并加载数据集
  useEffect(() => {
    if (isPanelOpen && status === "idle") {
      checkKnowledgeBaseHealth().then(() => {
        loadDatasets();
      });
    }
  }, [isPanelOpen, status, checkKnowledgeBaseHealth, loadDatasets]);

  const handleBack = useCallback(() => {
    if (viewingDatasetId) {
      setViewingDataset(null);
    } else {
      closeKnowledgeBasePanel();
    }
  }, [viewingDatasetId, setViewingDataset, closeKnowledgeBasePanel]);

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === "Escape" && isPanelOpen) {
        handleBack();
      }
    },
    [isPanelOpen, handleBack]
  );

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown]);

  return (
    <AnimatePresence>
      {isPanelOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            className="fixed inset-0 bg-grid-bg/40 backdrop-blur-sm z-40"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={closeKnowledgeBasePanel}
          />

          {/* Panel */}
          <motion.aside
            className={`fixed left-0 top-0 h-full bg-grid-surface border-r border-grid-border shadow-2xl z-50 flex flex-col ${className}`}
            style={{ width }}
            initial={{ x: -width }}
            animate={{ x: 0 }}
            exit={{ x: -width }}
            transition={{ type: "spring", stiffness: 220, damping: 30 }}
          >
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-grid-border bg-grid-surface/80">
              <div className="flex items-center gap-2">
                {viewingDatasetId ? (
                  <button
                    onClick={handleBack}
                    className="p-1 hover:bg-grid-hover rounded transition-colors"
                    title="返回"
                  >
                    <svg
                      className="w-5 h-5 text-grid-text-secondary"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M15 19l-7-7 7-7"
                      />
                    </svg>
                  </button>
                ) : (
                  <span className="text-xl">📚</span>
                )}
                <h2 className="text-base font-semibold text-grid-text">
                  {viewingDatasetId ? "文档管理" : "知识库"}
                </h2>
              </div>

              <div className="flex items-center gap-2">
                {/* Health Status Indicator */}
                <div
                  className={`w-2 h-2 rounded-full ${
                    health?.status === "healthy"
                      ? "bg-green-500"
                      : health?.status === "degraded"
                        ? "bg-yellow-500"
                        : "bg-red-500"
                  }`}
                  title={health?.message || "服务状态"}
                />

                <button
                  onClick={closeKnowledgeBasePanel}
                  className="p-1 hover:bg-grid-hover rounded transition-colors"
                  title="关闭"
                >
                  <svg
                    className="w-5 h-5 text-grid-text-secondary"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              </div>
            </div>

            {/* Error Banner */}
            {errorMessage && (
              <div className="px-4 py-2 bg-red-50 border-b border-red-200">
                <p className="text-sm text-red-600">{errorMessage}</p>
              </div>
            )}

            {/* Content */}
            <div className="flex-1 overflow-hidden">
              {viewingDatasetId ? (
                <DocumentList datasetId={viewingDatasetId} />
              ) : (
                <KnowledgeBaseList />
              )}
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}

export default KnowledgeBasePanel;
