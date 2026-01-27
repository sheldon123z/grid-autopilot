import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type {
  ChatMessage,
  ChatSession,
  QuickChatState,
  SelectionContext,
} from "../types/chat";
import { chatApi } from "../services/chatApi";
import { executionApi } from "../services/executionApi";

const DEFAULT_USER_ID = "default";

// ============ Pagination & Memory Configuration ============

/** Default page size for message loading */
const DEFAULT_PAGE_SIZE = 50;

/** Maximum messages to keep in memory per session */
const MAX_MESSAGES_IN_MEMORY = 500;

/** Threshold at which to start cleanup (percentage of max) */
const CLEANUP_THRESHOLD = 0.8;

/** Number of messages to remove during cleanup */
const CLEANUP_BATCH_SIZE = 100;

const createId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

// ============ Pagination State ============

export interface MessagePaginationState {
  /** Current page number (1-indexed) */
  page: number;
  /** Total number of messages available */
  total: number;
  /** Whether more messages are available to load */
  hasMore: boolean;
  /** Whether currently loading more messages */
  isLoadingMore: boolean;
}

interface ChatState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  messages: Record<string, ChatMessage[]>;
  /** Pagination state per session */
  pagination: Record<string, MessagePaginationState>;

  isSidebarOpen: boolean;
  isSessionListOpen: boolean;
  isLoading: boolean;

  selectionContext: SelectionContext | null;
  quickChat: QuickChatState;

  streamingMessageId: string | null;

  createSession: (title?: string, context?: ChatSession["contextData"]) => Promise<string>;
  deleteSession: (sessionId: string) => Promise<void>;
  setActiveSession: (sessionId: string) => void;
  updateSessionTitle: (sessionId: string, title: string) => Promise<void>;
  loadSessions: () => Promise<void>;

  sendMessage: (content: string, sessionId?: string, context?: ChatSession["contextData"], fileIds?: string[]) => Promise<void>;
  loadMessages: (sessionId: string) => Promise<void>;
  /** Load more (older) messages for a session */
  loadMoreMessages: (sessionId: string) => Promise<void>;
  startBackgroundExecution: (content: string, sessionId?: string) => Promise<void>;

  toggleSidebar: () => void;
  openSidebar: () => void;
  closeSidebar: () => void;
  toggleSessionList: () => void;

  setSelectionContext: (context: SelectionContext | null) => void;
  openQuickChat: (position: { x: number; y: number }, prefillText?: string) => void;
  closeQuickChat: () => void;

  setStreamingMessage: (messageId: string | null) => void;
  appendToStreamingMessage: (content: string) => void;
  finalizeStreamingMessage: () => void;

  /** Cleanup old messages when memory threshold exceeded */
  cleanupOldMessages: (sessionId?: string) => void;
  /** Get pagination state for a session */
  getPagination: (sessionId: string) => MessagePaginationState | null;
  /** Check if session has more messages to load */
  hasMoreMessages: (sessionId: string) => boolean;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      sessions: [],
      activeSessionId: null,
      messages: {},
      pagination: {},
      isSidebarOpen: false,
      isSessionListOpen: false,
      isLoading: false,
      selectionContext: null,
      quickChat: { isOpen: false, position: { x: 0, y: 0 } },
      streamingMessageId: null,

      createSession: async (title = "新对话", context = {}) => {
        const session = await chatApi.createSession({
          userId: DEFAULT_USER_ID,
          title,
          context,
        });

        set((state) => ({
          sessions: [session, ...state.sessions],
          activeSessionId: session.id,
          messages: { ...state.messages, [session.id]: [] },
        }));

        return session.id;
      },

      deleteSession: async (sessionId) => {
        await chatApi.deleteSession(sessionId);
        set((state) => {
          const nextSessions = state.sessions.filter((s) => s.id !== sessionId);
          const nextMessages = { ...state.messages };
          delete nextMessages[sessionId];
          return {
            sessions: nextSessions,
            messages: nextMessages,
            activeSessionId:
              state.activeSessionId === sessionId
                ? nextSessions[0]?.id || null
                : state.activeSessionId,
          };
        });
      },

      setActiveSession: (sessionId) => set({ activeSessionId: sessionId }),

      updateSessionTitle: async (sessionId, title) => {
        const updated = await chatApi.updateSession(sessionId, { title });
        set((state) => ({
          sessions: state.sessions.map((session) =>
            session.id === sessionId ? { ...session, title: updated.title } : session
          ),
        }));
      },

      loadSessions: async () => {
        const response = await chatApi.listSessions(DEFAULT_USER_ID, 1, 50);
        set((state) => ({
          sessions: response.sessions,
          activeSessionId: state.activeSessionId || response.sessions[0]?.id || null,
        }));
      },

      sendMessage: async (content, sessionId, context, fileIds) => {
        const state = get();
        const targetSessionId = sessionId || state.activeSessionId || (await state.createSession());
        const userMessage: ChatMessage = {
          id: createId(),
          sessionId: targetSessionId,
          role: "user",
          content,
          createdAt: new Date().toISOString(),
        };

        const streamingMessageId = createId();
        const assistantMessage: ChatMessage = {
          id: streamingMessageId,
          sessionId: targetSessionId,
          role: "assistant",
          content: "",
          createdAt: new Date().toISOString(),
          streaming: true,
        };

        set((current) => ({
          messages: {
            ...current.messages,
            [targetSessionId]: [
              ...(current.messages[targetSessionId] || []),
              userMessage,
              assistantMessage,
            ],
          },
          streamingMessageId,
          isLoading: true,
        }));

        try {
          await chatApi.sendMessage(
            targetSessionId,
            content,
            (chunk) => get().appendToStreamingMessage(chunk),
            () => get().finalizeStreamingMessage(),
            () => get().finalizeStreamingMessage(),
            context,
            fileIds
          );
        } finally {
          set({ isLoading: false });
        }
      },

      loadMessages: async (sessionId) => {
        const response = await chatApi.getMessages(sessionId, DEFAULT_PAGE_SIZE);
        set((state) => ({
          messages: {
            ...state.messages,
            [sessionId]: response.messages,
          },
          pagination: {
            ...state.pagination,
            [sessionId]: {
              page: 1,
              total: response.total,
              hasMore: response.hasMore,
              isLoadingMore: false,
            },
          },
        }));
      },

      loadMoreMessages: async (sessionId) => {
        const state = get();
        const currentPagination = state.pagination[sessionId];

        // Don't load if already loading or no more messages
        if (!currentPagination || currentPagination.isLoadingMore || !currentPagination.hasMore) {
          return;
        }

        // Set loading state
        set((s) => ({
          pagination: {
            ...s.pagination,
            [sessionId]: {
              ...s.pagination[sessionId],
              isLoadingMore: true,
            },
          },
        }));

        try {
          const currentMessages = state.messages[sessionId] || [];
          const oldestMessageId = currentMessages[0]?.id;

          // Load older messages (before the oldest current message)
          const response = await chatApi.getMessages(sessionId, DEFAULT_PAGE_SIZE, oldestMessageId);

          set((s) => {
            const existingMessages = s.messages[sessionId] || [];
            // Prepend older messages, avoiding duplicates
            const existingIds = new Set(existingMessages.map((m) => m.id));
            const newMessages = response.messages.filter((m) => !existingIds.has(m.id));

            // Check if we should cleanup (memory management)
            const totalMessages = newMessages.length + existingMessages.length;
            let finalMessages = [...newMessages, ...existingMessages];

            if (totalMessages > MAX_MESSAGES_IN_MEMORY * CLEANUP_THRESHOLD) {
              // Remove oldest messages from the end (newest first, oldest last)
              const toRemove = Math.min(CLEANUP_BATCH_SIZE, finalMessages.length - DEFAULT_PAGE_SIZE);
              if (toRemove > 0) {
                finalMessages = finalMessages.slice(0, finalMessages.length - toRemove);
              }
            }

            return {
              messages: {
                ...s.messages,
                [sessionId]: finalMessages,
              },
              pagination: {
                ...s.pagination,
                [sessionId]: {
                  page: currentPagination.page + 1,
                  total: response.total,
                  hasMore: response.hasMore,
                  isLoadingMore: false,
                },
              },
            };
          });
        } catch (error) {
          // Reset loading state on error
          set((s) => ({
            pagination: {
              ...s.pagination,
              [sessionId]: {
                ...s.pagination[sessionId],
                isLoadingMore: false,
              },
            },
          }));
          throw error;
        }
      },

      startBackgroundExecution: async (content, sessionId) => {
        const state = get();
        const targetSessionId = sessionId || state.activeSessionId || (await state.createSession());
        const userMessage: ChatMessage = {
          id: createId(),
          sessionId: targetSessionId,
          role: "user",
          content,
          createdAt: new Date().toISOString(),
        };

        set((current) => ({
          messages: {
            ...current.messages,
            [targetSessionId]: [...(current.messages[targetSessionId] || []), userMessage],
          },
          isLoading: true,
        }));

        try {
          const summary = await executionApi.startBackgroundExecution({
            message: content,
            sessionId: targetSessionId,
            userId: DEFAULT_USER_ID,
          });

          const assistantMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "assistant",
            content: `任务已在后台执行。执行ID: ${summary.executionId}。请前往执行中心查看进度。`,
            createdAt: new Date().toISOString(),
          };

          set((current) => ({
            messages: {
              ...current.messages,
              [targetSessionId]: [...(current.messages[targetSessionId] || []), assistantMessage],
            },
          }));
        } catch (error) {
          const assistantMessage: ChatMessage = {
            id: createId(),
            sessionId: targetSessionId,
            role: "assistant",
            content: `后台执行启动失败: ${error instanceof Error ? error.message : "未知错误"}`,
            createdAt: new Date().toISOString(),
          };

          set((current) => ({
            messages: {
              ...current.messages,
              [targetSessionId]: [...(current.messages[targetSessionId] || []), assistantMessage],
            },
          }));
        } finally {
          set({ isLoading: false });
        }
      },

      toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
      openSidebar: () => set({ isSidebarOpen: true }),
      closeSidebar: () => set({ isSidebarOpen: false }),
      toggleSessionList: () => set((state) => ({ isSessionListOpen: !state.isSessionListOpen })),

      setSelectionContext: (context) => set({ selectionContext: context }),
      openQuickChat: (position, prefillText) =>
        set({ quickChat: { isOpen: true, position, prefillText } }),
      closeQuickChat: () => set({ quickChat: { isOpen: false, position: { x: 0, y: 0 } } }),

      setStreamingMessage: (messageId) => set({ streamingMessageId: messageId }),
      appendToStreamingMessage: (content) =>
        set((state) => {
          const messageId = state.streamingMessageId;
          if (!messageId) return state;

          const updatedMessages = { ...state.messages };
          Object.keys(updatedMessages).forEach((sessionId) => {
            updatedMessages[sessionId] = updatedMessages[sessionId].map((message) =>
              message.id === messageId
                ? { ...message, content: `${message.content}${content}` }
                : message
            );
          });

          return { messages: updatedMessages };
        }),
      finalizeStreamingMessage: () =>
        set((state) => {
          const messageId = state.streamingMessageId;
          if (!messageId) return state;

          const updatedMessages = { ...state.messages };
          Object.keys(updatedMessages).forEach((sessionId) => {
            updatedMessages[sessionId] = updatedMessages[sessionId].map((message) =>
              message.id === messageId ? { ...message, streaming: false } : message
            );
          });

          return { messages: updatedMessages, streamingMessageId: null };
        }),

      // ============ Memory Management ============

      cleanupOldMessages: (sessionId?: string) => {
        set((state) => {
          const updatedMessages = { ...state.messages };
          const sessionsToClean = sessionId ? [sessionId] : Object.keys(updatedMessages);

          sessionsToClean.forEach((sid) => {
            const messages = updatedMessages[sid];
            if (!messages || messages.length <= MAX_MESSAGES_IN_MEMORY * CLEANUP_THRESHOLD) {
              return;
            }

            // Keep the most recent messages, remove older ones
            const toKeep = MAX_MESSAGES_IN_MEMORY - CLEANUP_BATCH_SIZE;
            updatedMessages[sid] = messages.slice(-toKeep);

            // Update pagination to reflect that we have more messages available
            const currentPagination = state.pagination[sid];
            if (currentPagination) {
              state.pagination[sid] = {
                ...currentPagination,
                hasMore: true, // Since we removed messages, there are more to load
              };
            }
          });

          return { messages: updatedMessages };
        });
      },

      getPagination: (sessionId: string) => {
        return get().pagination[sessionId] || null;
      },

      hasMoreMessages: (sessionId: string) => {
        const pagination = get().pagination[sessionId];
        return pagination?.hasMore ?? false;
      },
    }),
    {
      name: "grid-chat-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        activeSessionId: state.activeSessionId,
        isSidebarOpen: state.isSidebarOpen,
      }),
    }
  )
);
