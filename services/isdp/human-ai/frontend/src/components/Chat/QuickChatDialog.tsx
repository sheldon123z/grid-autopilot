import { useEffect, useState } from "react";
import { Send, X } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function QuickChatDialog() {
  const quickChat = useChatStore((state) => state.quickChat);
  const closeQuickChat = useChatStore((state) => state.closeQuickChat);
  const sendMessage = useChatStore((state) => state.sendMessage);
  const openSidebar = useChatStore((state) => state.openSidebar);
  const [input, setInput] = useState("");

  useEffect(() => {
    if (quickChat.isOpen) {
      setInput(quickChat.prefillText || "");
    }
  }, [quickChat]);

  if (!quickChat.isOpen) return null;

  const handleSend = async () => {
    if (!input.trim()) return;
    const content = input.trim();
    setInput("");
    await sendMessage(content);
    closeQuickChat();
  };

  return (
    <div
      className="fixed z-50 w-80 bg-grid-elevated border border-grid-border rounded-xl shadow-elevated"
      style={{ left: quickChat.position.x, top: quickChat.position.y }}
    >
      <div className="flex items-center justify-between px-3 py-2 border-b border-grid-border">
        <span className="text-xs text-grid-muted">快捷对话</span>
        <button onClick={closeQuickChat} className="text-grid-muted hover:text-grid-text">
          <X className="w-4 h-4" />
        </button>
      </div>
      <div className="p-3 space-y-3">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="输入内容，快速发送给AI"
          className="w-full min-h-[96px] px-3 py-2 bg-grid-panel border border-grid-border rounded-lg text-grid-text text-sm resize-none"
        />
        <div className="flex items-center justify-between">
          <button
            onClick={() => {
              openSidebar();
              closeQuickChat();
            }}
            className="text-xs text-grid-muted hover:text-grid-text"
          >
            在侧边栏打开
          </button>
          <button
            onClick={handleSend}
            className="flex items-center gap-1 px-3 py-1.5 text-xs rounded-lg bg-grid-accent text-grid-bg hover:bg-grid-accent-bright"
          >
            <Send className="w-3.5 h-3.5" />
            发送
          </button>
        </div>
      </div>
    </div>
  );
}
