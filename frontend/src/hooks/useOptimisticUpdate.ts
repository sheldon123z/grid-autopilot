/**
 * useOptimisticUpdate - 乐观更新 Hook
 *
 * 提供乐观更新模式支持，在等待服务器响应时立即更新 UI，
 * 如果请求失败则自动回滚到之前的状态。
 */

import { useCallback, useRef, useState } from "react";

// ============================================
// Types
// ============================================

export interface OptimisticState<T> {
  /** Current data (optimistic or confirmed) */
  data: T;
  /** Whether an optimistic update is pending */
  isPending: boolean;
  /** Error from the last failed update */
  error: Error | null;
  /** Whether the last update was rolled back */
  wasRolledBack: boolean;
}

export interface OptimisticUpdateOptions<T> {
  /** Called when update succeeds */
  onSuccess?: (result: T) => void;
  /** Called when update fails (before rollback) */
  onError?: (error: Error, previousData: T) => void;
  /** Called after rollback */
  onRollback?: (previousData: T) => void;
  /** Delay before showing rollback (to avoid flicker on fast errors) */
  rollbackDelay?: number;
}

export interface UseOptimisticUpdateResult<T> {
  /** Current state */
  state: OptimisticState<T>;
  /** Perform an optimistic update */
  optimisticUpdate: (
    optimisticData: T,
    asyncOperation: () => Promise<T>,
    options?: OptimisticUpdateOptions<T>
  ) => Promise<T | null>;
  /** Manually rollback to previous state */
  rollback: () => void;
  /** Clear error state */
  clearError: () => void;
  /** Reset to initial data */
  reset: (newData: T) => void;
}

// ============================================
// Hook Implementation
// ============================================

/**
 * Hook for optimistic UI updates with automatic rollback on failure
 *
 * @example
 * ```tsx
 * function MessageList() {
 *   const { state, optimisticUpdate } = useOptimisticUpdate(messages);
 *
 *   const sendMessage = async (content: string) => {
 *     const optimisticMessage = { id: tempId(), content, pending: true };
 *
 *     await optimisticUpdate(
 *       [...state.data, optimisticMessage],
 *       () => api.sendMessage(content),
 *       {
 *         onSuccess: (confirmedMessage) => {
 *           // Replace temp message with confirmed one
 *         },
 *         onRollback: () => {
 *           toast.error("Failed to send message");
 *         },
 *       }
 *     );
 *   };
 *
 *   return (
 *     <div>
 *       {state.data.map(msg => (
 *         <Message key={msg.id} {...msg} isPending={msg.pending} />
 *       ))}
 *       {state.wasRolledBack && <RetryButton />}
 *     </div>
 *   );
 * }
 * ```
 */
export function useOptimisticUpdate<T>(initialData: T): UseOptimisticUpdateResult<T> {
  const [state, setState] = useState<OptimisticState<T>>({
    data: initialData,
    isPending: false,
    error: null,
    wasRolledBack: false,
  });

  // Keep track of previous data for rollback
  const previousDataRef = useRef<T>(initialData);
  const pendingOperationRef = useRef<AbortController | null>(null);

  const optimisticUpdate = useCallback(
    async (
      optimisticData: T,
      asyncOperation: () => Promise<T>,
      options: OptimisticUpdateOptions<T> = {}
    ): Promise<T | null> => {
      const { onSuccess, onError, onRollback, rollbackDelay = 100 } = options;

      // Cancel any pending operation
      if (pendingOperationRef.current) {
        pendingOperationRef.current.abort();
      }

      // Create new abort controller
      const abortController = new AbortController();
      pendingOperationRef.current = abortController;

      // Store current data for potential rollback
      previousDataRef.current = state.data;

      // Apply optimistic update immediately
      setState({
        data: optimisticData,
        isPending: true,
        error: null,
        wasRolledBack: false,
      });

      try {
        // Execute the async operation
        const result = await asyncOperation();

        // Check if operation was aborted
        if (abortController.signal.aborted) {
          return null;
        }

        // Update with confirmed data
        setState({
          data: result,
          isPending: false,
          error: null,
          wasRolledBack: false,
        });

        onSuccess?.(result);
        return result;
      } catch (error) {
        // Check if operation was aborted
        if (abortController.signal.aborted) {
          return null;
        }

        const err = error instanceof Error ? error : new Error(String(error));

        // Notify error handler
        onError?.(err, previousDataRef.current);

        // Delay rollback slightly to avoid flicker on fast errors
        await new Promise((resolve) => setTimeout(resolve, rollbackDelay));

        // Check if operation was aborted during delay
        if (abortController.signal.aborted) {
          return null;
        }

        // Rollback to previous state
        setState({
          data: previousDataRef.current,
          isPending: false,
          error: err,
          wasRolledBack: true,
        });

        onRollback?.(previousDataRef.current);
        return null;
      } finally {
        if (pendingOperationRef.current === abortController) {
          pendingOperationRef.current = null;
        }
      }
    },
    [state.data]
  );

  const rollback = useCallback(() => {
    // Cancel any pending operation
    if (pendingOperationRef.current) {
      pendingOperationRef.current.abort();
      pendingOperationRef.current = null;
    }

    setState({
      data: previousDataRef.current,
      isPending: false,
      error: null,
      wasRolledBack: true,
    });
  }, []);

  const clearError = useCallback(() => {
    setState((prev) => ({
      ...prev,
      error: null,
      wasRolledBack: false,
    }));
  }, []);

  const reset = useCallback((newData: T) => {
    // Cancel any pending operation
    if (pendingOperationRef.current) {
      pendingOperationRef.current.abort();
      pendingOperationRef.current = null;
    }

    previousDataRef.current = newData;
    setState({
      data: newData,
      isPending: false,
      error: null,
      wasRolledBack: false,
    });
  }, []);

  return {
    state,
    optimisticUpdate,
    rollback,
    clearError,
    reset,
  };
}

