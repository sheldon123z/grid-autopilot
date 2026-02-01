/**
 * useCrossTabSync - 跨标签页同步 Hook
 *
 * 使用 BroadcastChannel API 实现跨标签页状态同步，
 * 确保多个标签页之间的状态一致性。
 */

import { useCallback, useEffect, useRef } from "react";

// ============================================
// Types
// ============================================

export interface CrossTabMessage<T = unknown> {
  /** Message type */
  type: string;
  /** Message payload */
  payload: T;
  /** Sender tab ID */
  senderId: string;
  /** Timestamp */
  timestamp: number;
}

export interface CrossTabSyncOptions<T> {
  /** Channel name for communication */
  channelName: string;
  /** Message handlers by type */
  handlers: Record<string, (payload: T) => void>;
  /** Called when another tab joins */
  onTabJoin?: (tabId: string) => void;
  /** Called when another tab leaves */
  onTabLeave?: (tabId: string) => void;
  /** Enable debug logging */
  debug?: boolean;
}

export interface UseCrossTabSyncResult<T> {
  /** Send a message to other tabs */
  broadcast: (type: string, payload: T) => void;
  /** Request state sync from other tabs */
  requestSync: () => void;
  /** Current tab ID */
  tabId: string;
  /** Whether BroadcastChannel is supported */
  isSupported: boolean;
}

// ============================================
// Utilities
// ============================================

