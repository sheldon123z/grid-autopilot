// ============================================
// Streaming Service - SSE Streaming Handler
// ============================================

import { eventBus, EventTopics } from "../../../core/events";

// ============================================
// Types
// ============================================

export interface StreamingOptions {
  onChunk: (content: string) => void;
  onComplete: (metadata?: any) => void;
  onError: (error: Error) => void;
  signal?: AbortSignal;
}

export interface ChatStreamingOptions extends StreamingOptions {
  messages: Array<{ role: string; content: string }>;
  model?: string;
  provider?: string;
  temperature?: number;
  maxTokens?: number;
}

// ============================================
// Streaming Service
// ============================================

export class StreamingService {
  private activeStreams: Map<string, AbortController> = new Map();

  /**
   * Stream chat completions from LLM
   */
  async streamChat(options: ChatStreamingOptions): Promise<void> {
    const {
      messages,
      model,
      provider,
      temperature,
      maxTokens,
      onChunk,
      onComplete,
      onError,
      signal,
    } = options;

    const streamId = `stream-${Date.now()}`;
    const controller = signal ? new AbortController() : new AbortController();
    this.activeStreams.set(streamId, controller);

    // Publish streaming started event
    eventBus.publish(EventTopics.CHAT_STREAMING_STARTED, { streamId });

    try {
      const response = await fetch("/api/isdp/llm/v1/chat/completions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages,
          model,
          provider,
          temperature,
          max_tokens: maxTokens,
          stream: true,
        }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        throw new Error(`Streaming failed: ${response.statusText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let usage: any;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value);
        const lines = text.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data || data === "[DONE]") {
            if (data === "[DONE]") {
              // Publish streaming completed event
              eventBus.publish(EventTopics.CHAT_STREAMING_COMPLETED, {
                streamId,
                usage,
              });
              onComplete(usage);
              return;
            }
            continue;
          }

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              throw new Error(parsed.error);
            }

            // Capture usage info if present
            if (parsed.usage) {
              usage = {
                promptTokens: parsed.usage.prompt_tokens ?? parsed.usage.promptTokens ?? 0,
                completionTokens: parsed.usage.completion_tokens ?? parsed.usage.completionTokens ?? 0,
                totalTokens: parsed.usage.total_tokens ?? parsed.usage.totalTokens ?? 0,
              };
            }

            const content = parsed.choices?.[0]?.delta?.content;
            if (content) {
              // Publish chunk event
              eventBus.publish(EventTopics.CHAT_STREAMING_CHUNK, {
                streamId,
                content,
              });
              onChunk(content);
            }
          } catch (parseError) {
            // Skip malformed JSON
            console.warn("[StreamingService] Failed to parse chunk:", parseError);
          }
        }
      }

      onComplete(usage);
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        console.log("[StreamingService] Stream aborted");
      } else {
        console.error("[StreamingService] Stream error:", error);
        eventBus.publish(EventTopics.CHAT_STREAMING_FAILED, {
          streamId,
          error: error instanceof Error ? error : new Error(String(error)),
        });
        onError(error instanceof Error ? error : new Error(String(error)));
      }
    } finally {
      this.activeStreams.delete(streamId);
    }
  }

  /**
   * Stream session messages
   */
  async streamSessionMessage(
    sessionId: string,
    content: string,
    options: StreamingOptions
  ): Promise<void> {
    const { onChunk, onComplete, onError, signal } = options;

    const streamId = `session-stream-${Date.now()}`;
    const controller = new AbortController();
    this.activeStreams.set(streamId, controller);

    eventBus.publish(EventTopics.CHAT_STREAMING_STARTED, { streamId, sessionId });

    try {
      const response = await fetch(`/api/v1/chat/sessions/${sessionId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, stream: true }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        throw new Error("Failed to send message");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value);
        const lines = text.split("\n");

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (!data || data === "[DONE]") continue;

          try {
            const parsed = JSON.parse(data);
            if (parsed.error) {
              throw new Error(parsed.error);
            }
            if (parsed.content) {
              eventBus.publish(EventTopics.CHAT_STREAMING_CHUNK, {
                streamId,
                content: parsed.content,
              });
              onChunk(parsed.content);
            }
            if (parsed.message) {
              eventBus.publish(EventTopics.CHAT_STREAMING_COMPLETED, {
                streamId,
                message: parsed.message,
              });
              onComplete(parsed.message);
              return;
            }
          } catch {
            // Skip malformed JSON
          }
        }
      }
    } catch (error) {
      if (error instanceof Error && error.name !== "AbortError") {
        console.error("[StreamingService] Session stream error:", error);
        eventBus.publish(EventTopics.CHAT_STREAMING_FAILED, { streamId, error });
        onError(error);
      }
    } finally {
      this.activeStreams.delete(streamId);
    }
  }

  /**
   * Cancel a streaming request
   */
  cancelStream(streamId: string): void {
    const controller = this.activeStreams.get(streamId);
    if (controller) {
      controller.abort();
      this.activeStreams.delete(streamId);
      console.log(`[StreamingService] Cancelled stream: ${streamId}`);
    }
  }

  /**
   * Cancel all active streams
   */
  cancelAllStreams(): void {
    console.log(`[StreamingService] Cancelling ${this.activeStreams.size} active streams`);
    this.activeStreams.forEach((controller) => controller.abort());
    this.activeStreams.clear();
  }

  /**
   * Get number of active streams
   */
  getActiveStreamCount(): number {
    return this.activeStreams.size;
  }
}

// Export singleton instance
export const streamingService = new StreamingService();
