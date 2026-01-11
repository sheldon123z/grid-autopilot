import type {
  ChatMessage,
  ChatSession,
  MessageListResponse,
  SessionListResponse,
} from "../types/chat";

const API_BASE = "/api/v1/chat";

interface CreateSessionRequest {
  userId: string;
  title?: string;
  context?: ChatSession["contextData"];
}

interface UpdateSessionRequest {
  title?: string;
  context?: ChatSession["contextData"];
}

const mapSession = (session: any): ChatSession => ({
  id: session.id,
  userId: session.user_id,
  title: session.title,
  contextData: session.context_data || {},
  messageCount: session.message_count ?? 0,
  createdAt: session.created_at,
  updatedAt: session.updated_at,
});

const mapMessage = (message: any): ChatMessage => ({
  id: message.id,
  sessionId: message.session_id,
  role: message.role,
  content: message.content,
  tokensUsed: message.tokens_used ?? undefined,
  latencyMs: message.latency_ms ?? undefined,
  createdAt: message.created_at,
});

export const chatApi = {
  createSession: async (data: CreateSessionRequest): Promise<ChatSession> => {
    const res = await fetch(`${API_BASE}/sessions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: data.userId,
        title: data.title,
        context: data.context,
      }),
    });
    if (!res.ok) throw new Error("Failed to create session");
    const json = await res.json();
    return mapSession(json);
  },

  listSessions: async (
    userId: string,
    page = 1,
    pageSize = 20
  ): Promise<SessionListResponse> => {
    const res = await fetch(
      `${API_BASE}/sessions?user_id=${encodeURIComponent(userId)}&page=${page}&page_size=${pageSize}`
    );
    if (!res.ok) throw new Error("Failed to list sessions");
    const json = await res.json();
    return {
      sessions: json.sessions.map(mapSession),
      total: json.total,
      page: json.page,
      pageSize: json.page_size,
    };
  },

  updateSession: async (
    sessionId: string,
    data: UpdateSessionRequest
  ): Promise<ChatSession> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: data.title,
        context: data.context,
      }),
    });
    if (!res.ok) throw new Error("Failed to update session");
    const json = await res.json();
    return mapSession(json);
  },

  deleteSession: async (sessionId: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete session");
  },

  getMessages: async (sessionId: string, limit = 50): Promise<MessageListResponse> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages?limit=${limit}`);
    if (!res.ok) throw new Error("Failed to get messages");
    const json = await res.json();
    return {
      messages: json.messages.map(mapMessage),
      total: json.total,
      hasMore: json.has_more,
    };
  },

  sendMessage: async (
    sessionId: string,
    content: string,
    onChunk: (chunk: string) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
    context?: ChatSession["contextData"]
  ): Promise<void> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, stream: true, context }),
    });

    if (!res.ok || !res.body) {
      onError(new Error("Failed to stream message"));
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value);
        const lines = text.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data) continue;

          if (data === "[DONE]") {
            onComplete();
            return;
          }

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              onError(new Error(parsed.error));
              return;
            }
            if (parsed.content) {
              onChunk(parsed.content);
            }
          } catch (error) {
            onError(error as Error);
            return;
          }
        }
      }
      onComplete();
    } catch (error) {
      onError(error as Error);
    }
  },
};
