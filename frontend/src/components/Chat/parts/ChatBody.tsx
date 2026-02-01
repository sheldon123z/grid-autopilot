/**
 * ChatBody - High-performance chat message container
 *
 * Features:
 * - Virtual scrolling for large message lists (performance optimization)
 * - Auto-scroll to bottom on new messages
 * - Lazy loading for older messages
 * - Memory-efficient rendering
 * - Full accessibility support
 */

import { useRef, useCallback } from "react";
import { VirtualChatMessageList, VirtualChatMessageListRef, VirtualChatMessage } from "../VirtualChatMessageList";

interface ChatBodyProps {
  /** Array of chat messages (compatible with multiple message formats) */
  messages: VirtualChatMessage[];
  /** Whether the chat card is minimized */
  isMinimized: boolean;
  /** Whether the chat card is expanded */
  isExpanded: boolean;
  /** Whether AI is currently responding */
  isLoading: boolean;
  /** Current streaming content from AI */
  streamingContent: string;
  /** Whether UI is in Chinese */
  isZh: boolean;
  /** Callback when user scrolls to top (for loading more messages) */
  onLoadMore?: () => void;
  /** Whether more messages are available to load */
  hasMore?: boolean;
  /** Whether currently loading more messages */
  isLoadingMore?: boolean;
}

export function ChatBody({
  messages,
  isMinimized,
  isExpanded,
  isLoading,
  streamingContent,
  isZh,
  onLoadMore,
  hasMore = false,
  isLoadingMore = false,
}: ChatBodyProps) {
  const virtualListRef = useRef<VirtualChatMessageListRef>(null);

  // Scroll to bottom handler (can be called by parent)
  const scrollToBottom = useCallback(() => {
    virtualListRef.current?.scrollToBottom();
  }, []);

  if (isMinimized) return null;

  const emptyMessage = isZh ? "开始对话..." : "Start a conversation...";

  return (
    <VirtualChatMessageList
      ref={virtualListRef}
      messages={messages}
      isLoading={isLoading}
      streamingContent={streamingContent}
      isCompact={!isExpanded}
      isZh={isZh}
      onLoadMore={onLoadMore}
      hasMore={hasMore}
      isLoadingMore={isLoadingMore}
      emptyMessage={emptyMessage}
      className="p-3"
      estimatedMessageHeight={isExpanded ? 100 : 80}
      overscan={3}
    />
  );
}

export default ChatBody;
