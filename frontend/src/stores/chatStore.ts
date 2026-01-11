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

const createId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

interface ChatState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  messages: Record<string, ChatMessage[]>;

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

  sendMessage: (content: string, sessionId?: string, context?: ChatSession["contextData"]) => Promise<void>;
  loadMessages: (sessionId: string) => Promise<void>;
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
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      sessions: [],
      activeSessionId: null,
      messages: {},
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

      sendMessage: async (content, sessionId, context) => {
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
            context
          );
        } finally {
          set({ isLoading: false });
        }
      },

      loadMessages: async (sessionId) => {
        const response = await chatApi.getMessages(sessionId, 100);
        set((state) => ({
          messages: {
            ...state.messages,
            [sessionId]: response.messages,
          },
        }));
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
