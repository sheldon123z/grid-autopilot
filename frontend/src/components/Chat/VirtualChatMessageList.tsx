/**
 * VirtualChatMessageList - High-performance virtualized chat message list
 *
 * Features:
 * - Virtual scrolling for large message lists (1000+ messages)
 * - Dynamic message height estimation
 * - Auto-scroll to bottom on new messages
 * - Lazy loading for older messages
 * - Memory-efficient rendering
 */

import {
  useRef,
  useEffect,
  useCallback,
  useMemo,
  forwardRef,
  useImperativeHandle,
  useState,
} from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import { Bot, Loader2, ChevronDown, ArrowDown } from "lucide-react";
import { MessageBubble } from "./parts/MessageBubble";
import { useHeightCache } from "@/utils/heightCache";

// ============ Types ============

/**
 * Unified message type that works with both store-based and local message formats.
 * Compatible with both types/chat.ts ChatMessage and types/index.ts ChatMessage.
 */
export interface VirtualChatMessage {
  /** Message ID (optional for local messages, required for store messages) */
  id?: string;
  /** Session ID (optional for local messages) */
  sessionId?: string;
  /** Message role */
  role: "user" | "assistant" | "system";
  /** Message content */
  content: string;
  /** Timestamp (ISO string) */
  timestamp?: string;
  /** Creation time (ISO string, alias for timestamp in store messages) */
  createdAt?: string;
  /** Whether message is currently streaming */
  streaming?: boolean;
  /** Token usage info */
  usage?: { promptTokens: number; completionTokens: number; totalTokens: number };
  tokensUsed?: number;
  latencyMs?: number;
}

export interface VirtualChatMessageListProps {
  /** Array of chat messages to display (compatible with multiple message formats) */
  messages: VirtualChatMessage[];
  /** Whether the chat is currently loading/streaming */
  isLoading?: boolean;
  /** Current streaming content */
  streamingContent?: string;
  /** Whether to use compact mode */
  isCompact?: boolean;
  /** Whether UI is in Chinese */
  isZh?: boolean;
  /** Callback when user scrolls to top (for loading more messages) */
  onLoadMore?: () => void;
  /** Whether more messages are available to load */
  hasMore?: boolean;
  /** Whether loading more messages is in progress */
  isLoadingMore?: boolean;
  /** Estimated height for each message (used for virtualization) */
  estimatedMessageHeight?: number;
  /** Number of items to render outside visible area */
  overscan?: number;
  /** Custom empty state message */
  emptyMessage?: string;
  /** Additional className */
  className?: string;
}

export interface VirtualChatMessageListRef {
  /** Scroll to the bottom of the list */
  scrollToBottom: (behavior?: "smooth" | "auto") => void;
  /** Scroll to a specific message by index */
  scrollToIndex: (index: number, options?: { align?: "start" | "center" | "end" }) => void;
  /** Get the current scroll position */
  getScrollPosition: () => { scrollTop: number; scrollHeight: number; clientHeight: number } | null;
  /** Jump to latest message (with visual feedback) */
  jumpToLatest: () => void;
  /** Check if currently at bottom */
  isAtBottom: () => boolean;
  /** Get new message count since last scroll */
  getUnreadCount: () => number;
}

// ============ Constants ============

const DEFAULT_ESTIMATED_HEIGHT = 80;
const DEFAULT_OVERSCAN = 5;
const SCROLL_THRESHOLD = 100; // pixels from bottom to trigger auto-scroll
const LOAD_MORE_THRESHOLD = 200; // pixels from top to trigger load more

// ============ Helper Components ============

interface LoadingIndicatorProps {
  streamingContent?: string;
  isZh?: boolean;
  isCompact?: boolean;
}

