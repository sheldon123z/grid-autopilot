// ============================================
// HTTP Client with Interceptor Chain
// ============================================

import type {
  RequestConfig,
  HttpClientConfig,
  RequestInterceptor,
  ResponseInterceptor,
} from "./types";
import { ApiError } from "./types";

export class HttpClient {
  private config: HttpClientConfig;
  private requestInterceptors: RequestInterceptor[] = [];
  private responseInterceptors: ResponseInterceptor[] = [];
  private interceptorIdCounter = 0;
  private requestInterceptorIds = new Map<number, number>();
  private responseInterceptorIds = new Map<number, number>();

  constructor(config: HttpClientConfig) {
    this.config = config;

    // Register initial interceptors if provided
    if (config.interceptors?.request) {
      config.interceptors.request.forEach((interceptor) => {
        this.addRequestInterceptor(interceptor);
      });
    }
    if (config.interceptors?.response) {
      config.interceptors.response.forEach((interceptor) => {
        this.addResponseInterceptor(interceptor);
      });
    }
  }

  // ============================================
  // Interceptor Management
  // ============================================

  addRequestInterceptor(interceptor: RequestInterceptor): number {
    const id = this.interceptorIdCounter++;
    const index = this.requestInterceptors.push(interceptor) - 1;
    this.requestInterceptorIds.set(id, index);
    return id;
  }

  addResponseInterceptor(interceptor: ResponseInterceptor): number {
    const id = this.interceptorIdCounter++;
    const index = this.responseInterceptors.push(interceptor) - 1;
    this.responseInterceptorIds.set(id, index);
    return id;
  }

  removeRequestInterceptor(id: number): void {
    const index = this.requestInterceptorIds.get(id);
    if (index !== undefined) {
      this.requestInterceptors.splice(index, 1);
      this.requestInterceptorIds.delete(id);
    }
  }

  removeResponseInterceptor(id: number): void {
    const index = this.responseInterceptorIds.get(id);
    if (index !== undefined) {
      this.responseInterceptors.splice(index, 1);
      this.responseInterceptorIds.delete(id);
    }
  }

  // ============================================
  // HTTP Methods
  // ============================================

  async get<T = any>(url: string, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "GET",
    });
  }

  async post<T = any>(url: string, data?: unknown, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "POST",
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async put<T = any>(url: string, data?: unknown, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "PUT",
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async delete<T = any>(url: string, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "DELETE",
    });
  }

  async patch<T = any>(url: string, data?: unknown, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "PATCH",
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  /**
   * POST request with FormData (for file uploads)
   * Does not set Content-Type header to let browser set it with boundary
   */
  async postForm<T = any>(url: string, formData: FormData, config?: RequestConfig): Promise<T> {
    return this.request<T>({
      ...config,
      url,
      method: "POST",
      body: formData,
      headers: {
        ...config?.headers,
        // Remove Content-Type to let browser set it with boundary for multipart
      },
      skipContentType: true,
    });
  }

  // ============================================
  // Core Request Handler
  // ============================================

  async request<T>(config: RequestConfig): Promise<T> {
    // 1. Merge with default config
    const baseHeaders: Record<string, string> = config.skipContentType
      ? { ...this.config.headers }
      : { "Content-Type": "application/json", ...this.config.headers };

    let finalConfig: RequestConfig = {
      ...config,
      baseURL: config.baseURL || this.config.baseURL,
      timeout: config.timeout || this.config.timeout,
      headers: {
        ...baseHeaders,
        ...config.headers,
      },
    };

    // 2. Build full URL
    const url = this.buildUrl(finalConfig);
    finalConfig.url = url;

    // 3. Apply request interceptors
    try {
      for (const interceptor of this.requestInterceptors) {
        finalConfig = await interceptor.onFulfilled(finalConfig);
      }
    } catch (error) {
      // Handle request interceptor errors
      for (const interceptor of this.requestInterceptors) {
        if (interceptor.onRejected) {
          await interceptor.onRejected(error);
        }
      }
      throw error;
    }

    // 4. Execute request with timeout
    try {
      const response = await this.fetchWithTimeout(finalConfig);

      // 5. Apply response interceptors (success path)
      let finalResponse = response;
      for (const interceptor of this.responseInterceptors) {
        finalResponse = await interceptor.onFulfilled(finalResponse);
      }

      // 6. Parse response
      return this.parseResponse<T>(finalResponse, finalConfig);
    } catch (error) {
      // 7. Apply response interceptors (error path)
      let finalError = error;
      for (const interceptor of this.responseInterceptors) {
        if (interceptor.onRejected) {
          finalError = await interceptor.onRejected(finalError);
        }
      }
      throw finalError;
    }
  }

  // ============================================
  // Helper Methods
  // ============================================

  private buildUrl(config: RequestConfig): string {
    const baseURL = config.baseURL || this.config.baseURL;
    const url = config.url || "";

    // Build full URL
    let fullUrl = url.startsWith("http") ? url : `${baseURL}${url}`;

    // Add query parameters
    if (config.params) {
      const params = new URLSearchParams();
      Object.entries(config.params).forEach(([key, value]) => {
        params.append(key, String(value));
      });
      const queryString = params.toString();
      if (queryString) {
        fullUrl += (fullUrl.includes("?") ? "&" : "?") + queryString;
      }
    }

    return fullUrl;
  }

  private async fetchWithTimeout(config: RequestConfig): Promise<Response> {
    const controller = new AbortController();
    const timeout = config.timeout || this.config.timeout;

    const timeoutId = setTimeout(() => controller.abort(), timeout);

    try {
      const response = await fetch(config.url!, {
        ...config,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      // Check for HTTP errors
      if (!response.ok) {
        const errorData = await this.tryParseJson(response);
        throw new ApiError(response.status, response.statusText, errorData, response);
      }

      return response;
    } catch (error) {
      clearTimeout(timeoutId);

      if (error instanceof ApiError) {
        throw error;
      }

      // Handle network errors and timeouts
      if (error instanceof Error && error.name === "AbortError") {
        throw new ApiError(408, "Request Timeout", undefined);
      }

      throw new ApiError(0, "Network Error", error);
    }
  }

  private async parseResponse<T>(response: Response, config?: RequestConfig): Promise<T> {
    // Handle explicit responseType
    if (config?.responseType) {
      switch (config.responseType) {
        case 'json':
          return response.json();
        case 'text':
          return response.text() as unknown as T;
        case 'blob':
          return response.blob() as unknown as T;
        case 'arraybuffer':
          return response.arrayBuffer() as unknown as T;
      }
    }

    // Auto-detect from content-type header
    const contentType = response.headers.get("content-type");

    if (contentType?.includes("application/json")) {
      return response.json();
    }

    if (contentType?.includes("text/")) {
      return response.text() as unknown as T;
    }

    // Return response object for other content types
    return response as unknown as T;
  }

  private async tryParseJson(response: Response): Promise<unknown> {
    try {
      return await response.json();
    } catch {
      return undefined;
    }
  }
}
