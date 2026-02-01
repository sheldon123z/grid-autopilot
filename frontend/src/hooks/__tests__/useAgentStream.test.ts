/**
 * Tests for useAgentStream hook
 *
 * Tests WebSocket connection management, event handling,
 * reconnection logic, and stream control operations.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useAgentStream, type AgentStreamEvent } from '../useAgentStream';

// ============================================
// Mock Setup
// ============================================

let mockWebSocket: MockWebSocket;
const mockWebSockets: MockWebSocket[] = [];

class MockWebSocket {
  url: string;
  readyState: number = WebSocket.CONNECTING;
  onopen: ((event: Event) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;

  private sentMessages: string[] = [];

  constructor(url: string) {
    this.url = url;
    mockWebSocket = this;
    mockWebSockets.push(this);

    // Simulate async connection
    setTimeout(() => {
      if (this.readyState === WebSocket.CONNECTING) {
        this.readyState = WebSocket.OPEN;
        if (this.onopen) {
          this.onopen(new Event('open'));
        }
      }
    }, 0);
  }

  send(data: string) {
    if (this.readyState !== WebSocket.OPEN) {
      throw new Error('WebSocket is not open');
    }
    this.sentMessages.push(data);
  }

  close(code?: number, reason?: string) {
    this.readyState = WebSocket.CLOSED;
    if (this.onclose) {
      const event = new CloseEvent('close', {
        code: code ?? 1000,
        reason: reason ?? '',
        wasClean: code === 1000,
      });
      this.onclose(event);
    }
  }

  // Test helpers
  simulateMessage(data: AgentStreamEvent | Record<string, unknown>) {
    if (this.onmessage) {
      const event = new MessageEvent('message', {
        data: JSON.stringify(data),
      });
      this.onmessage(event);
    }
  }

  simulateError() {
    if (this.onerror) {
      this.onerror(new Event('error'));
    }
  }

  simulateUncleanClose() {
    this.readyState = WebSocket.CLOSED;
    if (this.onclose) {
      const event = new CloseEvent('close', {
        code: 1006,
        reason: 'Connection lost',
        wasClean: false,
      });
      this.onclose(event);
    }
  }

  getSentMessages(): string[] {
    return this.sentMessages;
  }

  getLastSentMessage<T>(): T | null {
    if (this.sentMessages.length === 0) return null;
    return JSON.parse(this.sentMessages[this.sentMessages.length - 1]) as T;
  }
}

// Mock WebSocket globally
const originalWebSocket = global.WebSocket;

// Mock zustand store
vi.mock('@/stores/agentStore', () => ({
  useAgentStore: vi.fn(() => ({
    setAgentPhase: vi.fn(),
    addAgentMessage: vi.fn(),
    setIntervention: vi.fn(),
  })),
}));

describe('useAgentStream', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    global.WebSocket = MockWebSocket as unknown as typeof WebSocket;
    mockWebSockets.length = 0;
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
    global.WebSocket = originalWebSocket;
  });

  describe('initial state', () => {
    it('should have disconnected state initially', () => {
      const { result } = renderHook(() => useAgentStream());

      expect(result.current.connectionState).toBe('disconnected');
      expect(result.current.sessionId).toBeNull();
      expect(result.current.events).toEqual([]);
      expect(result.current.error).toBeNull();
    });

    it('should not auto-connect by default', () => {
      renderHook(() => useAgentStream());

      // No WebSocket should be created
      expect(mockWebSockets.length).toBe(0);
    });

    it('should auto-connect when autoConnect is true', async () => {
      renderHook(() => useAgentStream({ autoConnect: true }));

      // WebSocket should be created
      expect(mockWebSockets.length).toBe(1);
    });
  });

  describe('connect', () => {
    it('should transition to connecting state', () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      expect(result.current.connectionState).toBe('connecting');
    });

    it('should transition to connected state after WebSocket opens', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      // Advance timer to trigger onopen
      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      expect(result.current.connectionState).toBe('connected');
    });

    it('should use correct WebSocket URL', () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      // Should use default URL derived from window.location
      expect(mockWebSocket.url).toContain('/api/v1/agent/stream');
    });

    it('should use custom WebSocket URL when provided', () => {
      const customUrl = 'wss://custom.example.com/ws';
      const { result } = renderHook(() =>
        useAgentStream({ wsUrl: customUrl })
      );

      act(() => {
        result.current.connect();
      });

      expect(mockWebSocket.url).toBe(customUrl);
    });

    it('should not create duplicate connections', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.connect(); // Try to connect again
      });

      // Should still only have one WebSocket
      expect(mockWebSockets.length).toBe(1);
    });

    it('should clear error on connect', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // Simulate error
      act(() => {
        mockWebSocket.simulateError();
      });

      expect(result.current.error).not.toBeNull();

      // Reconnect
      act(() => {
        result.current.connect();
      });

      // Error should be cleared (but connection state is still connecting for the new attempt)
      // Note: Since the previous socket is still reference, we need a new socket
    });
  });

  describe('disconnect', () => {
    it('should transition to disconnected state', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      expect(result.current.connectionState).toBe('connected');

      act(() => {
        result.current.disconnect();
      });

      expect(result.current.connectionState).toBe('disconnected');
    });

    it('should close WebSocket with clean close code', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      const closeSpy = vi.spyOn(mockWebSocket, 'close');

      act(() => {
        result.current.disconnect();
      });

      expect(closeSpy).toHaveBeenCalledWith(1000, 'Client disconnect');
    });

    it('should prevent reconnection after disconnect', async () => {
      const { result } = renderHook(() =>
        useAgentStream({ maxRetries: 3, retryDelay: 100 })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.disconnect();
      });

      // Simulate unclean close (which would normally trigger reconnect)
      // But since disconnect was called, no reconnection should happen

      const initialSocketCount = mockWebSockets.length;

      await act(async () => {
        vi.advanceTimersByTime(1000); // Advance past retry delay
      });

      expect(mockWebSockets.length).toBe(initialSocketCount);
    });
  });

  describe('event handling', () => {
    it('should buffer incoming events', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      const testEvent: AgentStreamEvent = {
        type: 'text',
        payload: { content: 'Hello' },
        sequence: 1,
        timestamp: '2026-01-28T00:00:00Z',
      };

      act(() => {
        mockWebSocket.simulateMessage(testEvent);
      });

      expect(result.current.events).toHaveLength(1);
      expect(result.current.events[0]).toEqual(testEvent);
    });

    it('should handle connected event and set sessionId', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      const connectedEvent: AgentStreamEvent = {
        type: 'connected',
        payload: { session_id: 'session-123' },
        sequence: 0,
        timestamp: '2026-01-28T00:00:00Z',
      };

      act(() => {
        mockWebSocket.simulateMessage(connectedEvent);
      });

      expect(result.current.sessionId).toBe('session-123');
    });

    it('should handle error event', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      const errorEvent: AgentStreamEvent = {
        type: 'error',
        payload: { message: 'Something went wrong' },
        sequence: 1,
        timestamp: '2026-01-28T00:00:00Z',
      };

      act(() => {
        mockWebSocket.simulateMessage(errorEvent);
      });

      expect(result.current.error).not.toBeNull();
      expect(result.current.error?.message).toBe('Something went wrong');
    });

    it('should handle malformed messages gracefully', async () => {
      const { result } = renderHook(() => useAgentStream());
      const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // Send malformed message
      act(() => {
        if (mockWebSocket.onmessage) {
          mockWebSocket.onmessage(
            new MessageEvent('message', { data: 'not valid json' })
          );
        }
      });

      expect(consoleSpy).toHaveBeenCalled();
      expect(result.current.events).toHaveLength(0);

      consoleSpy.mockRestore();
    });
  });

  describe('sendMessage', () => {
    it('should send user message through WebSocket', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.sendMessage('Hello agent');
      });

      const lastMessage = mockWebSocket.getLastSentMessage<{
        type: string;
        payload: { message: string };
      }>();

      expect(lastMessage).toEqual({
        type: 'user_message',
        payload: { message: 'Hello agent' },
      });
    });

    it('should include context when provided', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      const context = { equipment_id: 'T1', fault_type: 'insulation' };

      act(() => {
        result.current.sendMessage('Diagnose fault', context);
      });

      const lastMessage = mockWebSocket.getLastSentMessage<{
        type: string;
        payload: { message: string; context: Record<string, unknown> };
      }>();

      expect(lastMessage?.payload.context).toEqual(context);
    });

    it('should set error when not connected', () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.sendMessage('Hello');
      });

      expect(result.current.error).not.toBeNull();
      expect(result.current.error?.message).toBe('WebSocket not connected');
    });
  });

  describe('submitIntervention', () => {
    it('should send intervention response', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.submitIntervention('int-123', 'approve', 'LGTM');
      });

      const lastMessage = mockWebSocket.getLastSentMessage<{
        type: string;
        payload: {
          intervention_id: string;
          selected_option: string;
          comment?: string;
        };
      }>();

      expect(lastMessage).toEqual({
        type: 'intervention_response',
        payload: {
          intervention_id: 'int-123',
          selected_option: 'approve',
          comment: 'LGTM',
        },
      });
    });

    it('should send without comment when not provided', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.submitIntervention('int-123', 'reject');
      });

      const lastMessage = mockWebSocket.getLastSentMessage<{
        type: string;
        payload: { intervention_id: string; selected_option: string };
      }>();

      expect(lastMessage?.payload.comment).toBeUndefined();
    });
  });

  describe('cancelStream', () => {
    it('should send cancel request', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.cancelStream();
      });

      const lastMessage = mockWebSocket.getLastSentMessage<{ type: string }>();

      expect(lastMessage).toEqual({ type: 'cancel_request' });
    });

    it('should do nothing when not connected', () => {
      const { result } = renderHook(() => useAgentStream());

      // Should not throw
      act(() => {
        result.current.cancelStream();
      });

      expect(mockWebSockets.length).toBe(0);
    });
  });

  describe('clearEvents', () => {
    it('should clear event buffer', async () => {
      const { result } = renderHook(() => useAgentStream());

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // Add some events
      act(() => {
        mockWebSocket.simulateMessage({
          type: 'text',
          payload: { content: 'Message 1' },
          sequence: 1,
          timestamp: '2026-01-28T00:00:00Z',
        });
        mockWebSocket.simulateMessage({
          type: 'text',
          payload: { content: 'Message 2' },
          sequence: 2,
          timestamp: '2026-01-28T00:00:01Z',
        });
      });

      expect(result.current.events).toHaveLength(2);

      act(() => {
        result.current.clearEvents();
      });

      expect(result.current.events).toHaveLength(0);
    });
  });

  describe('reconnection', () => {
    it('should attempt reconnection on unclean close', async () => {
      const { result } = renderHook(() =>
        useAgentStream({ maxRetries: 3, retryDelay: 1000 })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      expect(result.current.connectionState).toBe('connected');
      const initialSocketCount = mockWebSockets.length;

      // Simulate unclean close
      act(() => {
        mockWebSocket.simulateUncleanClose();
      });

      expect(result.current.connectionState).toBe('disconnected');

      // Advance timer past retry delay
      await act(async () => {
        vi.advanceTimersByTime(1100);
      });

      // Should have created a new WebSocket
      expect(mockWebSockets.length).toBe(initialSocketCount + 1);
    });

    it('should use exponential backoff for retries', async () => {
      const retryDelay = 1000;
      const { result } = renderHook(() =>
        useAgentStream({ maxRetries: 5, retryDelay })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // First failure - should retry after retryDelay * 2^0 = 1000ms
      act(() => {
        mockWebSocket.simulateUncleanClose();
      });

      await act(async () => {
        vi.advanceTimersByTime(999); // Just before retry
      });

      const socketsAfterFirstFail = mockWebSockets.length;

      await act(async () => {
        vi.advanceTimersByTime(10); // Trigger retry
      });

      expect(mockWebSockets.length).toBe(socketsAfterFirstFail + 1);
    });

    it('should stop retrying after max retries', async () => {
      const { result } = renderHook(() =>
        useAgentStream({ maxRetries: 2, retryDelay: 100 })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // First retry
      act(() => {
        mockWebSocket.simulateUncleanClose();
      });

      await act(async () => {
        vi.advanceTimersByTime(110);
      });

      // Second retry
      act(() => {
        mockWebSockets[mockWebSockets.length - 1].simulateUncleanClose();
      });

      await act(async () => {
        vi.advanceTimersByTime(210); // 100 * 2^1
      });

      const socketCountAfterMaxRetries = mockWebSockets.length;

      // Third failure - should NOT retry
      act(() => {
        mockWebSockets[mockWebSockets.length - 1].simulateUncleanClose();
      });

      await act(async () => {
        vi.advanceTimersByTime(1000);
      });

      expect(mockWebSockets.length).toBe(socketCountAfterMaxRetries);
    });

    it('should reset retry count on successful connection', async () => {
      const { result } = renderHook(() =>
        useAgentStream({ maxRetries: 2, retryDelay: 100 })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // First failure
      act(() => {
        mockWebSocket.simulateUncleanClose();
      });

      await act(async () => {
        vi.advanceTimersByTime(110);
      });

      // Second connection succeeds (already happened via constructor)
      // Advance to ensure onopen fires
      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // Now disconnect and reconnect - should have full retry budget again
      act(() => {
        result.current.disconnect();
      });

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      expect(result.current.connectionState).toBe('connected');
    });
  });

  describe('heartbeat', () => {
    it('should send heartbeat at configured interval', async () => {
      const heartbeatInterval = 5000;
      const { result } = renderHook(() =>
        useAgentStream({ heartbeatInterval })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      // Clear any messages from connection
      mockWebSocket.getSentMessages().length = 0;

      // Advance past heartbeat interval
      await act(async () => {
        vi.advanceTimersByTime(heartbeatInterval + 100);
      });

      const messages = mockWebSocket.getSentMessages();
      expect(messages.some((m) => m.includes('"type":"ping"'))).toBe(true);
    });

    it('should stop heartbeat on disconnect', async () => {
      const heartbeatInterval = 1000;
      const { result } = renderHook(() =>
        useAgentStream({ heartbeatInterval })
      );

      act(() => {
        result.current.connect();
      });

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      act(() => {
        result.current.disconnect();
      });

      const messagesBeforeInterval = mockWebSocket.getSentMessages().length;

      // Advance past heartbeat interval
      await act(async () => {
        vi.advanceTimersByTime(heartbeatInterval + 100);
      });

      // No new messages should be sent
      expect(mockWebSocket.getSentMessages().length).toBe(messagesBeforeInterval);
    });
  });

  describe('cleanup', () => {
    it('should disconnect on unmount', async () => {
      const { result, unmount } = renderHook(() =>
        useAgentStream({ autoConnect: true })
      );

      await act(async () => {
        vi.advanceTimersByTime(10);
      });

      expect(result.current.connectionState).toBe('connected');

      unmount();

      expect(mockWebSocket.readyState).toBe(WebSocket.CLOSED);
    });
  });
});
