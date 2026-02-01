/**
 * Chat API Service
 *
 * Provides a comprehensive API client for managing chat sessions and messages
 * in the Grid AutoPilot AI conversation system.
 *
 * @module services/chatApi
 *
 * @example
 * ```typescript
 * import { chatApi } from '@/services/chatApi';
 *
 * // Create a new chat session
 * const session = await chatApi.createSession({
 *   userId: 'user-123',
 *   title: 'New Conversation',
 *   context: { task: { id: 'task-456', name: 'Analysis Task' } }
 * });
 *
 * // Send a message with streaming response
 * await chatApi.sendMessage(
 *   session.id,
 *   'Hello, AI!',
 *   (chunk) => console.log('Received:', chunk),
 *   () => console.log('Complete'),
 *   (error) => console.error('Error:', error)
 * );
 * ```
 */

import type {
  CapabilitiesResponse,
  ChatMessage,
  ChatSession,
  MessageListResponse,
  SessionListResponse,
} from "../types/chat";

/**
 * Base URL for all chat API endpoints
 * @constant
 */
const API_BASE = "/api/v1/chat";

/**
 * Base URL for LLM API endpoints
 * @constant
 */
const LLM_API_BASE = "/api/v1/llm";

/**
 * Request payload for creating a new chat session
 * @interface
 */
interface CreateSessionRequest {
  /** Unique user identifier */
  userId: string;
  /** Optional session title (defaults to "新对话") */
  title?: string;
  /** Optional contextual metadata (task, fault, selection) */
  context?: ChatSession["contextData"];
}

/**
 * Request payload for updating an existing chat session
 * @interface
 */
interface UpdateSessionRequest {
  /** New session title */
  title?: string;
  /** Updated contextual metadata */
  context?: ChatSession["contextData"];
}

/**
 * Maps backend session response to frontend ChatSession type
 *
 * Converts snake_case API fields to camelCase frontend fields
 *
 * @param session - Raw session data from API
 * @returns Normalized ChatSession object
 * @internal
 */
const mapSession = (session: any): ChatSession => ({
  id: session.id,
  userId: session.user_id,
  title: session.title,
  contextData: session.context_data || {},
  messageCount: session.message_count ?? 0,
  createdAt: session.created_at,
  updatedAt: session.updated_at,
});

/**
 * Maps backend message response to frontend ChatMessage type
 *
 * Converts snake_case API fields to camelCase frontend fields
 *
 * @param message - Raw message data from API
 * @returns Normalized ChatMessage object
 * @internal
 */
const mapMessage = (message: any): ChatMessage => ({
  id: message.id,
  sessionId: message.session_id,
  role: message.role,
  content: message.content,
  tokensUsed: message.tokens_used ?? undefined,
  latencyMs: message.latency_ms ?? undefined,
  createdAt: message.created_at,
});

/**
 * Chat API Client
 *
 * Comprehensive client for managing chat sessions, messages, and streaming responses.
 * All methods throw errors on failure - wrap in try/catch for error handling.
 *
 * @namespace
 */
