import { History, Plus, X } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function ChatHeader() {
  const toggleSessionList = useChatStore((state) => state.toggleSessionList);
  const createSession = useChatStore((state) => state.createSession);
  const closeSidebar = useChatStore((state) => state.closeSidebar);

  return (
    <div className="flex items-center justify-between px-4 py-3 border-b border-grid-border bg-grid-surface/90">
      <div className="flex items-center gap-2">
        <div className="w-8 h-8 rounded-lg bg-grid-accent/15 flex items-center justify-center">
          <span className="text-grid-accent font-bold">AI</span>
        </div>
        <div>
          <p className="text-sm font-semibold text-grid-text">智能对话</p>
          <p className="text-2xs text-grid-muted">Grid AutoPilot</p>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={() => toggleSessionList()}
          className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
          title="会话列表"
        >
          <History className="w-4 h-4" />
        </button>
        <button
          onClick={() => createSession()}
          className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
          title="新建会话"
        >
          <Plus className="w-4 h-4" />
        </button>
        <button
          onClick={() => closeSidebar()}
          className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
          title="关闭"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