function generateTabId(): string {
  return `tab-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function isBroadcastChannelSupported(): boolean {
  return typeof BroadcastChannel !== "undefined";
}

// ============================================
// Hook Implementation
// ============================================

/**
 * Hook for cross-tab state synchronization using BroadcastChannel
 *
 * @example
 * ```tsx
 * function ChatApp() {
 *   const { messages, setMessages } = useChatStore();
 *
 *   const { broadcast } = useCrossTabSync({
 *     channelName: 'chat-sync',
 *     handlers: {
 *       NEW_MESSAGE: (message) => {
 *         setMessages(prev => [...prev, message]);
 *       },
 *       SYNC_REQUEST: () => {
 *         // Send current state to requesting tab
 *         broadcast('SYNC_RESPONSE', messages);
 *       },
 *       SYNC_RESPONSE: (syncedMessages) => {
 *         setMessages(syncedMessages);
 *       },
 *     },
 *   });
 *
 *   const sendMessage = (content: string) => {
 *     const newMessage = createMessage(content);
 *     setMessages(prev => [...prev, newMessage]);
 *     broadcast('NEW_MESSAGE', newMessage);
 *   };
 *
 *   return <MessageList messages={messages} />;
 * }
 * ```
 */
export function useCrossTabSync<T = unknown>(
  options: CrossTabSyncOptions<T>
): UseCrossTabSyncResult<T> {
  const { channelName, handlers, onTabJoin, onTabLeave, debug = false } = options;

  const tabIdRef = useRef<string>(generateTabId());
  const channelRef = useRef<BroadcastChannel | null>(null);
  const isSupported = isBroadcastChannelSupported();

  // Debug logger
  const log = useCallback(
    (...args: unknown[]) => {
      if (debug) {
        console.log(`[CrossTabSync:${tabIdRef.current.slice(-6)}]`, ...args);
      }
    },
    [debug]
  );

  // Initialize BroadcastChannel
  useEffect(() => {
    if (!isSupported) {
      console.warn("[CrossTabSync] BroadcastChannel not supported in this browser");
      return;
    }

    const channel = new BroadcastChannel(channelName);
    channelRef.current = channel;

    // Handle incoming messages
    channel.onmessage = (event: MessageEvent<CrossTabMessage<T>>) => {
      const message = event.data;

      // Ignore messages from self
      if (message.senderId === tabIdRef.current) {
        return;
      }

      log("Received:", message.type, message.payload);

      // Handle special system messages
      if (message.type === "__TAB_JOIN__") {
        onTabJoin?.(message.senderId);
        return;
      }

      if (message.type === "__TAB_LEAVE__") {
        onTabLeave?.(message.senderId);
        return;
      }

      if (message.type === "__SYNC_REQUEST__") {
        // Handle sync request - call handler if registered
        handlers.SYNC_REQUEST?.(message.payload);
        return;
      }

      // Call registered handler
      const handler = handlers[message.type];
      if (handler) {
        handler(message.payload);
      } else {
        log("No handler for message type:", message.type);
      }
    };

    // Announce tab join
    const joinMessage: CrossTabMessage<null> = {
      type: "__TAB_JOIN__",
      payload: null,
      senderId: tabIdRef.current,
      timestamp: Date.now(),
    };
    channel.postMessage(joinMessage);
    log("Tab joined");

    // Cleanup on unmount
    return () => {
      // Announce tab leave
      const leaveMessage: CrossTabMessage<null> = {
        type: "__TAB_LEAVE__",
        payload: null,
        senderId: tabIdRef.current,
        timestamp: Date.now(),
      };
      channel.postMessage(leaveMessage);

      channel.close();
      channelRef.current = null;
      log("Tab left");
    };
  }, [channelName, handlers, onTabJoin, onTabLeave, log, isSupported]);

  // Broadcast message to other tabs
  const broadcast = useCallback(
    (type: string, payload: T) => {
      if (!channelRef.current) {
        log("Cannot broadcast: channel not initialized");
        return;
      }

      const message: CrossTabMessage<T> = {
        type,
        payload,
        senderId: tabIdRef.current,
        timestamp: Date.now(),
      };

      channelRef.current.postMessage(message);
      log("Broadcast:", type, payload);
    },
    [log]
  );

  // Request sync from other tabs
  const requestSync = useCallback(() => {
    if (!channelRef.current) {
      log("Cannot request sync: channel not initialized");
      return;
    }

    const message: CrossTabMessage<null> = {
      type: "__SYNC_REQUEST__",
      payload: null,
      senderId: tabIdRef.current,
      timestamp: Date.now(),
    };

    channelRef.current.postMessage(message);
    log("Requested sync");
  }, [log]);

  return {
    broadcast,
    requestSync,
    tabId: tabIdRef.current,
    isSupported,
  };
}

// ============================================
// Zustand Middleware Helper
// ============================================

/**
 * Create a cross-tab sync middleware for Zustand
 *
 * @example
 * ```ts
 * const useChatStore = create(
 *   crossTabSync(
 *     persist(
 *       (set, get) => ({
 *         messages: [],
 *         addMessage: (msg) => set(state => ({ messages: [...state.messages, msg] })),
 *       }),
 *       { name: 'chat-store' }
 *     ),
 *     { channelName: 'chat-sync' }
 *   )
 * );
 * ```
 */
export function createCrossTabSyncMiddleware(channelName: string) {
  if (!isBroadcastChannelSupported()) {
    // Return identity function if not supported
    return <T>(config: T): T => config;
  }

  const channel = new BroadcastChannel(channelName);
  const tabId = generateTabId();

  return function crossTabSyncMiddleware<T extends object>(
    config: (
      set: (partial: Partial<T> | ((state: T) => Partial<T>)) => void,
      get: () => T,
      api: unknown
    ) => T
  ) {
    return (
      set: (partial: Partial<T> | ((state: T) => Partial<T>)) => void,
      get: () => T,
      api: unknown
    ) => {
      // Wrap set to broadcast changes
      const syncedSet = (partial: Partial<T> | ((state: T) => Partial<T>)) => {
        set(partial);

        // Broadcast state change
        const newState = get();
        const message: CrossTabMessage<T> = {
          type: "__STATE_UPDATE__",
          payload: newState,
          senderId: tabId,
          timestamp: Date.now(),
        };
        channel.postMessage(message);
      };

      // Listen for state updates from other tabs
      channel.onmessage = (event: MessageEvent<CrossTabMessage<T>>) => {
        const message = event.data;

        if (message.senderId === tabId) {
          return;
        }

        if (message.type === "__STATE_UPDATE__") {
          // Apply state from other tab
          set(message.payload);
        }
      };

      return config(syncedSet, get, api);
    };
  };
}

export default useCrossTabSync;
