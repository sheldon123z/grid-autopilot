/**
 * useLoadingState Hook
 *
 * Unified loading state management for tracking multiple async operations.
 * Supports scoped loading states, progress tracking, and cancellation.
 */

import { useState, useCallback, useRef } from 'react';

// ============================================
// Types
// ============================================

export interface LoadingItem {
  /** Unique identifier for the loading operation */
  id: string;

  /** Human-readable label */
  label?: string;

  /** Progress percentage (0-100) */
  progress?: number;

  /** Timestamp when loading started */
  startedAt: number;

  /** Cancellation function */
  cancel?: () => void;
}

export interface UseLoadingStateOptions {
  /** Initial loading state (default: false) */
  initialLoading?: boolean;

  /** Maximum concurrent operations before showing aggregated state */
  maxConcurrent?: number;

  /** Enable progress tracking (default: false) */
  enableProgress?: boolean;

  /** Enable timing tracking (default: true) */
  enableTiming?: boolean;
}

export interface UseLoadingStateReturn {
  /** Global loading state */
  loading: boolean;

  /** Number of active loading operations */
  loadingCount: number;

  /** Array of active loading items */
  loadingItems: LoadingItem[];

  /** Overall progress (0-100), null if progress tracking is disabled */
  overallProgress: number | null;

  /** Average loading duration in ms */
  averageDuration: number | null;

  /** Start a new loading operation */
  startLoading: (id: string, options?: { label?: string; cancel?: () => void }) => void;

  /** Update progress for a loading operation */
  updateProgress: (id: string, progress: number) => void;

  /** Stop a loading operation */
  stopLoading: (id: string) => void;

  /** Cancel a loading operation */
  cancelLoading: (id: string) => void;

  /** Cancel all loading operations */
  cancelAll: () => void;

  /** Reset all loading state */
  reset: () => void;

  /** Check if a specific operation is loading */
  isLoading: (id: string) => boolean;

  /** Get loading item by id */
  getLoadingItem: (id: string) => LoadingItem | undefined;
}

// ============================================
// Hook Implementation
// ============================================

export function useLoadingState(
  options: UseLoadingStateOptions = {}
): UseLoadingStateReturn {
  const {
    initialLoading = false,
    maxConcurrent = 10,
    enableProgress = false,
    enableTiming = true,
  } = options;

  // State
  const [loadingItems, setLoadingItems] = useState<LoadingItem[]>(
    initialLoading ? [{ id: 'initial', startedAt: Date.now() }] : []
  );

  // Refs for timing tracking
  const durationHistoryRef = useRef<number[]>([]);

  // Computed state
  const loading = loadingItems.length > 0;
  const loadingCount = loadingItems.length;

  const overallProgress = enableProgress
    ? loadingItems.length > 0
      ? Math.round(
          loadingItems.reduce((sum, item) => sum + (item.progress || 0), 0) /
            loadingItems.length
        )
      : null
    : null;

  const averageDuration =
    enableTiming && durationHistoryRef.current.length > 0
      ? Math.round(
          durationHistoryRef.current.reduce((sum, d) => sum + d, 0) /
            durationHistoryRef.current.length
        )
      : null;

  // Start loading
  const startLoading = useCallback(
    (id: string, opts?: { label?: string; cancel?: () => void }) => {
      setLoadingItems((prev) => {
        // Check if already loading
        if (prev.some((item) => item.id === id)) {
          return prev;
        }

        // Check max concurrent limit
        if (prev.length >= maxConcurrent) {
          console.warn(
            `Maximum concurrent loading operations (${maxConcurrent}) reached. Consider increasing maxConcurrent or reviewing your loading logic.`
          );
        }

        return [
          ...prev,
          {
            id,
            label: opts?.label,
            progress: enableProgress ? 0 : undefined,
            startedAt: Date.now(),
            cancel: opts?.cancel,
          },
        ];
      });
    },
    [maxConcurrent, enableProgress]
  );

  // Update progress
  const updateProgress = useCallback((id: string, progress: number) => {
    setLoadingItems((prev) =>
      prev.map((item) =>
        item.id === id
          ? { ...item, progress: Math.max(0, Math.min(100, progress)) }
          : item
      )
    );
  }, []);

  // Stop loading
  const stopLoading = useCallback(
    (id: string) => {
      setLoadingItems((prev) => {
        const item = prev.find((i) => i.id === id);
        if (item && enableTiming) {
          const duration = Date.now() - item.startedAt;
          durationHistoryRef.current.push(duration);

          // Keep only last 20 durations for average calculation
          if (durationHistoryRef.current.length > 20) {
            durationHistoryRef.current.shift();
          }
        }

        return prev.filter((item) => item.id !== id);
      });
    },
    [enableTiming]
  );

  // Cancel loading
  const cancelLoading = useCallback((id: string) => {
    setLoadingItems((prev) => {
      const item = prev.find((i) => i.id === id);
      if (item?.cancel) {
        item.cancel();
      }
      return prev.filter((item) => item.id !== id);
    });
  }, []);

  // Cancel all
  const cancelAll = useCallback(() => {
    setLoadingItems((prev) => {
      prev.forEach((item) => {
        if (item.cancel) {
          item.cancel();
        }
      });
      return [];
    });
  }, []);

  // Reset
  const reset = useCallback(() => {
    setLoadingItems([]);
    durationHistoryRef.current = [];
  }, []);

  // Check if loading
  const isLoading = useCallback(
    (id: string) => {
      return loadingItems.some((item) => item.id === id);
    },
    [loadingItems]
  );

  // Get loading item
  const getLoadingItem = useCallback(
    (id: string) => {
      return loadingItems.find((item) => item.id === id);
    },
    [loadingItems]
  );

  return {
    loading,
    loadingCount,
    loadingItems,
    overallProgress,
    averageDuration,
    startLoading,
    updateProgress,
    stopLoading,
    cancelLoading,
    cancelAll,
    reset,
    isLoading,
    getLoadingItem,
  };
}

// ============================================
// Specialized Hooks
// ============================================

/**
 * Simple boolean loading state hook
 * Use when you don't need progress tracking or multiple operations
 */
export function useSimpleLoading(initialLoading = false) {
  const [loading, setLoading] = useState(initialLoading);

  const startLoading = useCallback(() => setLoading(true), []);
  const stopLoading = useCallback(() => setLoading(false), []);
  const toggleLoading = useCallback(() => setLoading((prev) => !prev), []);

  return {
    loading,
    startLoading,
    stopLoading,
    toggleLoading,
  };
}

/**
 * Hook for tracking loading with timeout
 * Automatically stops loading after timeout
 */
export function useLoadingWithTimeout(
  timeout: number,
  options?: UseLoadingStateOptions
) {
  const loadingState = useLoadingState(options);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const startLoadingWithTimeout = useCallback(
    (id: string, opts?: { label?: string; cancel?: () => void }) => {
      loadingState.startLoading(id, opts);

      // Clear existing timeout
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }

      // Set new timeout
      timeoutRef.current = setTimeout(() => {
        loadingState.stopLoading(id);
        console.warn(`Loading operation "${id}" timed out after ${timeout}ms`);
      }, timeout);
    },
    [loadingState, timeout]
  );

  const stopLoadingWithTimeout = useCallback(
    (id: string) => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
        timeoutRef.current = null;
      }
      loadingState.stopLoading(id);
    },
    [loadingState]
  );

  return {
    ...loadingState,
    startLoading: startLoadingWithTimeout,
    stopLoading: stopLoadingWithTimeout,
  };
}

export default useLoadingState;
