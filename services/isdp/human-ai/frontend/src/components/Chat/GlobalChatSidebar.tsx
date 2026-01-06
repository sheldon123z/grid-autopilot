import { AnimatePresence, motion } from "framer-motion";
import { ChatHeader } from "./ChatHeader";
import { ChatSessionList } from "./ChatSessionList";
import { ChatMessageList } from "./ChatMessageList";
import { ChatInput } from "./ChatInput";
import { useChatStore } from "../../stores/chatStore";

export function GlobalChatSidebar() {
  const isSidebarOpen = useChatStore((state) => state.isSidebarOpen);
  const closeSidebar = useChatStore((state) => state.closeSidebar);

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
            className="fixed right-0 top-0 h-full w-[420px] bg-grid-surface/95 border-l border-grid-border shadow-2xl z-50 flex flex-col"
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
        </>
      )}
    </AnimatePresence>
  );
}