// ============================================
// Batch Optimistic Update
// ============================================

export interface BatchOptimisticOptions<T, R> {
  /** Transform item to optimistic state */
  getOptimisticItem: (item: T) => T;
  /** Async operation for each item */
  operation: (item: T) => Promise<R>;
  /** Called when an item succeeds */
  onItemSuccess?: (item: T, result: R) => void;
  /** Called when an item fails */
  onItemError?: (item: T, error: Error) => void;
  /** Called when all operations complete */
  onComplete?: (results: { succeeded: R[]; failed: Array<{ item: T; error: Error }> }) => void;
}

/**
 * Hook for batch optimistic updates
 *
 * @example
 * ```tsx
 * const { executeBatch, state } = useBatchOptimisticUpdate(messages, setMessages);
 *
 * const deleteSelected = () => {
 *   executeBatch(selectedIds.map(id => messages.find(m => m.id === id)), {
 *     getOptimisticItem: (msg) => ({ ...msg, deleting: true }),
 *     operation: (msg) => api.deleteMessage(msg.id),
 *   });
 * };
 * ```
 */
export function useBatchOptimisticUpdate<T, R = T>(
  items: T[],
  setItems: (items: T[]) => void
) {
  const [state, setState] = useState<{
    isPending: boolean;
    pendingCount: number;
    completedCount: number;
    errors: Array<{ item: T; error: Error }>;
  }>({
    isPending: false,
    pendingCount: 0,
    completedCount: 0,
    errors: [],
  });

  const originalItemsRef = useRef<T[]>([]);

  const executeBatch = useCallback(
    async (
      batchItems: T[],
      options: BatchOptimisticOptions<T, R>
    ) => {
      const { getOptimisticItem, operation, onItemSuccess, onItemError, onComplete } = options;

      // Store original state
      originalItemsRef.current = [...items];

      // Apply optimistic updates
      const optimisticItems = items.map((item) => {
        const batchItem = batchItems.find((bi) => bi === item);
        return batchItem ? getOptimisticItem(item) : item;
      });
      setItems(optimisticItems);

      setState({
        isPending: true,
        pendingCount: batchItems.length,
        completedCount: 0,
        errors: [],
      });

      const succeeded: R[] = [];
      const failed: Array<{ item: T; error: Error }> = [];

      // Execute operations concurrently
      await Promise.all(
        batchItems.map(async (item) => {
          try {
            const result = await operation(item);
            succeeded.push(result);
            onItemSuccess?.(item, result);
            setState((prev) => ({
              ...prev,
              completedCount: prev.completedCount + 1,
            }));
          } catch (error) {
            const err = error instanceof Error ? error : new Error(String(error));
            failed.push({ item, error: err });
            onItemError?.(item, err);
            setState((prev) => ({
              ...prev,
              errors: [...prev.errors, { item, error: err }],
              completedCount: prev.completedCount + 1,
            }));
          }
        })
      );

      setState((prev) => ({ ...prev, isPending: false }));
      onComplete?.({ succeeded, failed });

      return { succeeded, failed };
    },
    [items, setItems]
  );

  const rollbackBatch = useCallback(() => {
    setItems(originalItemsRef.current);
    setState({
      isPending: false,
      pendingCount: 0,
      completedCount: 0,
      errors: [],
    });
  }, [setItems]);

  return {
    state,
    executeBatch,
    rollbackBatch,
  };
}

export default useOptimisticUpdate;
