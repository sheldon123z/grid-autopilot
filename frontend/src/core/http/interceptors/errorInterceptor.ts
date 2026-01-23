// ============================================
// Error Interceptor
// ============================================

import type { ResponseInterceptor } from "../types";
import { ApiError } from "../types";

/**
 * Error interceptor that handles common HTTP errors
 */
export const errorInterceptor: ResponseInterceptor = {
  onFulfilled: (response) => {
    // Pass through successful responses
    return response;
  },

  onRejected: (error: unknown) => {
    // Type guard for ApiError
    if (!(error instanceof ApiError)) {
      throw error;
    }

    // Handle different error types
    switch (error.status) {
      case 401:
        // Unauthorized - redirect to login
        console.error("[HttpClient] Unauthorized request, redirecting to login");
        // In a real app, you might want to use a router or store action
        // window.location.href = "/login";
        break;

      case 403:
        // Forbidden
        console.error("[HttpClient] Forbidden request", {
          url: error.response?.url,
          data: error.data,
        });
        break;

      case 404:
        // Not Found
        console.error("[HttpClient] Resource not found", {
          url: error.response?.url,
        });
        break;

      case 429:
        // Too Many Requests
        console.warn("[HttpClient] Rate limit exceeded", {
          url: error.response?.url,
          retryAfter: error.response?.headers.get("Retry-After"),
        });
        break;

      case 500:
      case 502:
      case 503:
      case 504:
        // Server errors
        console.error("[HttpClient] Server error", {
          status: error.status,
          statusText: error.statusText,
          url: error.response?.url,
          data: error.data,
        });
        break;

      case 0:
        // Network error
        console.error("[HttpClient] Network error - check your internet connection");
        break;

      case 408:
        // Request Timeout
        console.error("[HttpClient] Request timeout");
        break;

      default:
        console.error("[HttpClient] Unhandled error", {
          status: error.status,
          statusText: error.statusText,
          url: error.response?.url,
          data: error.data,
        });
    }

    // Re-throw to allow caller to handle
    throw error;
  },
};

/**
 * Create a custom error interceptor with custom handlers
 */
export function createErrorInterceptor(handlers: {
  onUnauthorized?: () => void;
  onForbidden?: (error: ApiError) => void;
  onNotFound?: (error: ApiError) => void;
  onServerError?: (error: ApiError) => void;
  onNetworkError?: () => void;
}): ResponseInterceptor {
  return {
    onFulfilled: (response) => response,

    onRejected: (error: unknown) => {
      // Type guard for ApiError
      if (!(error instanceof ApiError)) {
        throw error;
      }

      switch (error.status) {
        case 401:
          handlers.onUnauthorized?.();
          break;
        case 403:
          handlers.onForbidden?.(error);
          break;
        case 404:
          handlers.onNotFound?.(error);
          break;
        case 500:
        case 502:
        case 503:
        case 504:
          handlers.onServerError?.(error);
          break;
        case 0:
          handlers.onNetworkError?.();
          break;
      }

      throw error;
    },
  };
}
