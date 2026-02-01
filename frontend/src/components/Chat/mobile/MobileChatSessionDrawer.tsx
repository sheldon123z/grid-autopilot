/**
 * MobileChatSessionDrawer - 移动端会话历史抽屉
 *
 * 从底部滑出的会话历史管理界面
 * 特性：
 * - 底部向上滑出 (Sheet 风格)
 * - 最大高度 70vh
 * - 支持滑动关闭
 * - 会话列表带搜索过滤
 * - 左滑删除会话
 */

import { useState, useRef, useCallback } from "react";
import { motion, AnimatePresence, PanInfo, useMotionValue, useTransform } from "framer-motion";
import {
  Search,
  X,
  MessageSquare,
  Plus,
  Trash2,
  ChevronRight,
  Bot,
} from "lucide-react";
import { useChatStore } from "../../../stores/chatStore";
import type { ChatSession } from "../../../types/chat";
import { useAppStore } from "../../../stores/appStore";
import { formatDistanceToNow } from "../../../utils/date";

// ============================================
// Types
// ============================================

interface MobileChatSessionDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectSession: (sessionId: string) => void;
}

// ============================================
// Swipeable Session Card
// ============================================

interface SessionCardProps {
  session: ChatSession;
  isActive: boolean;
  onSelect: () => void;
  onDelete: () => void;
}

function SessionCard({ session, isActive, onSelect, onDelete }: SessionCardProps) {
  const x = useMotionValue(0);
  const deleteOpacity = useTransform(x, [-100, -50, 0], [1, 0.5, 0]);
  const deleteScale = useTransform(x, [-100, -50, 0], [1, 0.9, 0.8]);
  const [isDragging, setIsDragging] = useState(false);

  const handleDragEnd = (_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
    setIsDragging(false);
    if (info.offset.x < -80) {
      // Trigger delete
      onDelete();
    }
  };

  // ChatSession doesn't have messages array, use contextData or title
  const messagePreview = session.contextData?.task?.description?.slice(0, 60)
    || session.contextData?.fault?.type
    || "暂无消息";

  return (
    <div className="relative overflow-hidden">
      {/* Delete Background */}
      <motion.div
        className="absolute inset-y-0 right-0 w-24 bg-grid-danger flex items-center justify-center"
        style={{ opacity: deleteOpacity, scale: deleteScale }}
      >
        <Trash2 size={20} className="text-white" />
      </motion.div>

      {/* Card */}
      <motion.div
        drag="x"
        dragConstraints={{ left: -100, right: 0 }}
        dragElastic={0.2}
        onDragStart={() => setIsDragging(true)}
        onDragEnd={handleDragEnd}
        style={{ x }}
        onClick={() => !isDragging && onSelect()}
        className={`
          relative flex items-start gap-3 p-4
          bg-grid-surface border-b border-grid-border/40
          active:bg-grid-panel/60
          ${isActive ? "bg-grid-accent/5" : ""}
        `}
      >
        {/* Icon */}
        <div
          className={`
            flex-shrink-0 w-10 h-10 rounded-xl
            flex items-center justify-center
            ${isActive ? "bg-grid-accent/20" : "bg-grid-panel"}
          `}
        >
          <Bot
            size={20}
            className={isActive ? "text-grid-accent" : "text-grid-muted"}
          />
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h3
              className={`
                text-sm font-medium truncate
                ${isActive ? "text-grid-accent" : "text-grid-text"}
              `}
            >
              {session.title || "新对话"}
            </h3>
            <span className="flex-shrink-0 text-xs text-grid-dim">
              {formatDistanceToNow(new Date(session.updatedAt))}
            </span>
          </div>
          <p className="mt-1 text-xs text-grid-muted line-clamp-2">
            {messagePreview}
          </p>
          <div className="mt-2 flex items-center gap-2">
            <span className="text-2xs text-grid-dim flex items-center gap-1">
              <MessageSquare size={12} />
              {session.messageCount || 0}
            </span>
          </div>
        </div>

        {/* Arrow */}
        <ChevronRight
          size={18}
          className="flex-shrink-0 text-grid-dim self-center"
        />
      </motion.div>
    </div>
  );
}

// ============================================
// Empty State
// ============================================

function EmptyState({ onNewChat }: { onNewChat: () => void }) {
  const { language } = useAppStore();
  const isZh = language === "zh";

  return (
    <div className="flex flex-col items-center justify-center py-12 px-6">
      <div className="w-16 h-16 rounded-2xl bg-grid-panel/60 flex items-center justify-center mb-4">
        <MessageSquare size={28} className="text-grid-muted" />
      </div>
      <h3 className="text-base font-medium text-grid-text mb-2">
        {isZh ? "暂无对话" : "No Conversations"}
      </h3>
      <p className="text-sm text-grid-muted text-center mb-6">
        {isZh
          ? "开始一个新对话，与 AI 助手交流"
          : "Start a new conversation with AI assistant"}
      </p>
      <button
        onClick={onNewChat}
        className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-grid-accent text-grid-bg font-medium"
      >
        <Plus size={18} />
        {isZh ? "新建对话" : "New Chat"}
      </button>
    </div>
  );
}

