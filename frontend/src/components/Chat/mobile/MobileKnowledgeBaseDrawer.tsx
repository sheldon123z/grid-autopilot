/**
 * MobileKnowledgeBaseDrawer - 移动端知识库抽屉组件
 *
 * 从底部滑出的知识库管理抽屉，适配移动端操作习惯。
 */

import { useEffect, useCallback } from "react";
import { motion, AnimatePresence, PanInfo } from "framer-motion";
import { X, ChevronLeft } from "lucide-react";
import { useChatStore } from "@/stores/chatStore";
import { KnowledgeBaseList } from "../knowledge/KnowledgeBaseList";
import { DocumentList } from "../knowledge/DocumentList";

// ============================================
// Types
// ============================================

export interface MobileKnowledgeBaseDrawerProps {
  /** Whether the drawer is open */
  isOpen: boolean;
  /** Close callback */
  onClose: () => void;
}

// ============================================
// Main Component
// ============================================

export function MobileKnowledgeBaseDrawer({
  isOpen,
  onClose,
}: MobileKnowledgeBaseDrawerProps) {
  const viewingDatasetId = useChatStore((state) => state.knowledgeBase.viewingDatasetId);
  const health = useChatStore((state) => state.knowledgeBase.health);
  const status = useChatStore((state) => state.knowledgeBase.status);

  const checkKnowledgeBaseHealth = useChatStore((state) => state.checkKnowledgeBaseHealth);
  const loadDatasets = useChatStore((state) => state.loadDatasets);
  const setViewingDataset = useChatStore((state) => state.setViewingDataset);

  // 初始化
  useEffect(() => {
    if (isOpen && status === "idle") {
      checkKnowledgeBaseHealth().then(() => {
        loadDatasets();
      });
    }
  }, [isOpen, status, checkKnowledgeBaseHealth, loadDatasets]);

  // 返回处理
  const handleBack = useCallback(() => {
    if (viewingDatasetId) {
      setViewingDataset(null);
    } else {
      onClose();
    }
  }, [viewingDatasetId, setViewingDataset, onClose]);

  // 拖拽关闭
  const handleDragEnd = useCallback(
    (_: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
      if (info.velocity.y > 500 || info.offset.y > 150) {
        onClose();
      }
    },
    [onClose]
  );

  // 阻止背景滚动
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = "hidden";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            className="fixed inset-0 bg-black/50 z-50"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />

          {/* Drawer */}
          <motion.div
            className="fixed inset-x-0 bottom-0 z-50 bg-grid-surface rounded-t-2xl shadow-2xl max-h-[85vh] flex flex-col"
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 300 }}
            drag="y"
            dragConstraints={{ top: 0 }}
            dragElastic={0.2}
            onDragEnd={handleDragEnd}
          >
            {/* Drag Handle */}
            <div className="flex justify-center pt-3 pb-1">
              <div className="w-10 h-1 bg-grid-border rounded-full" />
            </div>

            {/* Header */}
            <div className="flex items-center justify-between px-4 py-2 border-b border-grid-border">
              <div className="flex items-center gap-2">
                {viewingDatasetId ? (
                  <button
                    onClick={handleBack}
                    className="p-1.5 -ml-1.5 rounded-lg active:bg-grid-hover"
                  >
                    <ChevronLeft className="w-5 h-5 text-grid-text-secondary" />
                  </button>
                ) : (
                  <span className="text-xl">📚</span>
                )}
                <h2 className="text-base font-semibold text-grid-text">
                  {viewingDatasetId ? "文档管理" : "知识库"}
                </h2>
              </div>

              <div className="flex items-center gap-2">
                {/* Health Status */}
                <div
                  className={`w-2 h-2 rounded-full ${
                    health?.status === "healthy"
                      ? "bg-green-500"
                      : health?.status === "degraded"
                        ? "bg-yellow-500"
                        : "bg-red-500"
                  }`}
                />

                <button
                  onClick={onClose}
                  className="p-1.5 rounded-lg active:bg-grid-hover"
                >
                  <X className="w-5 h-5 text-grid-text-secondary" />
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-hidden">
              {viewingDatasetId ? (
                <DocumentList datasetId={viewingDatasetId} />
              ) : (
                <KnowledgeBaseList />
              )}
            </div>

            {/* Safe Area Bottom */}
            <div className="safe-area-inset-bottom" />
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default MobileKnowledgeBaseDrawer;
