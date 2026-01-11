import { Trash2 } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function ChatSessionList() {
  const sessions = useChatStore((state) => state.sessions);
  const activeSessionId = useChatStore((state) => state.activeSessionId);
  const setActiveSession = useChatStore((state) => state.setActiveSession);
  const deleteSession = useChatStore((state) => state.deleteSession);
  const isSessionListOpen = useChatStore((state) => state.isSessionListOpen);

  if (!isSessionListOpen) return null;

  return (
    <div className="border-b border-grid-border bg-grid-bg/80">
      <div className="max-h-56 overflow-y-auto p-3 space-y-2">
        {sessions.length === 0 ? (
          <p className="text-xs text-grid-muted">暂无会话</p>
        ) : (
          sessions.map((session) => (
            <div
              key={session.id}
              className={`flex items-center justify-between gap-2 px-3 py-2 rounded-lg border transition-colors ${
                session.id === activeSessionId
                  ? "border-grid-accent bg-grid-accent/10 text-grid-text"
                  : "border-grid-border text-grid-muted hover:text-grid-text hover:bg-grid-panel"
              }`}
            >
              <button
                onClick={() => setActiveSession(session.id)}
                className="flex-1 text-left text-xs truncate"
              >
                {session.title}
              </button>
              <button
                onClick={() => deleteSession(session.id)}
                className="p-1 rounded hover:bg-grid-panel"
                title="删除"
              >
                <Trash2 className="w-3.5 h-3.5 text-grid-muted" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
