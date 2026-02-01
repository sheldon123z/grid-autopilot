import { useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const loadSessions = useChatStore((state) => state.loadSessions);
  const activeSessionId = useChatStore((state) => state.activeSessionId);
  const loadMessages = useChatStore((state) => state.loadMessages);
  const messages = useChatStore((state) => state.messages);

  useEffect(() => {
    loadSessions().catch(() => undefined);
  }, [loadSessions]);

  useEffect(() => {
    if (activeSessionId && !messages[activeSessionId]) {
      loadMessages(activeSessionId).catch(() => undefined);
    }
  }, [activeSessionId, loadMessages, messages]);

  return <>{children}</>;
}
