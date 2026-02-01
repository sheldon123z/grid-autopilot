/**
 * AuthInterceptor Unit Tests
 *
 * Tests for authentication request and response interceptors
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { authInterceptor, authResponseInterceptor, createAuthInterceptor } from '../authInterceptor';
import { useAuthStore } from '../../../../stores/authStore';
import type { RequestConfig } from '../../types';

// Mock the auth store
vi.mock('../../../../stores/authStore', () => ({
  useAuthStore: {
    getState: vi.fn(),
  },
}));

describe('AuthInterceptor', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  describe('authInterceptor - onFulfilled', () => {
    it('should add Authorization header when token exists in auth store', () => {
      vi.mocked(useAuthStore.getState).mockReturnValue({
        accessToken: 'test-token',
        currentOrganization: null,
      } as any);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = authInterceptor.onFulfilled(config);

      expect(result.headers).toEqual({
        Authorization: 'Bearer test-token',
      });
    });

    it('should add Authorization header from localStorage when not in store', () => {
      vi.mocked(useAuthStore.getState).mockReturnValue({
        accessToken: null,
        currentOrganization: null,
      } as any);
      
      // Mock localStorage.getItem to return a token
      vi.spyOn(localStorage, 'getItem').mockReturnValue('localStorage-token');

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = authInterceptor.onFulfilled(config);

      expect(result.headers).toEqual({
        Authorization: 'Bearer localStorage-token',
      });
    });

    it('should add X-Organization-ID header when organization exists', () => {
      vi.mocked(useAuthStore.getState).mockReturnValue({
        accessToken: 'test-token',
        currentOrganization: { id: 123, name: 'Test Org' },
      } as any);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = authInterceptor.onFulfilled(config);

      expect(result.headers).toEqual({
        Authorization: 'Bearer test-token',
        'X-Organization-ID': '123',
      });
    });

    it('should not add headers when no token exists', () => {
      vi.mocked(useAuthStore.getState).mockReturnValue({
        accessToken: null,
        currentOrganization: null,
      } as any);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = authInterceptor.onFulfilled(config);

      expect(result.headers).toEqual({});
    });

    it('should preserve existing headers', () => {
      vi.mocked(useAuthStore.getState).mockReturnValue({
        accessToken: 'test-token',
        currentOrganization: null,
      } as any);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Custom-Header': 'value',
        },
      };

      const result = authInterceptor.onFulfilled(config);

      expect(result.headers).toEqual({
        'Content-Type': 'application/json',
        'Custom-Header': 'value',
        Authorization: 'Bearer test-token',
      });
    });
  });

  describe('authInterceptor - onRejected', () => {
    it('should re-throw error', () => {
      const error = new Error('Test error');

      expect(() => authInterceptor.onRejected(error)).toThrow('Test error');
    });
  });

  describe('createAuthInterceptor', () => {
    it('should create interceptor with custom token provider', async () => {
      const tokenProvider = vi.fn().mockReturnValue('custom-token');
      const interceptor = createAuthInterceptor(tokenProvider);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = await interceptor.onFulfilled(config);

      expect(tokenProvider).toHaveBeenCalled();
      expect(result.headers).toEqual({
        Authorization: 'Bearer custom-token',
      });
    });

    it('should handle async token provider', async () => {
      const tokenProvider = vi.fn().mockResolvedValue('async-token');
      const interceptor = createAuthInterceptor(tokenProvider);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = await interceptor.onFulfilled(config);

      expect(result.headers).toEqual({
        Authorization: 'Bearer async-token',
      });
    });

    it('should not add header when token provider returns null', async () => {
      const tokenProvider = vi.fn().mockReturnValue(null);
      const interceptor = createAuthInterceptor(tokenProvider);

      const config: RequestConfig = {
        url: '/api/test',
        method: 'GET',
        headers: {},
      };

      const result = await interceptor.onFulfilled(config);

      expect(result.headers).toEqual({});
    });
  });
});
