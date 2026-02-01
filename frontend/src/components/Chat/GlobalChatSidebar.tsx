import { AnimatePresence, motion } from "framer-motion";
import { ChatHeader } from "./ChatHeader";
import { ChatSessionList } from "./ChatSessionList";
import { ChatMessageList } from "./ChatMessageList";
import { ChatInput } from "./ChatInput";
import { useChatStore } from "../../stores/chatStore";
import { useMobile } from "../../hooks/useMobile";
import { MobileChatPage } from "./mobile";
import { lazyWithFallback } from "../common/LazyComponent";

// Lazy load KnowledgeBasePanel for better initial load performance
const KnowledgeBasePanel = lazyWithFallback(
  () => import("./knowledge").then((mod) => ({ default: mod.KnowledgeBasePanel })),
  {
    fallback: null, // Panel has its own animation, no loading indicator needed
  }
);

/**
 * GlobalChatSidebar - 全局 Chat 侧边栏
 *
 * 响应式设计：
 * - 桌面端：右侧滑出的 420px 宽度侧边栏
 * - 移动端：全屏 MobileChatPage 组件
 */
export function GlobalChatSidebar() {
  const isSidebarOpen = useChatStore((state) => state.isSidebarOpen);
  const closeSidebar = useChatStore((state) => state.closeSidebar);
  const { isMobile } = useMobile();

  // 移动端使用全屏 Chat 页面
  if (isMobile) {
    return (
      <AnimatePresence>
        {isSidebarOpen && (
          <motion.div
            className="fixed inset-0 z-50 bg-grid-bg"
            initial={{ opacity: 0, y: "100%" }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: "100%" }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
          >
            <MobileChatPage
              onBack={closeSidebar}
              standalone={false}
            />
          </motion.div>
        )}
      </AnimatePresence>
    );
  }

  // 桌面端使用侧边栏
  return (
    <AnimatePresence>
      {isSidebarOpen && (
        <>
          <motion.div
            className="fixed inset-0 bg-grid-bg/40 backdrop-blur-sm z-40"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={closeSidebar}
          />
          <motion.aside
            className="fixed right-0 top-0 h-full w-[420px] max-w-[calc(100vw-48px)] bg-grid-surface/95 border-l border-grid-border shadow-2xl z-50 flex flex-col"
            initial={{ x: 420 }}
            animate={{ x: 0 }}
            exit={{ x: 420 }}
            transition={{ type: "spring", stiffness: 220, damping: 30 }}
          >
            <ChatHeader />
            <ChatSessionList />
            <ChatMessageList />
            <ChatInput />
          </motion.aside>

          {/* Knowledge Base Panel */}
          <KnowledgeBasePanel />
        </>
      )}
    </AnimatePresence>
  );
}
