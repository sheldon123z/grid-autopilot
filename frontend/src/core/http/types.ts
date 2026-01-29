// ============================================
// HTTP Client Types
// ============================================

export interface RequestConfig extends RequestInit {
  url?: string;
  timeout?: number;
  params?: Record<string, string | number | boolean | undefined>;
  retries?: number;
  currentRetry?: number;
  baseURL?: string;
  responseType?: 'json' | 'text' | 'blob' | 'arraybuffer';
  /** Skip setting Content-Type header (useful for FormData uploads) */
  skipContentType?: boolean;
}

export interface HttpClientConfig {
  baseURL: string;
  timeout: number;
  headers?: Record<string, string>;
  interceptors?: {
    request?: RequestInterceptor[];
    response?: ResponseInterceptor[];
  };
}

export interface RequestInterceptor {
  onFulfilled: (config: RequestConfig) => RequestConfig | Promise<RequestConfig>;
  onRejected?: (error: unknown) => unknown;
}

export interface ResponseInterceptor {
  onFulfilled: (response: Response) => Response | Promise<Response>;
  onRejected?: (error: unknown) => unknown;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    public data?: unknown,
    public response?: Response
  ) {
    super(`API Error: ${status} ${statusText}`);
    this.name = "ApiError";
  }
}

export function isRetryableError(error: ApiError): boolean {
  // Retry on network errors or 5xx server errors
  return (
    !error.status ||
    error.status >= 500 ||
    error.status === 408 || // Request Timeout
    error.status === 429 // Too Many Requests
  );
}
