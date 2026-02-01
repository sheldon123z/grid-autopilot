/**
 * SessionSidebar Component
 * Chat session history sidebar with session management
 */

import { useState, useMemo, useCallback } from "react";
import { motion } from "framer-motion";
import {
  History,
  ChevronDown,
  Plus,
  MessageSquare,
  Trash2,
  Check,
} from "lucide-react";
import { useAppStore } from "../../stores";
import type { ChatMessage } from "../../types";

// ============================================
// Types
// ============================================

export interface LocalSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  createdAt: string;
  updatedAt: string;
}

// ============================================
// Session Sidebar Component
// ============================================

interface SessionSidebarProps {
  sessions: LocalSession[];
  currentSessionId: string | null;
  onSelectSession: (sessionId: string) => void;
  onNewSession: () => void;
  onDeleteSession: (sessionId: string) => void;
  isOpen: boolean;
  onToggle: () => void;
}

export function SessionSidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  isOpen,
  onToggle,
}: SessionSidebarProps): JSX.Element {
  const { language } = useAppStore();
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  // Memoized sorted sessions
  const sortedSessions = useMemo(
    () => [...sessions].sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()),
    [sessions]
  );

  const handleDelete = useCallback((e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    onDeleteSession(sessionId);
    setDeleteConfirm(null);
  }, [onDeleteSession]);

  const handleCancelDelete = useCallback((e: React.MouseEvent) => {
    e.stopPropagation();
    setDeleteConfirm(null);
  }, []);

  const handleConfirmDelete = useCallback((e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    setDeleteConfirm(sessionId);
  }, []);

  if (!isOpen) {
    return (
      <motion.button
        onClick={onToggle}
        className="flex-shrink-0 p-2 rounded-lg transition-colors"
        style={{
          background: "rgba(20, 28, 44, 0.8)",
          border: "1px solid rgba(48, 68, 100, 0.5)",
        }}
        whileHover={{
          borderColor: "rgba(167, 139, 250, 0.4)",
          boxShadow: "0 0 20px rgba(167, 139, 250, 0.1)",
        }}
        title={language === "zh" ? "显示历史记录" : "Show history"}
      >
        <History className="w-5 h-5 text-grid-muted" />
      </motion.button>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className="w-64 flex-shrink-0 flex flex-col overflow-hidden rounded-2xl"
      style={{
        background: "linear-gradient(145deg, rgba(14, 20, 32, 0.95) 0%, rgba(10, 14, 24, 0.9) 100%)",
        backdropFilter: "blur(20px)",
        border: "1px solid rgba(48, 68, 100, 0.5)",
        boxShadow: "0 8px 32px rgba(0, 0, 0, 0.3)",
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between p-3 border-b border-grid-border/50">
        <div className="flex items-center gap-2">
          <History className="w-4 h-4 text-grid-isdp" />
          <span className="text-sm font-medium text-grid-text">
            {language === "zh" ? "对话历史" : "Chat History"}
          </span>
        </div>
        <motion.button
          onClick={onToggle}
          className="p-1 rounded text-grid-muted hover:text-grid-text transition-colors"
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
        >
          <ChevronDown className="w-4 h-4 -rotate-90" />
        </motion.button>
      </div>

      {/* New Session Button */}
      <div className="p-2 border-b border-grid-border/50">
        <motion.button
          onClick={onNewSession}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg transition-colors"
          style={{
            background: "rgba(167, 139, 250, 0.1)",
            border: "1px solid rgba(167, 139, 250, 0.3)",
          }}
          whileHover={{
            background: "rgba(167, 139, 250, 0.2)",
            boxShadow: "0 0 20px rgba(167, 139, 250, 0.15)",
          }}
        >
          <Plus className="w-4 h-4 text-grid-isdp" />
          <span className="text-sm text-grid-isdp">{language === "zh" ? "新建对话" : "New Chat"}</span>
        </motion.button>
      </div>

      {/* Session List */}
      <div className="flex-1 overflow-y-auto">
        {sortedSessions.length === 0 ? (
          <div className="p-4 text-center text-sm text-grid-muted">
            {language === "zh" ? "暂无对话记录" : "No chat history"}
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {sortedSessions.map((session) => {
              const isActive = session.id === currentSessionId;
              const isDeleting = deleteConfirm === session.id;

              return (
                <motion.div
                  key={session.id}
                  className="group relative flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors"
                  style={{
                    background: isActive ? "rgba(167, 139, 250, 0.15)" : "transparent",
                    borderLeft: isActive ? "2px solid rgb(167, 139, 250)" : "2px solid transparent",
                  }}
                  onClick={() => !isDeleting && onSelectSession(session.id)}
                  whileHover={{
                    background: isActive ? "rgba(167, 139, 250, 0.2)" : "rgba(32, 45, 68, 0.5)",
                  }}
                >
                  <MessageSquare className={`w-4 h-4 flex-shrink-0 ${isActive ? "text-grid-isdp" : "text-grid-muted"}`} />
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm truncate ${isActive ? "text-grid-isdp" : "text-grid-text"}`}>{session.title}</p>
                    <p className="text-2xs text-grid-muted">
                      {new Date(session.updatedAt).toLocaleDateString(language === "zh" ? "zh-CN" : "en-US")}
                    </p>
                  </div>

                  {/* Delete button */}
                  {isDeleting ? (
                    <div className="flex items-center gap-1">
                      <motion.button
                        onClick={(e) => handleDelete(e, session.id)}
                        className="p-1 rounded bg-grid-error/20 text-grid-error hover:bg-grid-error/30"
                        whileTap={{ scale: 0.9 }}
                        title={language === "zh" ? "确认删除" : "Confirm delete"}
                      >
                        <Check className="w-3 h-3" />
                      </motion.button>
                      <motion.button
                        onClick={handleCancelDelete}
                        className="p-1 rounded bg-grid-panel text-grid-muted hover:bg-grid-bg"
                        whileTap={{ scale: 0.9 }}
                        title={language === "zh" ? "取消" : "Cancel"}
                      >
                        <ChevronDown className="w-3 h-3 rotate-90" />
                      </motion.button>
                    </div>
                  ) : (
                    <motion.button
                      onClick={(e) => handleConfirmDelete(e, session.id)}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded text-grid-muted hover:text-grid-error transition-all"
                      whileTap={{ scale: 0.9 }}
                      title={language === "zh" ? "删除" : "Delete"}
                    >
                      <Trash2 className="w-3 h-3" />
                    </motion.button>
                  )}
                </motion.div>
              );
            })}
          </div>
        )}
      </div>

      {/* Footer with session count */}
      <div className="p-2 border-t border-grid-border/50 text-center">
        <span className="text-2xs text-grid-muted">
          {language === "zh" ? `共 ${sessions.length} 个对话` : `${sessions.length} conversations`}
        </span>
      </div>
    </motion.div>
  );
}
