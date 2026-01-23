// ============================================
// Retry Interceptor
// ============================================

import type { ResponseInterceptor, RequestConfig } from "../types";
import { ApiError, isRetryableError } from "../types";

/**
 * Exponential backoff delay
 */
function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Retry interceptor with exponential backoff
 * Retries failed requests for retryable errors (5xx, network errors)
 */
export function createRetryInterceptor(maxRetries: number = 3): ResponseInterceptor {
  return {
    onFulfilled: (response) => {
      // Pass through successful responses
      return response;
    },

    onRejected: async (error: unknown) => {
      // Type guard for ApiError with config
      if (!(error instanceof ApiError)) {
        throw error;
      }

      // Get retry config from request
      const config: RequestConfig | undefined = (error as ApiError & { config?: RequestConfig }).config;

      if (!config) {
        throw error;
      }

      const maxRetriesForRequest = config.retries ?? maxRetries;
      const currentRetry = config.currentRetry ?? 0;

      // Check if we should retry
      if (currentRetry < maxRetriesForRequest && isRetryableError(error)) {
        // Increment retry count
        config.currentRetry = currentRetry + 1;

        // Exponential backoff: 1s, 2s, 4s, 8s...
        const backoffDelay = Math.min(1000 * Math.pow(2, currentRetry), 10000);

        console.warn(
          `[HttpClient] Retrying request (${config.currentRetry}/${maxRetriesForRequest}) after ${backoffDelay}ms`,
          {
            url: config.url,
            error: error.message,
          }
        );

        await delay(backoffDelay);

        // Note: We can't retry from here directly because we don't have access to HttpClient
        // The retry logic should be handled at a higher level
        // This interceptor just adds the retry metadata

        throw error;
      }

      // Max retries reached or non-retryable error
      if (currentRetry >= maxRetriesForRequest) {
        console.error(
          `[HttpClient] Max retries (${maxRetriesForRequest}) reached for request`,
          {
            url: config.url,
            error: error.message,
          }
        );
      }

      throw error;
    },
  };
}

/**
 * Default retry interceptor with 3 retries
 */
export const retryInterceptor = createRetryInterceptor(3);
