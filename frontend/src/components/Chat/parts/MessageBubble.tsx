import { useState, useRef, useEffect, memo } from "react";
import { Bot, User, Copy, Check } from "lucide-react";
import { MarkdownRenderer } from "./MarkdownRenderer";

/**
 * Message type for MessageBubble - compatible with both store-based and local messages.
 * Uses a generic structure that accepts any message with role and content.
 */
interface BubbleMessage {
  role: "user" | "assistant" | "system";
  content: string;
  id?: string;
  sessionId?: string;
  timestamp?: string;
  createdAt?: string;
  streaming?: boolean;
  usage?: { promptTokens: number; completionTokens: number; totalTokens: number };
  tokensUsed?: number;
  latencyMs?: number;
}

interface MessageBubbleProps {
  message: BubbleMessage;
  isCompact?: boolean;
  index?: number;
  isLatest?: boolean;
}

// Long message truncation threshold (characters)
const TRUNCATE_THRESHOLD = 2000;

export const MessageBubble = memo(function MessageBubble({ message, isCompact, index = 0, isLatest = false }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === "user";
  const messageRef = useRef<HTMLDivElement>(null);
  const copyAnnouncementRef = useRef<HTMLDivElement>(null);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      // Announce to screen reader
      if (copyAnnouncementRef.current) {
        copyAnnouncementRef.current.textContent = "消息已复制到剪贴板";
      }
      setTimeout(() => {
        setCopied(false);
        if (copyAnnouncementRef.current) {
          copyAnnouncementRef.current.textContent = "";
        }
      }, 2000);
    } catch {
      // Silently fail
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    // Copy on Ctrl+C / Cmd+C when message is focused
    if ((e.ctrlKey || e.metaKey) && e.key === "c" && !isUser) {
      e.preventDefault();
      handleCopy();
    }
  };

  // Auto-scroll latest message into view for screen readers
  useEffect(() => {
    if (isLatest && messageRef.current) {
      messageRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [isLatest]);

  if (message.role === "system") return null;

  const messageId = `chat-message-${index}`;
  const contentId = `${messageId}-content`;
  const authorLabel = isUser ? "用户消息" : "AI 助手消息";

  return (
    <div
      ref={messageRef}
      className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}
      role="article"
      aria-labelledby={contentId}
      onKeyDown={handleKeyDown}
      tabIndex={0}
    >
      {/* Screen reader announcement for copy action */}
      <div
        ref={copyAnnouncementRef}
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
      />

      <div
        className={`
          flex-shrink-0 rounded-lg flex items-center justify-center
          ${isCompact ? "w-6 h-6" : "w-8 h-8"}
          ${isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-grid-isdp/20 text-grid-isdp"}
        `}
        aria-hidden="true"
      >
        {isUser ? <User className={isCompact ? "w-3 h-3" : "w-4 h-4"} /> : <Bot className={isCompact ? "w-3 h-3" : "w-4 h-4"} />}
      </div>
      <div className={`max-w-[75%] ${isUser ? "text-right" : "text-left"}`}>
        <div
          id={contentId}
          className={`
            px-4 py-3 rounded-2xl text-sm break-words
            ${isUser
              ? "bg-grid-accent/15 text-grid-text rounded-tr-md whitespace-pre-wrap"
              : "bg-grid-panel text-grid-text rounded-tl-md"}
          `}
          role="region"
          aria-label={authorLabel}
        >
          {isUser ? (
            message.content || ""
          ) : (
            <MarkdownRenderer
              content={message.content || ""}
              isStreaming={message.streaming}
              truncateAt={TRUNCATE_THRESHOLD}
              enableHighlighting={true}
            />
          )}
        </div>
        {!isUser && message.content && (
          <button
            onClick={handleCopy}
            className="mt-1 p-1 rounded text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors focus:outline-none focus:ring-2 focus:ring-grid-accent/50"
            title={copied ? "已复制" : "复制消息到剪贴板"}
            aria-label={copied ? "已复制到剪贴板" : "复制消息到剪贴板"}
            aria-pressed={copied}
            tabIndex={0}
          >
            {copied ? (
              <Check className="w-3.5 h-3.5 text-grid-success" aria-hidden="true" />
            ) : (
              <Copy className="w-3.5 h-3.5" aria-hidden="true" />
            )}
          </button>
        )}
      </div>
    </div>
  );
});

export default MessageBubble;