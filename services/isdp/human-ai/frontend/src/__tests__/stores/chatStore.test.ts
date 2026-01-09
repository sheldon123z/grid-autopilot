import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, renderHook } from "@testing-library/react";
import { useChatStore } from "../../stores/chatStore";
import { chatApi } from "../../services/chatApi";
import type { ChatMessage, ChatSession } from "../../types/chat";

// Mock chatApi
vi.mock("../../services/chatApi", () => ({
  chatApi: {
    createSession: vi.fn(),
    deleteSession: vi.fn(),
    updateSession: vi.fn(),
    listSessions: vi.fn(),
    getMessages: vi.fn(),
    sendMessage: vi.fn(),
  },
}));

const mockSession: ChatSession = {
  id: "session-1",
  userId: "default",
  title: "Test Session",
  contextData: {},
  messageCount: 0,
  createdAt: "2024-01-01T00:00:00Z",
  updatedAt: "2024-01-01T00:00:00Z",
};

const mockMessage: ChatMessage = {
  id: "msg-1",
  sessionId: "session-1",
  role: "user",
  content: "Hello",
  createdAt: "2024-01-01T00:00:00Z",
};

describe("chatStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Reset store state
    const { result } = renderHook(() => useChatStore());
    act(() => {
      useChatStore.setState({
        sessions: [],
        activeSessionId: null,
        messages: {},
        isSidebarOpen: false,
        isSessionListOpen: false,
        isLoading: false,
        selectionContext: null,
        quickChat: { isOpen: false, position: { x: 0, y: 0 } },
        streamingMessageId: null,
      });
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("initial state", () => {
    it("should have correct initial state", () => {
      const { result } = renderHook(() => useChatStore());

      expect(result.current.sessions).toEqual([]);
      expect(result.current.activeSessionId).toBeNull();
      expect(result.current.messages).toEqual({});
      expect(result.current.isSidebarOpen).toBe(false);
      expect(result.current.isLoading).toBe(false);
      expect(result.current.streamingMessageId).toBeNull();
    });
  });

  describe("createSession", () => {
    it("should create a new session and set it as active", async () => {
      vi.mocked(chatApi.createSession).mockResolvedValue(mockSession);

      const { result } = renderHook(() => useChatStore());

      let sessionId: string;
      await act(async () => {
        sessionId = await result.current.createSession("New Session");
      });

      expect(chatApi.createSession).toHaveBeenCalledWith({
        userId: "default",
        title: "New Session",
        context: {},
      });
      expect(result.current.sessions).toHaveLength(1);
      expect(result.current.sessions[0]).toEqual(mockSession);
      expect(result.current.activeSessionId).toBe(mockSession.id);
    });

    it("should use default title when not provided", async () => {
      vi.mocked(chatApi.createSession).mockResolvedValue(mockSession);

      const { result } = renderHook(() => useChatStore());

      await act(async () => {
        await result.current.createSession();
      });

      expect(chatApi.createSession).toHaveBeenCalledWith({
        userId: "default",
        title: "新对话",
        context: {},
      });
    });

    it("should prepend new session to existing sessions", async () => {
      const existingSession = { ...mockSession, id: "existing-1" };
      vi.mocked(chatApi.createSession).mockResolvedValue(mockSession);

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({ sessions: [existingSession] });
      });

      await act(async () => {
        await result.current.createSession();
      });

      expect(result.current.sessions[0]).toEqual(mockSession);
      expect(result.current.sessions[1]).toEqual(existingSession);
    });
  });

  describe("deleteSession", () => {
    it("should delete session and remove from state", async () => {
      vi.mocked(chatApi.deleteSession).mockResolvedValue();

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          sessions: [mockSession],
          activeSessionId: mockSession.id,
          messages: { [mockSession.id]: [mockMessage] },
        });
      });

      await act(async () => {
        await result.current.deleteSession(mockSession.id);
      });

      expect(chatApi.deleteSession).toHaveBeenCalledWith(mockSession.id);
      expect(result.current.sessions).toHaveLength(0);
      expect(result.current.messages[mockSession.id]).toBeUndefined();
    });

    it("should update activeSessionId when active session is deleted", async () => {
      const session2 = { ...mockSession, id: "session-2" };
      vi.mocked(chatApi.deleteSession).mockResolvedValue();

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          sessions: [mockSession, session2],
          activeSessionId: mockSession.id,
        });
      });

      await act(async () => {
        await result.current.deleteSession(mockSession.id);
      });

      expect(result.current.activeSessionId).toBe(session2.id);
    });

    it("should set activeSessionId to null when last session is deleted", async () => {
      vi.mocked(chatApi.deleteSession).mockResolvedValue();

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          sessions: [mockSession],
          activeSessionId: mockSession.id,
        });
      });

      await act(async () => {
        await result.current.deleteSession(mockSession.id);
      });

      expect(result.current.activeSessionId).toBeNull();
    });
  });

  describe("setActiveSession", () => {
    it("should set the active session", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.setActiveSession("session-1");
      });

      expect(result.current.activeSessionId).toBe("session-1");
    });
  });

  describe("updateSessionTitle", () => {
    it("should update session title", async () => {
      const updatedSession = { ...mockSession, title: "Updated Title" };
      vi.mocked(chatApi.updateSession).mockResolvedValue(updatedSession);

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({ sessions: [mockSession] });
      });

      await act(async () => {
        await result.current.updateSessionTitle(mockSession.id, "Updated Title");
      });

      expect(chatApi.updateSession).toHaveBeenCalledWith(mockSession.id, {
        title: "Updated Title",
      });
      expect(result.current.sessions[0].title).toBe("Updated Title");
    });
  });

  describe("loadSessions", () => {
    it("should load sessions from API", async () => {
      vi.mocked(chatApi.listSessions).mockResolvedValue({
        sessions: [mockSession],
        total: 1,
        page: 1,
        pageSize: 50,
      });

      const { result } = renderHook(() => useChatStore());

      await act(async () => {
        await result.current.loadSessions();
      });

      expect(chatApi.listSessions).toHaveBeenCalledWith("default", 1, 50);
      expect(result.current.sessions).toEqual([mockSession]);
    });

    it("should set activeSessionId to first session if none is set", async () => {
      vi.mocked(chatApi.listSessions).mockResolvedValue({
        sessions: [mockSession],
        total: 1,
        page: 1,
        pageSize: 50,
      });

      const { result } = renderHook(() => useChatStore());

      await act(async () => {
        await result.current.loadSessions();
      });

      expect(result.current.activeSessionId).toBe(mockSession.id);
    });

    it("should preserve existing activeSessionId", async () => {
      vi.mocked(chatApi.listSessions).mockResolvedValue({
        sessions: [mockSession],
        total: 1,
        page: 1,
        pageSize: 50,
      });

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({ activeSessionId: "existing-id" });
      });

      await act(async () => {
        await result.current.loadSessions();
      });

      expect(result.current.activeSessionId).toBe("existing-id");
    });
  });

  describe("sendMessage", () => {
    it("should add user and assistant messages to state", async () => {
      vi.mocked(chatApi.sendMessage).mockImplementation(
        async (sessionId, content, onChunk, onComplete) => {
          onChunk("Hello ");
          onChunk("World");
          onComplete();
        }
      );

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          activeSessionId: mockSession.id,
          sessions: [mockSession],
          messages: { [mockSession.id]: [] },
        });
      });

      await act(async () => {
        await result.current.sendMessage("Test message");
      });

      const messages = result.current.messages[mockSession.id];
      expect(messages).toHaveLength(2);
      expect(messages[0].role).toBe("user");
      expect(messages[0].content).toBe("Test message");
      expect(messages[1].role).toBe("assistant");
    });

    it("should create new session if none is active", async () => {
      vi.mocked(chatApi.createSession).mockResolvedValue(mockSession);
      vi.mocked(chatApi.sendMessage).mockImplementation(
        async (sessionId, content, onChunk, onComplete) => {
          onComplete();
        }
      );

      const { result } = renderHook(() => useChatStore());

      await act(async () => {
        await result.current.sendMessage("Test message");
      });

      expect(chatApi.createSession).toHaveBeenCalled();
    });

    it("should set isLoading during message send", async () => {
      let resolveMessage: () => void;
      const messagePromise = new Promise<void>((resolve) => {
        resolveMessage = resolve;
      });

      vi.mocked(chatApi.sendMessage).mockImplementation(
        async (sessionId, content, onChunk, onComplete) => {
          await messagePromise;
          onComplete();
        }
      );

      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          activeSessionId: mockSession.id,
          sessions: [mockSession],
          messages: { [mockSession.id]: [] },
        });
      });

      let sendPromise: Promise<void>;
      act(() => {
        sendPromise = result.current.sendMessage("Test");
      });

      // isLoading should be true during the send
      expect(result.current.isLoading).toBe(true);

      await act(async () => {
        resolveMessage!();
        await sendPromise;
      });

      expect(result.current.isLoading).toBe(false);
    });
  });

  describe("loadMessages", () => {
    it("should load messages for a session", async () => {
      vi.mocked(chatApi.getMessages).mockResolvedValue({
        messages: [mockMessage],
        total: 1,
        hasMore: false,
      });

      const { result } = renderHook(() => useChatStore());

      await act(async () => {
        await result.current.loadMessages(mockSession.id);
      });

      expect(chatApi.getMessages).toHaveBeenCalledWith(mockSession.id, 100);
      expect(result.current.messages[mockSession.id]).toEqual([mockMessage]);
    });
  });

  describe("sidebar controls", () => {
    it("should toggle sidebar", () => {
      const { result } = renderHook(() => useChatStore());

      expect(result.current.isSidebarOpen).toBe(false);

      act(() => {
        result.current.toggleSidebar();
      });

      expect(result.current.isSidebarOpen).toBe(true);

      act(() => {
        result.current.toggleSidebar();
      });

      expect(result.current.isSidebarOpen).toBe(false);
    });

    it("should open sidebar", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.openSidebar();
      });

      expect(result.current.isSidebarOpen).toBe(true);
    });

    it("should close sidebar", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({ isSidebarOpen: true });
      });

      act(() => {
        result.current.closeSidebar();
      });

      expect(result.current.isSidebarOpen).toBe(false);
    });

    it("should toggle session list", () => {
      const { result } = renderHook(() => useChatStore());

      expect(result.current.isSessionListOpen).toBe(false);

      act(() => {
        result.current.toggleSessionList();
      });

      expect(result.current.isSessionListOpen).toBe(true);
    });
  });

  describe("selection context", () => {
    it("should set selection context", () => {
      const { result } = renderHook(() => useChatStore());

      const context = {
        text: "selected text",
        position: { x: 100, y: 200 },
        source: "test",
      };

      act(() => {
        result.current.setSelectionContext(context);
      });

      expect(result.current.selectionContext).toEqual(context);
    });

    it("should clear selection context", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.setSelectionContext({
          text: "test",
          position: { x: 0, y: 0 },
        });
      });

      act(() => {
        result.current.setSelectionContext(null);
      });

      expect(result.current.selectionContext).toBeNull();
    });
  });

  describe("quick chat", () => {
    it("should open quick chat with position", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.openQuickChat({ x: 100, y: 200 });
      });

      expect(result.current.quickChat.isOpen).toBe(true);
      expect(result.current.quickChat.position).toEqual({ x: 100, y: 200 });
    });

    it("should open quick chat with prefill text", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.openQuickChat({ x: 100, y: 200 }, "prefilled");
      });

      expect(result.current.quickChat.prefillText).toBe("prefilled");
    });

    it("should close quick chat and reset position", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.openQuickChat({ x: 100, y: 200 });
      });

      act(() => {
        result.current.closeQuickChat();
      });

      expect(result.current.quickChat.isOpen).toBe(false);
      expect(result.current.quickChat.position).toEqual({ x: 0, y: 0 });
    });
  });

  describe("streaming messages", () => {
    it("should set streaming message ID", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        result.current.setStreamingMessage("msg-123");
      });

      expect(result.current.streamingMessageId).toBe("msg-123");
    });

    it("should append to streaming message content", () => {
      const { result } = renderHook(() => useChatStore());

      const streamingMessage: ChatMessage = {
        id: "streaming-1",
        sessionId: "session-1",
        role: "assistant",
        content: "Hello",
        streaming: true,
        createdAt: "2024-01-01T00:00:00Z",
      };

      act(() => {
        useChatStore.setState({
          streamingMessageId: streamingMessage.id,
          messages: { "session-1": [streamingMessage] },
        });
      });

      act(() => {
        result.current.appendToStreamingMessage(" World");
      });

      expect(result.current.messages["session-1"][0].content).toBe("Hello World");
    });

    it("should not append when no streaming message", () => {
      const { result } = renderHook(() => useChatStore());

      act(() => {
        useChatStore.setState({
          streamingMessageId: null,
          messages: { "session-1": [mockMessage] },
        });
      });

      act(() => {
        result.current.appendToStreamingMessage(" World");
      });

      // Content should remain unchanged
      expect(result.current.messages["session-1"][0].content).toBe(mockMessage.content);
    });

    it("should finalize streaming message", () => {
      const { result } = renderHook(() => useChatStore());

      const streamingMessage: ChatMessage = {
        id: "streaming-1",
        sessionId: "session-1",
        role: "assistant",
        content: "Complete message",
        streaming: true,
        createdAt: "2024-01-01T00:00:00Z",
      };

      act(() => {
        useChatStore.setState({
          streamingMessageId: streamingMessage.id,
          messages: { "session-1": [streamingMessage] },
        });
      });

      act(() => {
        result.current.finalizeStreamingMessage();
      });

      expect(result.current.streamingMessageId).toBeNull();
      expect(result.current.messages["session-1"][0].streaming).toBe(false);
    });
  });
});