// ============================================
// Main Component
// ============================================

export function MobileChatSessionDrawer({
  isOpen,
  onClose,
  onSelectSession,
}: MobileChatSessionDrawerProps) {
  const { language } = useAppStore();
  const isZh = language === "zh";

  // Chat Store
  const sessions = useChatStore((s) => s.sessions);
  const activeSessionId = useChatStore((s) => s.activeSessionId);
  const createSession = useChatStore((s) => s.createSession);
  const deleteSession = useChatStore((s) => s.deleteSession);

  // Local State
  const [searchQuery, setSearchQuery] = useState("");
  const sheetRef = useRef<HTMLDivElement>(null);

  // Filter sessions by title only (messages are not stored in session)
  const filteredSessions = sessions.filter((session) =>
    session.title?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Sort by updated time
  const sortedSessions = [...filteredSessions].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  );

  // Handlers
  const handleNewChat = useCallback(async () => {
    const sessionId = await createSession();
    onSelectSession(sessionId);
  }, [createSession, onSelectSession]);

  const handleDeleteSession = useCallback(
    (sessionId: string) => {
      deleteSession(sessionId);
    },
    [deleteSession]
  );

  // Drag to close
  const handleSheetDragEnd = (_event: MouseEvent | TouchEvent | PointerEvent, info: PanInfo) => {
    if (info.velocity.y > 500 || info.offset.y > 100) {
      onClose();
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/50 z-40"
          />

          {/* Sheet */}
          <motion.div
            ref={sheetRef}
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", damping: 30, stiffness: 300 }}
            drag="y"
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.5 }}
            onDragEnd={handleSheetDragEnd}
            className={`
              fixed bottom-0 left-0 right-0 z-50
              max-h-[70vh] overflow-hidden
              bg-grid-surface rounded-t-3xl
              border-t border-grid-border/60
              flex flex-col
            `}
          >
            {/* Handle */}
            <div className="flex justify-center py-3 flex-shrink-0">
              <div className="w-10 h-1 bg-grid-border rounded-full" />
            </div>

            {/* Header */}
            <div className="flex items-center justify-between px-4 pb-3 flex-shrink-0">
              <h2 className="text-lg font-semibold text-grid-text">
                {isZh ? "对话历史" : "Conversations"}
              </h2>
              <div className="flex items-center gap-2">
                <button
                  onClick={handleNewChat}
                  className="p-2 rounded-xl text-grid-accent bg-grid-accent/10 active:bg-grid-accent/20"
                  aria-label={isZh ? "新建对话" : "New Chat"}
                >
                  <Plus size={20} />
                </button>
                <button
                  onClick={onClose}
                  className="p-2 rounded-xl text-grid-muted active:text-grid-text active:bg-grid-panel"
                  aria-label={isZh ? "关闭" : "Close"}
                >
                  <X size={20} />
                </button>
              </div>
            </div>

            {/* Search */}
            <div className="px-4 pb-3 flex-shrink-0">
              <div className="relative">
                <Search
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-grid-muted"
                />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={isZh ? "搜索对话..." : "Search conversations..."}
                  className={`
                    w-full pl-10 pr-4 py-2.5 rounded-xl
                    bg-grid-panel border border-grid-border
                    text-sm text-grid-text placeholder-grid-muted
                    focus:outline-none focus:border-grid-accent/50
                  `}
                  style={{ fontSize: "16px" }} // Prevent iOS zoom
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery("")}
                    className="absolute right-3 top-1/2 -translate-y-1/2 p-1 rounded-full bg-grid-muted/20 text-grid-muted"
                  >
                    <X size={14} />
                  </button>
                )}
              </div>
            </div>

            {/* Session List */}
            <div className="flex-1 overflow-y-auto overscroll-contain">
              {sortedSessions.length === 0 ? (
                <EmptyState onNewChat={handleNewChat} />
              ) : (
                <div>
                  {sortedSessions.map((session) => (
                    <SessionCard
                      key={session.id}
                      session={session}
                      isActive={session.id === activeSessionId}
                      onSelect={() => onSelectSession(session.id)}
                      onDelete={() => handleDeleteSession(session.id)}
                    />
                  ))}
                </div>
              )}
            </div>

            {/* Footer */}
            <div className="px-4 py-3 border-t border-grid-border/40 flex-shrink-0 safe-area-inset-bottom">
              <p className="text-xs text-grid-dim text-center">
                {isZh
                  ? `共 ${sessions.length} 个对话 · 左滑删除`
                  : `${sessions.length} conversations · Swipe left to delete`}
              </p>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default MobileChatSessionDrawer;
