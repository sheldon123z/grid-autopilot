/**
 * Error Handling Utilities
 *
 * Provides unified error handling and formatting for API errors
 */

import { ApiError } from '../core/http/types';

/**
 * Standard API error response structure
 */
export interface ApiErrorResponse {
  error_code?: string;
  message: string;
  detail?: string;
  details?: Record<string, unknown>;
  correlation_id?: string;
  timestamp?: string;
}

/**
 * Type guard to check if error is an ApiError
 */
export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

/**
 * Type guard to check if value is an ApiErrorResponse
 */
export function isApiErrorResponse(data: unknown): data is ApiErrorResponse {
  return (
    typeof data === 'object' &&
    data !== null &&
    'message' in data &&
    typeof (data as ApiErrorResponse).message === 'string'
  );
}

/**
 * Format API error into user-friendly message
 */
export function formatApiError(error: unknown, fallbackMessage = 'An error occurred'): string {
  if (isApiError(error)) {
    // Try to extract structured error from response data
    if (error.data && isApiErrorResponse(error.data)) {
      const errorData = error.data;

      // Priority: detail > message > fallback
      if (errorData.detail) {
        return errorData.detail;
      }

      if (errorData.error_code) {
        return `[${errorData.error_code}] ${errorData.message}`;
      }

      return errorData.message;
    }

    // Fallback to status text
    return error.statusText || `HTTP ${error.status}`;
  }

  // Handle standard Error objects
  if (error instanceof Error) {
    return error.message;
  }

  // Handle string errors
  if (typeof error === 'string') {
    return error;
  }

  // Last resort fallback
  return fallbackMessage;
}

/**
 * Extract error details for logging/debugging
 */
export function getErrorDetails(error: unknown): {
  message: string;
  status?: number;
  code?: string;
  correlationId?: string;
  timestamp?: string;
  stack?: string;
} {
  if (isApiError(error)) {
    const details: ReturnType<typeof getErrorDetails> = {
      message: formatApiError(error),
      status: error.status,
    };

    if (error.data && isApiErrorResponse(error.data)) {
      details.code = error.data.error_code;
      details.correlationId = error.data.correlation_id;
      details.timestamp = error.data.timestamp;
    }

    if (error.stack) {
      details.stack = error.stack;
    }

    return details;
  }

  if (error instanceof Error) {
    return {
      message: error.message,
      stack: error.stack,
    };
  }

  return {
    message: String(error),
  };
}

/**
 * Log error with consistent format
 */
export function logError(error: unknown, context?: string): void {
  const details = getErrorDetails(error);
  const prefix = context ? `[${context}]` : '[Error]';

  console.error(prefix, details.message, {
    ...details,
    originalError: error,
  });
}
