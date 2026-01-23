// ============================================
// Authentication Interceptor
// ============================================

import type { RequestInterceptor, ResponseInterceptor } from "../types";
import { useAuthStore } from "../../../stores/authStore";

/**
 * Authentication interceptor that adds Bearer token to requests
 * Token is retrieved from authStore or localStorage
 */
export const authInterceptor: RequestInterceptor = {
  onFulfilled: (config) => {
    // Try to get auth token from authStore first, then localStorage
    const token = useAuthStore.getState().accessToken || localStorage.getItem("auth_token");

    // Get organization_id from authStore
    const currentOrg = useAuthStore.getState().currentOrganization;

    if (token) {
      config.headers = {
        ...config.headers,
        Authorization: `Bearer ${token}`,
      };
    }

    // Add organization_id to headers if available
    if (currentOrg) {
      config.headers = {
        ...config.headers,
        'X-Organization-ID': currentOrg.id.toString(),
      };
    }

    return config;
  },

  onRejected: (error) => {
    // Pass through errors
    throw error;
  },
};

/**
 * Response interceptor for handling token refresh on 401 errors
 */
export const authResponseInterceptor: ResponseInterceptor = {
  onFulfilled: (response) => {
    return response;
  },

  onRejected: async (error: unknown) => {
    // Type guard - only handle objects with expected properties
    if (typeof error !== 'object' || error === null) {
      throw error;
    }

    const errorObj = error as { config?: { _retry?: boolean; headers?: Record<string, string> }; response?: { status?: number } };
    const originalRequest = errorObj.config;

    // If error is 401 and we haven't retried yet
    if (errorObj.response?.status === 401 && originalRequest && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        // Attempt to refresh token
        await useAuthStore.getState().refreshAccessToken();

        // Retry original request with new token
        const token = useAuthStore.getState().accessToken;
        if (token && originalRequest.headers) {
          originalRequest.headers['Authorization'] = `Bearer ${token}`;
        }

        // Use the httpClient instance to retry
        const { httpClient } = await import('../index');
        return httpClient.request(originalRequest);
      } catch (refreshError) {
        // If refresh fails, logout user
        await useAuthStore.getState().logout();

        // Redirect to login (only in browser environment)
        if (typeof window !== 'undefined') {
          window.location.href = '/login';
        }

        throw refreshError;
      }
    }

    throw error;
  },
};

/**
 * Create a custom auth interceptor with a token provider function
 */
export function createAuthInterceptor(
  tokenProvider: () => string | null | Promise<string | null>
): RequestInterceptor {
  return {
    onFulfilled: async (config) => {
      const token = await tokenProvider();

      if (token) {
        config.headers = {
          ...config.headers,
          Authorization: `Bearer ${token}`,
        };
      }

      return config;
    },

    onRejected: (error) => {
      throw error;
    },
  };
}
