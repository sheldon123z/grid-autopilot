import { MessageCircle } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function ChatToggleButton() {
  const isSidebarOpen = useChatStore((state) => state.isSidebarOpen);
  const toggleSidebar = useChatStore((state) => state.toggleSidebar);

  return (
    <button
      onClick={toggleSidebar}
      className={`fixed right-6 bottom-6 z-40 w-12 h-12 rounded-full flex items-center justify-center shadow-elevated transition-all ${
        isSidebarOpen
          ? "bg-grid-accent text-grid-bg"
          : "bg-grid-panel text-grid-accent hover:bg-grid-elevated"
      }`}
      title="打开AI对话"
    >
      <MessageCircle className="w-5 h-5" />
    </button>
  );
}
