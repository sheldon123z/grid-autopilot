import { useEffect, useRef } from "react";
import { Bot, Copy, User } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";
import type { ChatMessage } from "../../types/chat";
import { FeedbackWidget } from "./FeedbackWidget";

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content).catch(() => undefined);
  };

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}>
      <div
        className={`w-9 h-9 rounded-xl flex items-center justify-center ${
          isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-grid-isdp/20 text-grid-isdp"
        }`}
      >
        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
      </div>
      <div className={`max-w-[75%] ${isUser ? "text-right" : "text-left"}`}>
        <div
          className={`px-4 py-3 rounded-2xl text-sm whitespace-pre-wrap break-words ${
            isUser
              ? "bg-grid-accent/15 text-grid-text rounded-tr-md"
              : "bg-grid-panel text-grid-text rounded-tl-md"
          }`}
        >
          {message.content || (message.streaming ? "..." : "")}
        </div>
        {message.role === "assistant" && !message.streaming && message.content && (
          <>
            <button
              onClick={handleCopy}
              className="mt-1 p-1 rounded text-grid-muted hover:text-grid-text hover:bg-grid-panel"
              title="复制"
            >
              <Copy className="w-3.5 h-3.5" />
            </button>
            <FeedbackWidget message={message} />
          </>
        )}
      </div>
    </div>
  );
}

export function ChatMessageList() {
  const activeSessionId = useChatStore((state) => state.activeSessionId);
  const messages = useChatStore((state) =>
    activeSessionId ? state.messages[activeSessionId] || [] : []
  );
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
      {messages.length === 0 ? (
        <div className="text-center text-sm text-grid-muted py-10">
          发送消息开始对话
        </div>
      ) : (
        messages.map((message) => <MessageBubble key={message.id} message={message} />)
      )}
      <div ref={messagesEndRef} />
    </div>
  );
}