export const chatApi = {
  /**
   * Create a new chat session
   *
   * Creates a new conversation session with optional title and context metadata.
   * The session can store contextual information like active tasks, faults, or
   * selected text for contextual AI interactions.
   *
   * @param data - Session creation parameters
   * @returns Newly created ChatSession object
   * @throws {Error} If session creation fails
   *
   * @example
   * ```typescript
   * const session = await chatApi.createSession({
   *   userId: 'user-123',
   *   title: 'Fault Analysis',
   *   context: {
   *     fault: {
   *       id: 'fault-456',
   *       type: 'transformer',
   *       location: 'Station A',
   *       severity: 'high'
   *     }
   *   }
   * });
   * ```
   */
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

  /**
   * List chat sessions for a user
   *
   * Retrieves a paginated list of chat sessions ordered by most recent first.
   * Returns session metadata including title, message count, and timestamps.
   *
   * @param userId - User identifier
   * @param page - Page number (1-indexed, default: 1)
   * @param pageSize - Number of sessions per page (default: 20)
   * @returns Paginated list of sessions with total count
   * @throws {Error} If fetching sessions fails
   *
   * @example
   * ```typescript
   * const { sessions, total } = await chatApi.listSessions('user-123', 1, 50);
   * console.log(`Showing ${sessions.length} of ${total} sessions`);
   * ```
   */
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

  /**
   * Update an existing chat session
   *
   * Updates session title and/or context metadata. Commonly used to rename
   * sessions or update contextual information as conversation evolves.
   *
   * @param sessionId - Session identifier
   * @param data - Fields to update (title and/or context)
   * @returns Updated ChatSession object
   * @throws {Error} If session not found or update fails
   *
   * @example
   * ```typescript
   * const updated = await chatApi.updateSession('session-123', {
   *   title: 'Transformer Fault Analysis - Resolved',
   *   context: { ...existingContext, resolution: 'completed' }
   * });
   * ```
   */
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

  /**
   * Delete a chat session
   *
   * Permanently deletes a session and all associated messages.
   * This operation cannot be undone.
   *
   * @param sessionId - Session identifier
   * @throws {Error} If session not found or deletion fails
   *
   * @example
   * ```typescript
   * await chatApi.deleteSession('session-123');
   * ```
   */
  deleteSession: async (sessionId: string): Promise<void> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("Failed to delete session");
  },

  /**
   * Get messages from a chat session
   *
   * Retrieves messages from a session, ordered chronologically (oldest first).
   * Messages include content, role (user/assistant/system), token usage, and latency.
   * Supports cursor-based pagination using the `beforeId` parameter.
   *
   * @param sessionId - Session identifier
   * @param limit - Maximum number of messages to retrieve (default: 50)
   * @param beforeId - Optional cursor: load messages older than this message ID
   * @returns Message list with pagination metadata
   * @throws {Error} If session not found or fetching fails
   *
   * @example
   * ```typescript
   * // Initial load
   * const { messages, total, hasMore } = await chatApi.getMessages('session-123', 50);
   *
   * // Load older messages (pagination)
   * if (hasMore) {
   *   const oldestId = messages[0].id;
   *   const olderMessages = await chatApi.getMessages('session-123', 50, oldestId);
   * }
   * ```
   */
  getMessages: async (sessionId: string, limit = 50, beforeId?: string): Promise<MessageListResponse> => {
    let url = `${API_BASE}/sessions/${sessionId}/messages?limit=${limit}`;
    if (beforeId) {
      url += `&before=${encodeURIComponent(beforeId)}`;
    }
    const res = await fetch(url);
    if (!res.ok) throw new Error("Failed to get messages");
    const json = await res.json();
    return {
      messages: json.messages.map(mapMessage),
      total: json.total,
      hasMore: json.has_more,
    };
  },

  /**
   * Send a message and stream the AI response
   *
   * Sends a user message to the chat session and streams back the AI assistant's
   * response in real-time using Server-Sent Events (SSE). Supports contextual
   * information for more relevant AI responses.
   *
   * The streaming format follows the SSE protocol:
   * - Lines starting with "data: " contain JSON payloads
   * - "data: [DONE]" signals completion
   * - Error payloads contain an "error" field
   *
   * @param sessionId - Session identifier
   * @param content - User message content
   * @param onChunk - Callback invoked for each content chunk received
   * @param onComplete - Callback invoked when streaming completes successfully
   * @param onError - Callback invoked on any error (network, parsing, API error)
   * @param context - Optional contextual metadata for this message
   *
   * @example
   * ```typescript
   * await chatApi.sendMessage(
   *   'session-123',
   *   'Analyze the recent power outage',
   *   (chunk) => {
   *     // Update UI with streaming content
   *     setStreamingText(prev => prev + chunk);
   *   },
   *   () => {
   *     // Finalize message display
   *     setIsStreaming(false);
   *   },
   *   (error) => {
   *     // Handle errors
   *     showErrorToast(error.message);
   *   },
   *   {
   *     fault: { id: 'fault-789', type: 'outage' }
   *   }
   * );
   * ```
   */
  sendMessage: async (
    sessionId: string,
    content: string,
    onChunk: (chunk: string) => void,
    onComplete: () => void,
    onError: (error: Error) => void,
    context?: ChatSession["contextData"],
    fileIds?: string[],
    signal?: AbortSignal
  ): Promise<void> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        content,
        stream: true,
        context,
        file_ids: fileIds,
      }),
      signal,
    });

    if (!res.ok || !res.body) {
      onError(new Error("Failed to stream message"));
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let lineBuffer = ""; // Buffer for incomplete lines from network chunking

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // Append new data to buffer and split into lines
        lineBuffer += decoder.decode(value, { stream: true });
        const lines = lineBuffer.split("\n");
        // Keep the last potentially incomplete line in buffer
        lineBuffer = lines.pop() || "";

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
      // Don't report abort errors as they are intentional cancellations
      if (error instanceof Error && error.name === "AbortError") {
        return;
      }
      onError(error as Error);
    }
  },

  /**
   * Get capabilities of the currently configured LLM model
   *
   * Returns information about what the current model supports:
   * - vision: Can the model understand images?
   * - streaming: Does the model support streaming responses?
   * - function_calling: Can the model call functions/tools?
   * - json_mode: Can the model output structured JSON?
   * - max_context_length: Maximum context window size
   *
   * @returns Model capabilities response
   * @throws {Error} If fetching capabilities fails
   *
   * @example
   * ```typescript
   * const { provider, model, capabilities } = await chatApi.getModelCapabilities();
   * if (capabilities.vision) {
   *   // Enable image upload button
   * }
   * ```
   */
  getModelCapabilities: async (): Promise<CapabilitiesResponse> => {
    const res = await fetch(`${LLM_API_BASE}/capabilities`);
    if (!res.ok) throw new Error("Failed to get model capabilities");
    return res.json();
  },

  // ============================================
  // Ollama Management
  // ============================================

  /**
   * Ollama service and model status
   * @interface
   */

  /**
   * Get current Ollama service status without starting anything
   *
   * @returns Current Ollama status including service state, model availability
   *
   * @example
   * ```typescript
   * const status = await chatApi.getOllamaStatus();
   * if (status.service_status === 'stopped') {
   *   // Show "Start Ollama" button
   * }
   * ```
   */
  getOllamaStatus: async (): Promise<OllamaStatus> => {
    const res = await fetch(`${LLM_API_BASE}/ollama/ensure-status`);
    if (!res.ok) {
      throw new Error("Failed to get Ollama status");
    }
    return res.json();
  },

  /**
   * Ensure Ollama is ready with the specified model
   *
   * This will:
   * 1. Start Ollama service if not running
   * 2. Pull the model if not available
   * 3. Wait until everything is ready
   *
   * @param model - Optional specific model to ensure (uses default if not specified)
   * @returns Final Ollama status when ready
   * @throws {Error} If Ollama cannot be started or model cannot be pulled
   *
   * @example
   * ```typescript
   * try {
   *   const status = await chatApi.ensureOllamaReady('gpt-oss');
   *   if (status.service_status === 'running' && status.model_status === 'ready') {
   *     // Safe to send messages
   *   }
   * } catch (error) {
   *   // Show error to user
   * }
   * ```
   */
  ensureOllamaReady: async (model?: string): Promise<OllamaStatus> => {
    const res = await fetch(`${LLM_API_BASE}/ollama/ensure-ready`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model }),
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(error.detail || "Failed to ensure Ollama is ready");
    }
    return res.json();
  },

  /**
   * Check if Ollama is ready to accept chat requests
   *
   * Quick check that returns true if service is running and model is available.
   * Does NOT start the service or pull models.
   *
   * @returns true if ready, false otherwise
   */
  isOllamaReady: async (): Promise<boolean> => {
    try {
      const status = await chatApi.getOllamaStatus();
      return (
        status.service_status === "running" && status.model_status === "ready"
      );
    } catch {
      return false;
    }
  },
};

/**
 * Ollama service status response
 */
export interface OllamaStatus {
  /** Service status: running, stopped, starting, error, not_installed */
  service_status: "running" | "stopped" | "starting" | "error" | "not_installed";
  /** Model status: ready, pulling, not_found, error */
  model_status: "ready" | "pulling" | "not_found" | "error";
  /** Currently configured model */
  current_model: string | null;
  /** List of installed models */
  installed_models: string[];
  /** List of currently running/loaded models */
  running_models: string[];
  /** Human-readable status message */
  message: string | null;
  /** Model pull progress (0.0 to 1.0) when pulling */
  progress: number | null;
}
