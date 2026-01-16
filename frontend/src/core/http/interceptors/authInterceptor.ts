// ============================================
// Authentication Interceptor
// ============================================

import type { RequestInterceptor } from "../types";

/**
 * Authentication interceptor that adds Bearer token to requests
 * Token is retrieved from localStorage
 */
export const authInterceptor: RequestInterceptor = {
  onFulfilled: (config) => {
    // Try to get auth token from localStorage
    const token = localStorage.getItem("auth_token");

    if (token) {
      config.headers = {
        ...config.headers,
        Authorization: `Bearer ${token}`,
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
