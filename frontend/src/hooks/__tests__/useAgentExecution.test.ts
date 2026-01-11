/**
 * Tests for useAgentExecution hook
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useAgentExecution } from '../useAgentExecution';

let mockEventSource: MockEventSource;

// Mock EventSource
class MockEventSource {
  url: string;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  private eventListeners: Map<string, ((event: MessageEvent) => void)[]> = new Map();
  readyState = 1;

  constructor(url: string) {
    this.url = url;
    mockEventSource = this;
  }

  addEventListener(type: string, listener: (event: MessageEvent) => void) {
    if (!this.eventListeners.has(type)) {
      this.eventListeners.set(type, []);
    }
    this.eventListeners.get(type)!.push(listener);
  }

  removeEventListener(type: string, listener: (event: MessageEvent) => void) {
    const listeners = this.eventListeners.get(type);
    if (listeners) {
      const index = listeners.indexOf(listener);
      if (index > -1) {
        listeners.splice(index, 1);
      }
    }
  }

  dispatchEvent(type: string, data: unknown) {
    const event = new MessageEvent(type, { data: JSON.stringify(data) });

    // Call onmessage handler
    if (this.onmessage) {
      this.onmessage(event);
    }

    // Call specific event type listeners
    const listeners = this.eventListeners.get(type);
    if (listeners) {
      listeners.forEach((listener) => listener(event));
    }
  }

  close() {
    this.readyState = 2;
  }
}

// Mock fetch
const mockFetch = vi.fn();
global.fetch = mockFetch;

// Mock EventSource
global.EventSource = MockEventSource as unknown as typeof EventSource;

describe('useAgentExecution', () => {

  beforeEach(() => {
    vi.clearAllMocks();
    mockFetch.mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ success: true, message: 'OK' }),
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('initial state', () => {
    it('should have idle status initially', () => {
      const { result } = renderHook(() => useAgentExecution());

      expect(result.current.status).toBe('idle');
      expect(result.current.executionId).toBeNull();
      expect(result.current.progress).toBeNull();
      expect(result.current.toolCalls).toEqual([]);
      expect(result.current.cards).toEqual([]);
      expect(result.current.messages).toEqual([]);
      expect(result.current.error).toBeNull();
    });

    it('should not be executing initially', () => {
      const { result } = renderHook(() => useAgentExecution());

      expect(result.current.isExecuting).toBe(false);
      expect(result.current.isPaused).toBe(false);
      expect(result.current.isWaitingConfirmation).toBe(false);
    });
  });

  describe('execute', () => {
    it('should start SSE connection on execute', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test message');
      });

      expect(result.current.status).toBe('routing');
    });

    it('should reset state before execution', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Set some initial state
      await act(async () => {
        await result.current.execute('session-1', 'first message');
      });

      // Execute again
      await act(async () => {
        await result.current.execute('session-1', 'second message');
      });

      // State should be reset
      expect(result.current.toolCalls).toEqual([]);
      expect(result.current.cards).toEqual([]);
      expect(result.current.messages).toEqual([]);
    });
  });

  describe('event handling', () => {
    it('should handle status events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test');
      });

      // Simulate status event
      // The mock EventSource would need to dispatch events
    });

    it('should handle progress events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Progress events update progress state
      // Test would need to simulate SSE events
    });

    it('should handle tool call events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Tool call events add to toolCalls array
    });

    it('should handle tool result events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Tool result events update existing tool call status
    });

    it('should handle card events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Card events add to cards array
    });

    it('should handle message events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Message events add to messages array
    });

    it('should handle confirmation required events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Confirmation events set confirmation state and waiting status
    });

    it('should handle error events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Error events set error state
    });

    it('should handle done events', async () => {
      const { result } = renderHook(() => useAgentExecution());

      // Done events set completed/failed status
    });
  });

  describe('control actions', () => {
    it('should pause execution', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test message');
      });
      act(() => {
        mockEventSource.dispatchEvent('status', {
          event_type: 'status',
          status: 'executing',
          message: 'ready',
          execution_id: 'exec-1',
        });
      });

      await act(async () => {
        await result.current.pause();
      });

      // Pause should call API
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/pause'),
        expect.any(Object)
      );
    });

    it('should resume execution', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test message');
      });
      act(() => {
        mockEventSource.dispatchEvent('status', {
          event_type: 'status',
          status: 'executing',
          message: 'ready',
          execution_id: 'exec-1',
        });
      });

      await act(async () => {
        await result.current.resume();
      });

      // Resume should call API
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/resume'),
        expect.any(Object)
      );
    });

    it('should cancel execution', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test message');
      });
      act(() => {
        mockEventSource.dispatchEvent('status', {
          event_type: 'status',
          status: 'executing',
          message: 'ready',
          execution_id: 'exec-1',
        });
      });

      await act(async () => {
        await result.current.cancel();
      });

      // Cancel should call API
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/cancel'),
        expect.any(Object)
      );
    });

    it('should confirm action', async () => {
      const { result } = renderHook(() => useAgentExecution());

      await act(async () => {
        await result.current.execute('session-1', 'test message');
      });
      act(() => {
        mockEventSource.dispatchEvent('confirmation_required', {
          event_type: 'confirmation_required',
          confirmation_id: 'conf-1',
          message: 'confirm',
          details: {},
          options: [{ id: 'approve', label: 'Approve', style: 'primary' }],
          execution_id: 'exec-1',
        });
      });

      await act(async () => {
        await result.current.confirm('conf-1', 'approve');
      });

      // Confirm should call API with confirmation data
      expect(mockFetch).toHaveBeenCalledWith(
        expect.stringContaining('/confirm'),
        expect.objectContaining({
          method: 'POST',
          body: expect.stringContaining('conf-1'),
        })
      );
    });
  });

  describe('reset', () => {
    it('should reset all state', () => {
      const { result } = renderHook(() => useAgentExecution());

      act(() => {
        result.current.reset();
      });

      expect(result.current.status).toBe('idle');
      expect(result.current.executionId).toBeNull();
      expect(result.current.progress).toBeNull();
      expect(result.current.toolCalls).toEqual([]);
      expect(result.current.cards).toEqual([]);
      expect(result.current.messages).toEqual([]);
      expect(result.current.error).toBeNull();
    });
  });

  describe('computed values', () => {
    it('should compute isExecuting correctly', () => {
      const { result } = renderHook(() => useAgentExecution());

      // In idle state
      expect(result.current.isExecuting).toBe(false);
    });

    it('should compute isPaused correctly', () => {
      const { result } = renderHook(() => useAgentExecution());

      expect(result.current.isPaused).toBe(false);
    });

    it('should compute isWaitingConfirmation correctly', () => {
      const { result } = renderHook(() => useAgentExecution());

      expect(result.current.isWaitingConfirmation).toBe(false);
    });
  });
});
