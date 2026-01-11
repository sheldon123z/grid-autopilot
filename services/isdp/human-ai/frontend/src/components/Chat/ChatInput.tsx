import { useState } from "react";
import { Send, Layers } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";

export function ChatInput() {
  const [input, setInput] = useState("");
  const [backgroundMode, setBackgroundMode] = useState(false);
  const sendMessage = useChatStore((state) => state.sendMessage);
  const startBackgroundExecution = useChatStore((state) => state.startBackgroundExecution);
  const isLoading = useChatStore((state) => state.isLoading);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;
    const content = input.trim();
    setInput("");
    if (backgroundMode) {
      await startBackgroundExecution(content);
    } else {
      await sendMessage(content);
    }
  };

  return (
    <div className="border-t border-grid-border p-4 bg-grid-surface/80">
      <div className="relative">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          placeholder="输入问题，Enter发送，Shift+Enter换行"
          className="w-full px-4 py-3 pr-12 bg-grid-panel border border-grid-border rounded-xl text-grid-text placeholder-grid-muted resize-none focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50"
          rows={2}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim() || isLoading}
          className={`absolute right-3 bottom-3 p-2 rounded-lg transition-colors ${
            input.trim() && !isLoading
              ? "bg-grid-accent text-grid-bg hover:bg-grid-accent-bright"
              : "bg-grid-panel text-grid-muted cursor-not-allowed"
          }`}
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
      <div className="mt-2 flex items-center justify-between text-2xs text-grid-dim">
        <button
          onClick={() => setBackgroundMode((prev) => !prev)}
          className={`inline-flex items-center gap-1 rounded-full px-2 py-1 transition-colors ${
            backgroundMode
              ? "bg-grid-accent/20 text-grid-accent"
              : "bg-grid-panel text-grid-muted hover:text-grid-text"
          }`}
        >
          <Layers className="w-3 h-3" />
          后台执行
        </button>
        <span>AI 响应仅供参考，关键决策请人工复核</span>
      </div>
    </div>
  );
}
