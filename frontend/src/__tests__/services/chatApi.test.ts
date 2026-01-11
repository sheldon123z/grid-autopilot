import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { chatApi } from "../../services/chatApi";
import type { ChatMessage, ChatSession } from "../../types/chat";

const mockSessionResponse = {
  id: "session-1",
  user_id: "user-1",
  title: "Test Session",
  context_data: { task: { id: "task-1", name: "Test Task", status: "pending" } },
  message_count: 5,
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-01-01T12:00:00Z",
};

const mockMessageResponse = {
  id: "msg-1",
  session_id: "session-1",
  role: "user",
  content: "Hello",
  tokens_used: 10,
  latency_ms: 150,
  created_at: "2024-01-01T00:00:00Z",
};

describe("chatApi", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("createSession", () => {
    it("should create a new session", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => mockSessionResponse,
      } as Response);

      const result = await chatApi.createSession({
        userId: "user-1",
        title: "Test Session",
        context: { task: { id: "task-1", name: "Test Task", status: "pending" } },
      });

      expect(fetch).toHaveBeenCalledWith("/api/v1/chat/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: "user-1",
          title: "Test Session",
          context: { task: { id: "task-1", name: "Test Task", status: "pending" } },
        }),
      });

      expect(result).toEqual({
        id: "session-1",
        userId: "user-1",
        title: "Test Session",
        contextData: { task: { id: "task-1", name: "Test Task", status: "pending" } },
        messageCount: 5,
        createdAt: "2024-01-01T00:00:00Z",
        updatedAt: "2024-01-01T12:00:00Z",
      });
    });

    it("should throw error when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
        status: 500,
      } as Response);

      await expect(
        chatApi.createSession({ userId: "user-1" })
      ).rejects.toThrow("Failed to create session");
    });

    it("should handle missing context_data", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ ...mockSessionResponse, context_data: null }),
      } as Response);

      const result = await chatApi.createSession({ userId: "user-1" });

      expect(result.contextData).toEqual({});
    });

    it("should handle missing message_count", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => {
          const { message_count, ...rest } = mockSessionResponse;
          return rest;
        },
      } as Response);

      const result = await chatApi.createSession({ userId: "user-1" });

      expect(result.messageCount).toBe(0);
    });
  });

  describe("listSessions", () => {
    it("should list sessions with pagination", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          sessions: [mockSessionResponse],
          total: 1,
          page: 1,
          page_size: 20,
        }),
      } as Response);

      const result = await chatApi.listSessions("user-1", 1, 20);

      expect(fetch).toHaveBeenCalledWith(
        "/api/v1/chat/sessions?user_id=user-1&page=1&page_size=20"
      );

      expect(result.sessions).toHaveLength(1);
      expect(result.total).toBe(1);
      expect(result.page).toBe(1);
      expect(result.pageSize).toBe(20);
    });

    it("should use default pagination values", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          sessions: [],
          total: 0,
          page: 1,
          page_size: 20,
        }),
      } as Response);

      await chatApi.listSessions("user-1");

      expect(fetch).toHaveBeenCalledWith(
        "/api/v1/chat/sessions?user_id=user-1&page=1&page_size=20"
      );
    });

    it("should throw error when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
      } as Response);

      await expect(chatApi.listSessions("user-1")).rejects.toThrow(
        "Failed to list sessions"
      );
    });

    it("should properly map all sessions", async () => {
      const session2 = { ...mockSessionResponse, id: "session-2" };
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          sessions: [mockSessionResponse, session2],
          total: 2,
          page: 1,
          page_size: 20,
        }),
      } as Response);

      const result = await chatApi.listSessions("user-1");

      expect(result.sessions).toHaveLength(2);
      expect(result.sessions[0].id).toBe("session-1");
      expect(result.sessions[1].id).toBe("session-2");
    });
  });

  describe("updateSession", () => {
    it("should update session title", async () => {
      const updatedResponse = { ...mockSessionResponse, title: "Updated Title" };
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => updatedResponse,
      } as Response);

      const result = await chatApi.updateSession("session-1", {
        title: "Updated Title",
      });

      expect(fetch).toHaveBeenCalledWith("/api/v1/chat/sessions/session-1", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "Updated Title", context: undefined }),
      });

      expect(result.title).toBe("Updated Title");
    });

    it("should update session context", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => mockSessionResponse,
      } as Response);

      await chatApi.updateSession("session-1", {
        context: { task: { id: "task-2", name: "New Task", status: "active" } },
      });

      expect(fetch).toHaveBeenCalledWith("/api/v1/chat/sessions/session-1", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: undefined,
          context: { task: { id: "task-2", name: "New Task", status: "active" } },
        }),
      });
    });

    it("should throw error when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
      } as Response);

      await expect(
        chatApi.updateSession("session-1", { title: "New" })
      ).rejects.toThrow("Failed to update session");
    });
  });

  describe("deleteSession", () => {
    it("should delete session", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
      } as Response);

      await chatApi.deleteSession("session-1");

      expect(fetch).toHaveBeenCalledWith("/api/v1/chat/sessions/session-1", {
        method: "DELETE",
      });
    });

    it("should throw error when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
      } as Response);

      await expect(chatApi.deleteSession("session-1")).rejects.toThrow(
        "Failed to delete session"
      );
    });
  });

  describe("getMessages", () => {
    it("should get messages for session", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          messages: [mockMessageResponse],
          total: 1,
          has_more: false,
        }),
      } as Response);

      const result = await chatApi.getMessages("session-1", 100);

      expect(fetch).toHaveBeenCalledWith(
        "/api/v1/chat/sessions/session-1/messages?limit=100"
      );

      expect(result.messages).toHaveLength(1);
      expect(result.messages[0]).toEqual({
        id: "msg-1",
        sessionId: "session-1",
        role: "user",
        content: "Hello",
        tokensUsed: 10,
        latencyMs: 150,
        createdAt: "2024-01-01T00:00:00Z",
      });
      expect(result.total).toBe(1);
      expect(result.hasMore).toBe(false);
    });

    it("should use default limit", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          messages: [],
          total: 0,
          has_more: false,
        }),
      } as Response);

      await chatApi.getMessages("session-1");

      expect(fetch).toHaveBeenCalledWith(
        "/api/v1/chat/sessions/session-1/messages?limit=50"
      );
    });

    it("should handle missing optional fields in messages", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          messages: [
            {
              id: "msg-1",
              session_id: "session-1",
              role: "user",
              content: "Hello",
              created_at: "2024-01-01T00:00:00Z",
            },
          ],
          total: 1,
          has_more: false,
        }),
      } as Response);

      const result = await chatApi.getMessages("session-1");

      expect(result.messages[0].tokensUsed).toBeUndefined();
      expect(result.messages[0].latencyMs).toBeUndefined();
    });

    it("should throw error when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
      } as Response);

      await expect(chatApi.getMessages("session-1")).rejects.toThrow(
        "Failed to get messages"
      );
    });
  });

  describe("sendMessage", () => {
    it("should send message and stream response", async () => {
      const chunks = [
        'data: {"content":"Hello"}\n',
        'data: {"content":" World"}\n',
        "data: [DONE]\n",
      ];

      const mockReader = {
        read: vi
          .fn()
          .mockResolvedValueOnce({
            done: false,
            value: new TextEncoder().encode(chunks[0]),
          })
          .mockResolvedValueOnce({
            done: false,
            value: new TextEncoder().encode(chunks[1]),
          })
          .mockResolvedValueOnce({
            done: false,
            value: new TextEncoder().encode(chunks[2]),
          })
          .mockResolvedValueOnce({ done: true }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onChunk = vi.fn();
      const onComplete = vi.fn();
      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        onChunk,
        onComplete,
        onError
      );

      expect(fetch).toHaveBeenCalledWith(
        "/api/v1/chat/sessions/session-1/messages",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content: "Hello", stream: true, context: undefined }),
        }
      );

      expect(onChunk).toHaveBeenCalledWith("Hello");
      expect(onChunk).toHaveBeenCalledWith(" World");
      expect(onComplete).toHaveBeenCalled();
      expect(onError).not.toHaveBeenCalled();
    });

    it("should include context in request", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => ({
            read: vi.fn().mockResolvedValueOnce({ done: true }),
          }),
        },
      } as unknown as Response);

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        vi.fn(),
        { task: { id: "task-1", name: "Test", status: "active" } }
      );

      expect(fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          body: JSON.stringify({
            content: "Hello",
            stream: true,
            context: { task: { id: "task-1", name: "Test", status: "active" } },
          }),
        })
      );
    });

    it("should call onError when request fails", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: false,
      } as Response);

      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        onError
      );

      expect(onError).toHaveBeenCalledWith(
        expect.objectContaining({ message: "Failed to stream message" })
      );
    });

    it("should call onError when no response body", async () => {
      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: null,
      } as Response);

      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        onError
      );

      expect(onError).toHaveBeenCalled();
    });

    it("should handle error in stream", async () => {
      const mockReader = {
        read: vi.fn().mockResolvedValueOnce({
          done: false,
          value: new TextEncoder().encode('data: {"error":"Test error"}\n'),
        }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        onError
      );

      expect(onError).toHaveBeenCalledWith(
        expect.objectContaining({ message: "Test error" })
      );
    });

    it("should handle JSON parse error in stream", async () => {
      const mockReader = {
        read: vi.fn().mockResolvedValueOnce({
          done: false,
          value: new TextEncoder().encode("data: invalid json\n"),
        }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        onError
      );

      expect(onError).toHaveBeenCalled();
    });

    it("should call onComplete when stream ends naturally", async () => {
      const mockReader = {
        read: vi.fn().mockResolvedValueOnce({ done: true }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onComplete = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        onComplete,
        vi.fn()
      );

      expect(onComplete).toHaveBeenCalled();
    });

    it("should handle reader error", async () => {
      const mockReader = {
        read: vi.fn().mockRejectedValueOnce(new Error("Read error")),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onError = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        vi.fn(),
        vi.fn(),
        onError
      );

      expect(onError).toHaveBeenCalledWith(
        expect.objectContaining({ message: "Read error" })
      );
    });

    it("should skip empty data lines", async () => {
      const mockReader = {
        read: vi
          .fn()
          .mockResolvedValueOnce({
            done: false,
            value: new TextEncoder().encode("data: \ndata: [DONE]\n"),
          })
          .mockResolvedValueOnce({ done: true }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onChunk = vi.fn();
      const onComplete = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        onChunk,
        onComplete,
        vi.fn()
      );

      expect(onChunk).not.toHaveBeenCalled();
      expect(onComplete).toHaveBeenCalled();
    });

    it("should skip non-data lines", async () => {
      const mockReader = {
        read: vi
          .fn()
          .mockResolvedValueOnce({
            done: false,
            value: new TextEncoder().encode(
              'event: message\nid: 1\ndata: {"content":"Hello"}\ndata: [DONE]\n'
            ),
          })
          .mockResolvedValueOnce({ done: true }),
      };

      vi.mocked(fetch).mockResolvedValueOnce({
        ok: true,
        body: {
          getReader: () => mockReader,
        },
      } as unknown as Response);

      const onChunk = vi.fn();

      await chatApi.sendMessage(
        "session-1",
        "Hello",
        onChunk,
        vi.fn(),
        vi.fn()
      );

      expect(onChunk).toHaveBeenCalledWith("Hello");
      expect(onChunk).toHaveBeenCalledTimes(1);
    });
  });
});
