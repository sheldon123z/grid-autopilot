import { History, Plus, X, BookOpen } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function ChatHeader() {
  const toggleSessionList = useChatStore((state) => state.toggleSessionList);
  const createSession = useChatStore((state) => state.createSession);
  const closeSidebar = useChatStore((state) => state.closeSidebar);
  const toggleKnowledgeBasePanel = useChatStore((state) => state.toggleKnowledgeBasePanel);
  const selectedDatasetIds = useChatStore((state) => state.knowledgeBase.selectedDatasetIds);

  const hasSelectedKB = selectedDatasetIds.length > 0;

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
          onClick={() => toggleKnowledgeBasePanel()}
          className={`relative p-2 rounded-lg transition-colors ${
            hasSelectedKB
              ? "text-grid-accent bg-grid-accent/10 hover:bg-grid-accent/20"
              : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"
          }`}
          title={hasSelectedKB ? `知识库 (${selectedDatasetIds.length})` : "知识库"}
        >
          <BookOpen className="w-4 h-4" />
          {hasSelectedKB && (
            <span className="absolute -top-1 -right-1 w-4 h-4 flex items-center justify-center text-[10px] font-medium bg-grid-accent text-white rounded-full">
              {selectedDatasetIds.length}
            </span>
          )}
        </button>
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
