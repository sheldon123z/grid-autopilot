import { create } from "zustand";
import type { ChatMessage } from "../types/chat";
import { chatApi } from "../services/chatApi";

const createId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
};

interface MessageState {
  messages: Record<string, ChatMessage[]>;
  streamingMessageId: string | null;

  loadMessages: (sessionId: string) => Promise<void>;
  sendMessage: (
    content: string,
    sessionId: string,
    onChunk: (chunk: string) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
    context?: any
  ) => Promise<void>;

  setStreamingMessage: (messageId: string | null) => void;
  appendToStreamingMessage: (content: string) => void;
  finalizeStreamingMessage: () => void;
  addMessage: (sessionId: string, message: ChatMessage) => void;
}

export const useMessageStore = create<MessageState>()((set, get) => ({
  messages: {},
  streamingMessageId: null,

  loadMessages: async (sessionId) => {
    const response = await chatApi.getMessages(sessionId, 100);
    set((state) => ({
      messages: {
        ...state.messages,
        [sessionId]: response.messages,
      },
    }));
  },

  sendMessage: async (content, sessionId, onChunk, onComplete, onError, context) => {
    const messageId = createId();

    set((state) => ({
      messages: {
        ...state.messages,
        [sessionId]: [
          ...(state.messages[sessionId] || []),
          {
            id: createId(),
            sessionId,
            role: "user",
            content,
            createdAt: new Date().toISOString(),
          },
          {
            id: messageId,
            sessionId,
            role: "assistant",
            content: "",
            createdAt: new Date().toISOString(),
            streaming: true,
          },
        ],
      },
      streamingMessageId: messageId,
    }));

    try {
      await chatApi.sendMessage(
        sessionId,
        content,
        onChunk,
        onComplete,
        onError,
        context
      );
    } finally {
      set({ streamingMessageId: null });
    }
  },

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

  addMessage: (sessionId, message) =>
    set((state) => ({
      messages: {
        ...state.messages,
        [sessionId]: [...(state.messages[sessionId] || []), message],
      },
    })),
}));