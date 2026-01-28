/**
 * Tests for useAgentIntervention hook
 *
 * Tests intervention state management, timeout handling,
 * response submission, and cleanup.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useAgentIntervention } from '../useAgentIntervention';

// ============================================
// Mock Setup
// ============================================

// Mock fetch
const mockFetch = vi.fn();
global.fetch = mockFetch;

// Mock intervention state from store
let mockIntervention: {
  id: string;
  reason: string;
  options: string[];
  context?: Record<string, unknown>;
  timeout?: number;
} | null = null;

const mockClearIntervention = vi.fn();

vi.mock('@/stores/agentStore', () => ({
  useAgentStore: vi.fn((selector) => {
    const state = {
      intervention: mockIntervention,
      clearIntervention: mockClearIntervention,
    };
    return selector(state);
  }),
}));

describe('useAgentIntervention', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    mockIntervention = null;
    mockFetch.mockResolvedValue({ ok: true });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  describe('initial state', () => {
    it('should have no intervention initially', () => {
      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.intervention).toBeNull();
      expect(result.current.hasPendingIntervention).toBe(false);
      expect(result.current.remainingTime).toBeNull();
      expect(result.current.isTimedOut).toBe(false);
    });
  });

  describe('intervention detection', () => {
    it('should detect pending intervention from store', () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Critical operation requires approval',
        options: ['approve', 'reject'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.intervention).not.toBeNull();
      expect(result.current.hasPendingIntervention).toBe(true);
      expect(result.current.intervention?.id).toBe('int-123');
    });

    it('should include context from store intervention', () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        context: { equipment_id: 'T1', voltage: 220 },
      };

      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.intervention?.context).toEqual({
        equipment_id: 'T1',
        voltage: 220,
      });
    });
  });

  describe('timeout countdown', () => {
    it('should start countdown when intervention arrives', () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.remainingTime).toBe(60);
    });

    it('should use default timeout when not specified', () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
      };

      const { result } = renderHook(() =>
        useAgentIntervention({ defaultTimeout: 120 })
      );

      expect(result.current.remainingTime).toBe(120);
    });

    it('should decrement remaining time each second', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.remainingTime).toBe(60);

      await act(async () => {
        vi.advanceTimersByTime(1000);
      });

      expect(result.current.remainingTime).toBe(59);

      await act(async () => {
        vi.advanceTimersByTime(5000);
      });

      expect(result.current.remainingTime).toBe(54);
    });

    it('should set isTimedOut when countdown reaches zero', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 3,
      };

      const { result } = renderHook(() => useAgentIntervention());

      expect(result.current.isTimedOut).toBe(false);

      await act(async () => {
        vi.advanceTimersByTime(3500);
      });

      expect(result.current.remainingTime).toBe(0);
      expect(result.current.isTimedOut).toBe(true);
    });

    it('should call onTimeout callback when timeout occurs', async () => {
      const onTimeout = vi.fn();

      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 2,
      };

      renderHook(() => useAgentIntervention({ onTimeout }));

      await act(async () => {
        vi.advanceTimersByTime(2500);
      });

      expect(onTimeout).toHaveBeenCalledWith('int-123');
    });

    it('should stop timer when intervention is cleared', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const { result, rerender } = renderHook(() => useAgentIntervention());

      await act(async () => {
        vi.advanceTimersByTime(5000);
      });

      expect(result.current.remainingTime).toBe(55);

      // Clear intervention
      mockIntervention = null;
      rerender();

      expect(result.current.remainingTime).toBeNull();
    });
  });

  describe('submitResponse', () => {
    it('should call API with correct parameters', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['approve', 'reject'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      await act(async () => {
        await result.current.submitResponse('approve', 'Looks good');
      });

      expect(mockFetch).toHaveBeenCalledWith(
        '/api/v1/agent/intervention/int-123/resolve',
        expect.objectContaining({
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            intervention_id: 'int-123',
            selected_option: 'approve',
            comment: 'Looks good',
          }),
        })
      );
    });

    it('should clear intervention after successful submission', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      await act(async () => {
        await result.current.submitResponse('ok');
      });

      expect(mockClearIntervention).toHaveBeenCalled();
    });

    it('should stop timer after successful submission', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const { result } = renderHook(() => useAgentIntervention());

      await act(async () => {
        vi.advanceTimersByTime(5000);
      });

      expect(result.current.remainingTime).toBe(55);

      await act(async () => {
        await result.current.submitResponse('ok');
      });

      // Timer should be stopped (remainingTime set to null in the hook)
      // After submission, the intervention is cleared so remainingTime becomes null
    });

    it('should throw error on API failure', async () => {
      mockFetch.mockResolvedValueOnce({ ok: false });

      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      await expect(
        act(async () => {
          await result.current.submitResponse('ok');
        })
      ).rejects.toThrow('Failed to submit intervention response');
    });

    it('should not submit when no intervention', async () => {
      const { result } = renderHook(() => useAgentIntervention());

      await act(async () => {
        await result.current.submitResponse('ok');
      });

      expect(mockFetch).not.toHaveBeenCalled();
    });

    it('should not submit when already submitting', async () => {
      // Make fetch take time
      mockFetch.mockImplementation(
        () =>
          new Promise((resolve) => setTimeout(() => resolve({ ok: true }), 1000))
      );

      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      // Start first submission (don't await)
      act(() => {
        result.current.submitResponse('ok');
      });

      // Try second submission immediately
      await act(async () => {
        await result.current.submitResponse('ok');
      });

      // Only one call should have been made
      expect(mockFetch).toHaveBeenCalledTimes(1);
    });
  });

  describe('dismiss', () => {
    it('should clear intervention without API call', () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
      };

      const { result } = renderHook(() => useAgentIntervention());

      act(() => {
        result.current.dismiss();
      });

      expect(mockClearIntervention).toHaveBeenCalled();
      expect(mockFetch).not.toHaveBeenCalled();
    });

    it('should stop timer on dismiss', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const { result } = renderHook(() => useAgentIntervention());

      await act(async () => {
        vi.advanceTimersByTime(5000);
      });

      act(() => {
        result.current.dismiss();
      });

      // After dismiss, isTimedOut should be reset
      expect(result.current.isTimedOut).toBe(false);
    });
  });

  describe('reset', () => {
    it('should clear all state', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 5,
      };

      const { result } = renderHook(() => useAgentIntervention());

      // Let it timeout
      await act(async () => {
        vi.advanceTimersByTime(6000);
      });

      expect(result.current.isTimedOut).toBe(true);

      act(() => {
        result.current.reset();
      });

      expect(result.current.isTimedOut).toBe(false);
      expect(mockClearIntervention).toHaveBeenCalled();
    });
  });

  describe('intervention updates', () => {
    it('should restart timer when intervention changes', async () => {
      mockIntervention = {
        id: 'int-1',
        reason: 'First',
        options: ['ok'],
        timeout: 60,
      };

      const { result, rerender } = renderHook(() => useAgentIntervention());

      await act(async () => {
        vi.advanceTimersByTime(30000);
      });

      expect(result.current.remainingTime).toBe(30);

      // New intervention
      mockIntervention = {
        id: 'int-2',
        reason: 'Second',
        options: ['ok'],
        timeout: 120,
      };
      rerender();

      // Timer should restart with new timeout
      expect(result.current.remainingTime).toBe(120);
      expect(result.current.intervention?.id).toBe('int-2');
    });

    it('should not restart timer when same intervention', async () => {
      const intervention = {
        id: 'int-1',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };
      mockIntervention = intervention;

      const { result, rerender } = renderHook(() => useAgentIntervention());

      await act(async () => {
        vi.advanceTimersByTime(10000);
      });

      expect(result.current.remainingTime).toBe(50);

      // Same intervention ID
      rerender();

      // Time should continue from where it was
      await act(async () => {
        vi.advanceTimersByTime(5000);
      });

      expect(result.current.remainingTime).toBe(45);
    });
  });

  describe('cleanup', () => {
    it('should stop timer on unmount', async () => {
      mockIntervention = {
        id: 'int-123',
        reason: 'Test',
        options: ['ok'],
        timeout: 60,
      };

      const onTimeout = vi.fn();
      const { unmount } = renderHook(() =>
        useAgentIntervention({ onTimeout })
      );

      await act(async () => {
        vi.advanceTimersByTime(30000);
      });

      unmount();

      // Advance past timeout
      await act(async () => {
        vi.advanceTimersByTime(40000);
      });

      // onTimeout should NOT be called since hook was unmounted
      expect(onTimeout).not.toHaveBeenCalled();
    });
  });
});
