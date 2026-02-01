/**
 * ChatMessageList - High-performance message list for the Global Chat Sidebar
 *
 * This component connects to the chatStore and uses virtual scrolling
 * for optimal performance with large message lists.
 *
 * Features:
 * - Virtual scrolling via @tanstack/react-virtual
 * - Auto-scroll to bottom on new messages
 * - Lazy loading for older messages
 * - Memory-efficient rendering
 * - Integration with chatStore pagination
 */

import { useRef, useCallback, useMemo, useEffect } from "react";
import { useChatStore } from "../../stores/chatStore";
import { VirtualChatMessageList, VirtualChatMessageListRef } from "./VirtualChatMessageList";
import { useMemoryMonitor } from "../../hooks/useMemoryMonitor";
import { useAppStore } from "../../stores/appStore";

export function ChatMessageList() {
  const virtualListRef = useRef<VirtualChatMessageListRef>(null);
  const { locale } = useAppStore();
  const isZh = locale?.startsWith("zh") ?? true;

  // Store selectors
  const activeSessionId = useChatStore((state) => state.activeSessionId);
  const messages = useChatStore((state) =>
    activeSessionId ? state.messages[activeSessionId] || [] : []
  );
  const isLoading = useChatStore((state) => state.isLoading);
  const streamingMessageId = useChatStore((state) => state.streamingMessageId);

  // Pagination state
  const pagination = useChatStore((state) =>
    activeSessionId ? state.pagination[activeSessionId] : null
  );
  const loadMoreMessages = useChatStore((state) => state.loadMoreMessages);
  const cleanupOldMessages = useChatStore((state) => state.cleanupOldMessages);

  // Get streaming content from the streaming message
  const streamingContent = useMemo(() => {
    if (!streamingMessageId) return "";
    const streamingMessage = messages.find((m) => m.id === streamingMessageId);
    return streamingMessage?.content || "";
  }, [messages, streamingMessageId]);

  // Memory monitoring
  useMemoryMonitor({
    enabled: true,
    interval: 15000,
    warningThreshold: 75,
    criticalThreshold: 90,
    onWarning: () => {
      if (activeSessionId && messages.length > 400) {
        cleanupOldMessages(activeSessionId);
      }
    },
    onCritical: () => {
      if (activeSessionId) {
        cleanupOldMessages(activeSessionId);
      }
    },
  });

  // Load more handler
  const handleLoadMore = useCallback(() => {
    if (activeSessionId && pagination?.hasMore && !pagination?.isLoadingMore) {
      loadMoreMessages(activeSessionId);
    }
  }, [activeSessionId, pagination, loadMoreMessages]);

  // Load messages when session changes
  const loadMessages = useChatStore((state) => state.loadMessages);
  useEffect(() => {
    if (activeSessionId && messages.length === 0) {
      loadMessages(activeSessionId);
    }
  }, [activeSessionId, messages.length, loadMessages]);

  return (
    <VirtualChatMessageList
      ref={virtualListRef}
      messages={messages}
      isLoading={isLoading && !!streamingMessageId}
      streamingContent={streamingContent}
      isCompact={false}
      isZh={isZh}
      onLoadMore={handleLoadMore}
      hasMore={pagination?.hasMore ?? false}
      isLoadingMore={pagination?.isLoadingMore ?? false}
      emptyMessage={isZh ? "发送消息开始对话" : "Send a message to start conversation"}
      className="flex-1 px-4 py-4"
      estimatedMessageHeight={100}
      overscan={5}
    />
  );
}

export default ChatMessageList;
