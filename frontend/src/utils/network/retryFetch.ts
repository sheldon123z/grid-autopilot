/**
 * retryFetch - HTTP 请求重试封装
 *
 * 提供指数退避重试、超时控制、请求取消等功能。
 */

// ============================================
// Types
// ============================================

export interface RetryOptions {
  /** Maximum number of retries (default: 3) */
  maxRetries?: number;
  /** Initial delay in ms (default: 1000) */
  initialDelay?: number;
  /** Maximum delay in ms (default: 30000) */
  maxDelay?: number;
  /** Exponential factor (default: 2) */
  factor?: number;
  /** Add jitter to prevent thundering herd (default: true) */
  jitter?: boolean;
  /** Request timeout in ms (default: 30000) */
  timeout?: number;
  /** HTTP status codes to retry on (default: [408, 429, 500, 502, 503, 504]) */
  retryOnStatus?: number[];
  /** Whether to retry on network errors (default: true) */
  retryOnNetworkError?: boolean;
  /** Callback for each retry attempt */
  onRetry?: (attempt: number, error: Error, delay: number) => void;
}

export interface RetryFetchResult<T> {
  data: T;
  response: Response;
  attempts: number;
}

export class RetryError extends Error {
  constructor(
    message: string,
    public readonly attempts: number,
    public readonly lastError: Error,
    public readonly response?: Response
  ) {
    super(message);
    this.name = "RetryError";
  }
}

// ============================================
// Constants
// ============================================

const DEFAULT_OPTIONS: Required<Omit<RetryOptions, "onRetry">> = {
  maxRetries: 3,
  initialDelay: 1000,
  maxDelay: 30000,
  factor: 2,
  jitter: true,
  timeout: 30000,
  retryOnStatus: [408, 429, 500, 502, 503, 504],
  retryOnNetworkError: true,
};

// ============================================
// Helpers
// ============================================

/**
 * Calculate delay with exponential backoff and optional jitter
 */
function calculateDelay(
  attempt: number,
  initialDelay: number,
  maxDelay: number,
  factor: number,
  jitter: boolean
): number {
  // Exponential backoff: initialDelay * factor^attempt
  let delay = Math.min(initialDelay * Math.pow(factor, attempt), maxDelay);

  // Add jitter (0-50% of delay)
  if (jitter) {
    delay = delay * (1 + Math.random() * 0.5);
  }

  return Math.floor(delay);
}

/**
 * Check if error is a network error
 */
function isNetworkError(error: unknown): boolean {
  if (error instanceof TypeError) {
    // Fetch throws TypeError for network failures
    return true;
  }
  if (error instanceof Error) {
    const message = error.message.toLowerCase();
    return (
      message.includes("network") ||
      message.includes("failed to fetch") ||
      message.includes("connection") ||
      message.includes("timeout") ||
      message.includes("aborted")
    );
  }
  return false;
}

/**
 * Check if response status should trigger retry
 */
function shouldRetryStatus(status: number, retryOnStatus: number[]): boolean {
  return retryOnStatus.includes(status);
}

/**
 * Create abort controller with timeout
 */
function createTimeoutController(timeout: number): {
  controller: AbortController;
  timeoutId: ReturnType<typeof setTimeout>;
} {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => {
    controller.abort(new Error(`Request timeout after ${timeout}ms`));
  }, timeout);

  return { controller, timeoutId };
}

/**
 * Wait for specified delay
 */
function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ============================================
// Main Function
// ============================================

/**
 * Fetch with retry and exponential backoff
 *
 * @example
 * ```ts
 * const result = await retryFetch<User>('/api/users/1', {
 *   maxRetries: 3,
 *   timeout: 10000,
 *   onRetry: (attempt, error, delay) => {
 *     console.log(`Retry ${attempt}: ${error.message}, waiting ${delay}ms`);
 *   }
 * });
 * console.log(result.data);
 * ```
 */
export async function retryFetch<T = unknown>(
  input: RequestInfo | URL,
  init?: RequestInit,
  options?: RetryOptions
): Promise<RetryFetchResult<T>> {
  const opts = { ...DEFAULT_OPTIONS, ...options };
  let lastError: Error = new Error("Unknown error");
  let lastResponse: Response | undefined;

  for (let attempt = 0; attempt <= opts.maxRetries; attempt++) {
    const { controller, timeoutId } = createTimeoutController(opts.timeout);

    try {
      // Merge abort signal
      const fetchInit: RequestInit = {
        ...init,
        signal: controller.signal,
      };

      const response = await fetch(input, fetchInit);
      clearTimeout(timeoutId);
      lastResponse = response;

      // Check if we should retry based on status
      if (!response.ok && shouldRetryStatus(response.status, opts.retryOnStatus)) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      // Success - parse response
      const contentType = response.headers.get("content-type");
      let data: T;

      if (contentType?.includes("application/json")) {
        data = await response.json();
      } else {
        data = (await response.text()) as unknown as T;
      }

      return {
        data,
        response,
        attempts: attempt + 1,
      };
    } catch (error) {
      clearTimeout(timeoutId);
      lastError = error instanceof Error ? error : new Error(String(error));

      // Check if we should retry
      const isRetryable =
        (opts.retryOnNetworkError && isNetworkError(error)) ||
        (lastResponse && shouldRetryStatus(lastResponse.status, opts.retryOnStatus));

      if (!isRetryable || attempt >= opts.maxRetries) {
        throw new RetryError(
          `Request failed after ${attempt + 1} attempt(s): ${lastError.message}`,
          attempt + 1,
          lastError,
          lastResponse
        );
      }

      // Calculate delay and wait
      const delay = calculateDelay(
        attempt,
        opts.initialDelay,
        opts.maxDelay,
        opts.factor,
        opts.jitter
      );

      // Notify retry callback
      if (options?.onRetry) {
        options.onRetry(attempt + 1, lastError, delay);
      }

      await wait(delay);
    }
  }

  throw new RetryError(
    `Request failed after ${opts.maxRetries + 1} attempt(s)`,
    opts.maxRetries + 1,
    lastError,
    lastResponse
  );
}

/**
 * Create a retry-enabled fetch function with preset options
 *
 * @example
 * ```ts
 * const apiFetch = createRetryFetch({
 *   maxRetries: 5,
 *   timeout: 15000,
 * });
 *
 * const result = await apiFetch('/api/data');
 * ```
 */
export function createRetryFetch(defaultOptions: RetryOptions) {
  return async function <T = unknown>(
    input: RequestInfo | URL,
    init?: RequestInit,
    options?: RetryOptions
  ): Promise<RetryFetchResult<T>> {
    return retryFetch<T>(input, init, { ...defaultOptions, ...options });
  };
}

// ============================================
// Specialized Fetchers
// ============================================

/**
 * Retry fetch for normal API requests
 */
export const apiRetryFetch = createRetryFetch({
  maxRetries: 3,
  timeout: 30000,
  initialDelay: 1000,
});

/**
 * Retry fetch for file uploads (longer timeout, fewer retries)
 */
export const uploadRetryFetch = createRetryFetch({
  maxRetries: 2,
  timeout: 120000, // 2 minutes
  initialDelay: 2000,
});

/**
 * Retry fetch for streaming requests (no retry on partial data)
 */
export const streamRetryFetch = createRetryFetch({
  maxRetries: 1,
  timeout: 300000, // 5 minutes
  initialDelay: 1000,
  retryOnStatus: [502, 503, 504], // Only gateway errors
});

export default retryFetch;
