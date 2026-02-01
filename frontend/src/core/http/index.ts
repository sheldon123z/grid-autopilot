// ============================================
// HTTP Client Barrel Export
// ============================================

export { HttpClient } from "./HttpClient";
export * from "./types";

// Interceptors
export { authInterceptor, createAuthInterceptor } from "./interceptors/authInterceptor";
export { errorInterceptor, createErrorInterceptor } from "./interceptors/errorInterceptor";
export { retryInterceptor, createRetryInterceptor } from "./interceptors/retryInterceptor";

// Create default HTTP client instance
import { HttpClient } from "./HttpClient";
import { authInterceptor } from "./interceptors/authInterceptor";
import { errorInterceptor } from "./interceptors/errorInterceptor";
import { retryInterceptor } from "./interceptors/retryInterceptor";

/**
 * Default HTTP client instance with common interceptors
 */
export const httpClient = new HttpClient({
  baseURL: (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL as string) || "/api",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
  interceptors: {
    request: [authInterceptor],
    response: [retryInterceptor, errorInterceptor],
  },
});

// Default export for backwards compatibility
export default httpClient;
