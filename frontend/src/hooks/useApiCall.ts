/**
 * useApiCall Hook
 *
 * Generic hook for API calls with loading, error handling, and abort support.
 * Provides consistent patterns for data fetching across the application.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { httpClient } from '../core/http';
import { ApiError, isRetryableError } from '../core/http/types';

// ============================================
// Types
// ============================================

export interface UseApiCallOptions<TData, TParams extends unknown[] = []> {
  /** API function to call */
  apiFn: (...params: TParams) => Promise<TData>;

  /** Initial loading state (default: false) */
  initialLoading?: boolean;

  /** Callback on success */
  onSuccess?: (data: TData) => void;

  /** Callback on error */
  onError?: (error: ApiError | Error) => void;

  /** Callback when request starts */
  onStart?: () => void;

  /** Callback when request completes (success or error) */
  onComplete?: () => void;

  /** Auto retry on error (default: false) */
  retry?: boolean;

  /** Number of retry attempts (default: 3) */
  retryAttempts?: number;

  /** Delay between retries in ms (default: 1000) */
  retryDelay?: number;
}

export interface UseApiCallState<TData> {
  /** Response data */
  data: TData | null;

  /** Loading state */
  loading: boolean;

  /** Error object */
  error: ApiError | Error | null;

  /** Whether the request was successful */
  success: boolean;

  /** Whether the request was called at least once */
  called: boolean;
}

export interface UseApiCallActions<TData, TParams extends unknown[]> {
  /** Execute the API call */
  execute: (...params: TParams) => Promise<TData | null>;

  /** Reset state to initial values */
  reset: () => void;

  /** Abort ongoing request */
  abort: () => void;
}

export interface UseApiCallReturn<TData, TParams extends unknown[]>
  extends UseApiCallState<TData>,
    UseApiCallActions<TData, TParams> {}

// ============================================
// Hook Implementation
// ============================================

export function useApiCall<TData, TParams extends unknown[] = []>(
  options: UseApiCallOptions<TData, TParams>
): UseApiCallReturn<TData, TParams> {
  const {
    apiFn,
    initialLoading = false,
    onSuccess,
    onError,
    onStart,
    onComplete,
    retry = false,
    retryAttempts = 3,
    retryDelay = 1000,
  } = options;

  // State
  const [data, setData] = useState<TData | null>(null);
  const [loading, setLoading] = useState(initialLoading);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [success, setSuccess] = useState(false);
  const [called, setCalled] = useState(false);

  // Refs
  const abortControllerRef = useRef<AbortController | null>(null);
  const retryCountRef = useRef(0);

  // Cleanup function
  const cleanup = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  // Execute API call with retry logic
  const execute = useCallback(
    async (...params: TParams): Promise<TData | null> => {
      // Abort any pending request
      cleanup();

      // Reset state
      setLoading(true);
      setError(null);
      setSuccess(false);
      setCalled(true);
      retryCountRef.current = 0;

      // Create new abort controller
      abortControllerRef.current = new AbortController();

      // Call onStart callback
      onStart?.();

      const attemptRequest = async (): Promise<TData | null> => {
        try {
          const result = await apiFn(...params);

          // Check if request was aborted
          if (abortControllerRef.current?.signal.aborted) {
            return null;
          }

          setData(result);
          setSuccess(true);
          setLoading(false);
          onSuccess?.(result);
          onComplete?.();

          return result;
        } catch (err) {
          // Check if request was aborted
          if (abortControllerRef.current?.signal.aborted) {
            return null;
          }

          const apiError = err instanceof ApiError ? err : new Error(String(err));

          // Check if we should retry
          if (
            retry &&
            retryCountRef.current < retryAttempts &&
            (apiError instanceof ApiError ? isRetryableError(apiError) : false)
          ) {
            retryCountRef.current++;

            // Wait before retrying with exponential backoff
            const delay = retryDelay * Math.pow(2, retryCountRef.current - 1);
            await new Promise((resolve) => setTimeout(resolve, delay));

            // Retry the request
            return attemptRequest();
          }

          // No more retries or error is not retryable
          setError(apiError);
          setSuccess(false);
          setLoading(false);
          onError?.(apiError);
          onComplete?.();

          return null;
        }
      };

      return attemptRequest();
    },
    [apiFn, cleanup, onStart, onSuccess, onError, onComplete, retry, retryAttempts, retryDelay]
  );

  // Reset state
  const reset = useCallback(() => {
    cleanup();
    setData(null);
    setLoading(false);
    setError(null);
    setSuccess(false);
    setCalled(false);
    retryCountRef.current = 0;
  }, [cleanup]);

  // Abort ongoing request
  const abort = useCallback(() => {
    cleanup();
    setLoading(false);
  }, [cleanup]);

  return {
    // State
    data,
    loading,
    error,
    success,
    called,
    // Actions
    execute,
    reset,
    abort,
  };
}

// ============================================
// Specialized Hooks
// ============================================

/**
 * Hook for GET requests with automatic execution
 */
export function useApiGet<TData>(
  apiFn: () => Promise<TData>,
  options?: Omit<UseApiCallOptions<TData, []>, 'apiFn'> & {
    enabled?: boolean;
  }
): UseApiCallReturn<TData, []> {
  const { enabled = true, ...restOptions } = options || {};

  const result = useApiCall({
    apiFn,
    ...restOptions,
  });

  // Auto-execute on mount if enabled
  useEffect(() => {
    if (enabled && !result.called) {
      result.execute();
    }
  }, [enabled]); // eslint-disable-line react-hooks/exhaustive-deps

  return result;
}

/**
 * Hook for POST/PUT/PATCH/DELETE mutations
 */
export function useApiMutation<TData, TParams extends unknown[] = []>(
  apiFn: (...params: TParams) => Promise<TData>,
  options?: Omit<UseApiCallOptions<TData, TParams>, 'apiFn'>
): UseApiCallReturn<TData, TParams> {
  return useApiCall({
    apiFn,
    ...options,
  });
}

export default useApiCall;