function LoadingIndicator({ streamingContent, isZh, isCompact }: LoadingIndicatorProps) {
  return (
    <div className="flex gap-2 px-3 py-2" role="status" aria-label={isZh ? "AI正在思考" : "AI thinking"}>
      <div
        className={`flex-shrink-0 rounded-lg bg-grid-isdp/20 flex items-center justify-center
          ${isCompact ? "w-6 h-6" : "w-8 h-8"}`}
      >
        <Bot className={isCompact ? "w-3 h-3" : "w-4 h-4"} />
      </div>
      <div className="flex-1 max-w-[80%]">
        <div className="inline-block px-3 py-2 rounded-xl rounded-tl-sm bg-grid-panel text-xs">
          {streamingContent ? (
            <p className="whitespace-pre-wrap break-words text-grid-text">
              {streamingContent}
              <span className="inline-block w-1.5 h-3 ml-0.5 bg-grid-accent animate-pulse" aria-hidden="true" />
            </p>
          ) : (
            <div className="flex items-center gap-1.5">
              <Loader2 className="w-3 h-3 text-grid-isdp animate-spin" aria-hidden="true" />
              <span className="text-grid-muted">{isZh ? "思考中..." : "Thinking..."}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

interface LoadMoreIndicatorProps {
  isLoading: boolean;
  isZh?: boolean;
}

function LoadMoreIndicator({ isLoading, isZh }: LoadMoreIndicatorProps) {
  return (
    <div className="flex justify-center py-2">
      {isLoading ? (
        <div className="flex items-center gap-2 text-xs text-grid-muted">
          <Loader2 className="w-3 h-3 animate-spin" />
          <span>{isZh ? "加载更多消息..." : "Loading more messages..."}</span>
        </div>
      ) : (
        <div className="text-xs text-grid-muted">
          {isZh ? "滚动到顶部加载更多" : "Scroll to top to load more"}
        </div>
      )}
    </div>
  );
}

interface ScrollToBottomButtonProps {
  onClick: () => void;
  isZh?: boolean;
  unreadCount?: number;
}

function ScrollToBottomButton({ onClick, isZh, unreadCount = 0 }: ScrollToBottomButtonProps) {
  return (
    <button
      onClick={onClick}
      className="absolute bottom-16 right-4 flex items-center gap-2 px-3 py-2 rounded-full bg-grid-panel border border-grid-border
                 shadow-lg hover:bg-grid-surface transition-all z-10 group"
      title={isZh ? "跳转到最新消息" : "Jump to latest message"}
      aria-label={isZh ? "跳转到最新消息" : "Jump to latest message"}
    >
      {unreadCount > 0 && (
        <span className="min-w-5 h-5 flex items-center justify-center px-1.5 rounded-full bg-grid-accent text-xs text-white font-medium">
          {unreadCount > 99 ? "99+" : unreadCount}
        </span>
      )}
      <span className="text-xs text-grid-muted group-hover:text-grid-text transition-colors hidden sm:inline">
        {isZh ? "最新" : "Latest"}
      </span>
      <ArrowDown className="w-4 h-4 text-grid-text" />
    </button>
  );
}

// ============ Main Component ============

export const VirtualChatMessageList = forwardRef<VirtualChatMessageListRef, VirtualChatMessageListProps>(
  function VirtualChatMessageList(
    {
      messages,
      isLoading = false,
      streamingContent = "",
      isCompact = false,
      isZh = true,
      onLoadMore,
      hasMore = false,
      isLoadingMore = false,
      estimatedMessageHeight = DEFAULT_ESTIMATED_HEIGHT,
      overscan = DEFAULT_OVERSCAN,
      emptyMessage,
      className = "",
    },
    ref
  ) {
    const parentRef = useRef<HTMLDivElement>(null);
    const [showScrollButton, setShowScrollButton] = useState(false);
    const [unreadCount, setUnreadCount] = useState(0);
    const isAtBottomRef = useRef(true);
    const lastMessageCountRef = useRef(messages.length);
    const lastSeenIndexRef = useRef(messages.length - 1);

    // Height cache for better performance
    const { getHeight, setHeight, estimateHeight, defaultHeight } = useHeightCache({
      maxSize: 500,
      defaultHeight: estimatedMessageHeight,
    });

    // Filter out system messages
    const displayMessages = useMemo(
      () => messages.filter((m) => m.role !== "system"),
      [messages]
    );

    // Calculate total items: messages + optional loading indicator + optional load more indicator
    const totalItems = useMemo(() => {
      let count = displayMessages.length;
      if (isLoading) count += 1;
      if (hasMore) count += 1;
      return count;
    }, [displayMessages.length, isLoading, hasMore]);

    // Create virtualizer instance with height caching
    const virtualizer = useVirtualizer({
      count: totalItems,
      getScrollElement: () => parentRef.current,
      estimateSize: useCallback((index: number) => {
        // Load more indicator at top
        if (hasMore && index === 0) return 40;
        // Loading indicator at bottom
        if (isLoading && index === totalItems - 1) return 60;

        // Calculate message index
        const messageIndex = hasMore ? index - 1 : index;
        const message = displayMessages[messageIndex];

        if (!message) return defaultHeight;

        // Try to get cached height
        const messageKey = message.id || `msg-${messageIndex}`;
        const cachedHeight = getHeight(messageKey, message.content);
        if (cachedHeight !== undefined) {
          return cachedHeight;
        }

        // Estimate height based on content
        return estimateHeight(message.content);
      }, [hasMore, isLoading, totalItems, displayMessages, defaultHeight, getHeight, estimateHeight]),
      overscan,
      // Enable smooth scrolling behavior
      scrollPaddingStart: hasMore ? 40 : 0,
    });

    // Expose methods via ref
    // Note: @tanstack/virtual-core only supports 'auto' | 'smooth' for behavior
    useImperativeHandle(ref, () => ({
      scrollToBottom: (behavior: "smooth" | "auto" = "smooth") => {
        if (displayMessages.length === 0) return;
        virtualizer.scrollToIndex(totalItems - 1, { align: "end", behavior });
        isAtBottomRef.current = true;
        setShowScrollButton(false);
        setUnreadCount(0);
        lastSeenIndexRef.current = displayMessages.length - 1;
      },
      scrollToIndex: (index: number, options?: { align?: "start" | "center" | "end" }) => {
        const adjustedIndex = hasMore ? index + 1 : index;
        virtualizer.scrollToIndex(adjustedIndex, { ...options, behavior: "smooth" });
      },
      getScrollPosition: () => {
        const element = parentRef.current;
        if (!element) return null;
        return {
          scrollTop: element.scrollTop,
          scrollHeight: element.scrollHeight,
          clientHeight: element.clientHeight,
        };
      },
      jumpToLatest: () => {
        if (displayMessages.length === 0) return;
        virtualizer.scrollToIndex(totalItems - 1, { align: "end", behavior: "smooth" });
        isAtBottomRef.current = true;
        setShowScrollButton(false);
        setUnreadCount(0);
        lastSeenIndexRef.current = displayMessages.length - 1;
      },
      isAtBottom: () => isAtBottomRef.current,
      getUnreadCount: () => unreadCount,
    }));

    // Handle scroll events
    const handleScroll = useCallback(() => {
      const element = parentRef.current;
      if (!element) return;

      const { scrollTop, scrollHeight, clientHeight } = element;
      const distanceFromBottom = scrollHeight - scrollTop - clientHeight;
      const distanceFromTop = scrollTop;

      // Update scroll button visibility
      setShowScrollButton(distanceFromBottom > SCROLL_THRESHOLD);

      // Track if we're at bottom
      isAtBottomRef.current = distanceFromBottom <= SCROLL_THRESHOLD;

      // Load more when near top
      if (hasMore && !isLoadingMore && distanceFromTop < LOAD_MORE_THRESHOLD) {
        onLoadMore?.();
      }
    }, [hasMore, isLoadingMore, onLoadMore]);

    // Auto-scroll to bottom when new messages arrive
    useEffect(() => {
      const messageCount = displayMessages.length;
      const didAddMessage = messageCount > lastMessageCountRef.current;
      const newMessageCount = messageCount - lastMessageCountRef.current;
      lastMessageCountRef.current = messageCount;

      if (didAddMessage) {
        if (isAtBottomRef.current) {
          // Auto-scroll if at bottom
          requestAnimationFrame(() => {
            virtualizer.scrollToIndex(totalItems - 1, { align: "end", behavior: "smooth" });
          });
          lastSeenIndexRef.current = messageCount - 1;
        } else {
          // Track unread messages when not at bottom
          setUnreadCount((prev) => prev + newMessageCount);
        }
      }
    }, [displayMessages.length, totalItems, virtualizer]);

    // Also scroll when streaming content updates if at bottom
    useEffect(() => {
      if (streamingContent && isAtBottomRef.current) {
        requestAnimationFrame(() => {
          virtualizer.scrollToIndex(totalItems - 1, { align: "end" });
        });
      }
    }, [streamingContent, totalItems, virtualizer]);

    // Attach scroll listener
    useEffect(() => {
      const element = parentRef.current;
      if (!element) return;

      element.addEventListener("scroll", handleScroll, { passive: true });
      return () => element.removeEventListener("scroll", handleScroll);
    }, [handleScroll]);

    // Empty state
    if (displayMessages.length === 0 && !isLoading) {
      return (
        <div
          className={`flex-1 flex items-center justify-center text-center text-sm text-grid-muted py-10 ${className}`}
          role="status"
        >
          {emptyMessage || (isZh ? "发送消息开始对话" : "Send a message to start conversation")}
        </div>
      );
    }

    // Get virtual items
    const virtualItems = virtualizer.getVirtualItems();

    return (
      <div className={`relative flex-1 ${className}`}>
        <div
          ref={parentRef}
          className="h-full overflow-y-auto"
          role="log"
          aria-live="polite"
          aria-label={isZh ? "聊天消息" : "Chat messages"}
        >
          <div
            style={{
              height: `${virtualizer.getTotalSize()}px`,
              width: "100%",
              position: "relative",
            }}
          >
            {virtualItems.map((virtualRow) => {
              const index = virtualRow.index;

              // Render load more indicator at top
              if (hasMore && index === 0) {
                return (
                  <div
                    key="load-more"
                    style={{
                      position: "absolute",
                      top: 0,
                      left: 0,
                      width: "100%",
                      height: `${virtualRow.size}px`,
                      transform: `translateY(${virtualRow.start}px)`,
                    }}
                  >
                    <LoadMoreIndicator isLoading={isLoadingMore} isZh={isZh} />
                  </div>
                );
              }

              // Render loading indicator at bottom
              if (isLoading && index === totalItems - 1) {
                return (
                  <div
                    key="loading"
                    style={{
                      position: "absolute",
                      top: 0,
                      left: 0,
                      width: "100%",
                      height: `${virtualRow.size}px`,
                      transform: `translateY(${virtualRow.start}px)`,
                    }}
                  >
                    <LoadingIndicator
                      streamingContent={streamingContent}
                      isZh={isZh}
                      isCompact={isCompact}
                    />
                  </div>
                );
              }

              // Calculate message index (offset by load more indicator if present)
              const messageIndex = hasMore ? index - 1 : index;
              const message = displayMessages[messageIndex];

              if (!message) return null;

              // Generate a stable key: prefer id, fallback to timestamp-index
              const messageKey = message.id || `${message.timestamp || message.createdAt || messageIndex}-${messageIndex}`;

              return (
                <div
                  key={messageKey}
                  data-index={index}
                  ref={(el) => {
                    // Measure and cache height
                    virtualizer.measureElement(el);
                    if (el) {
                      const height = el.getBoundingClientRect().height;
                      if (height > 0) {
                        setHeight(messageKey, height, message.content);
                      }
                    }
                  }}
                  style={{
                    position: "absolute",
                    top: 0,
                    left: 0,
                    width: "100%",
                    transform: `translateY(${virtualRow.start}px)`,
                  }}
                  className="px-3 py-2"
                >
                  <MessageBubble message={message} isCompact={isCompact} />
                </div>
              );
            })}
          </div>
        </div>

        {/* Jump to latest button with unread count */}
        {showScrollButton && (
          <ScrollToBottomButton
            onClick={() => {
              virtualizer.scrollToIndex(totalItems - 1, { align: "end", behavior: "smooth" });
              isAtBottomRef.current = true;
              setShowScrollButton(false);
              setUnreadCount(0);
              lastSeenIndexRef.current = displayMessages.length - 1;
            }}
            isZh={isZh}
            unreadCount={unreadCount}
          />
        )}
      </div>
    );
  }
);

export default VirtualChatMessageList;
