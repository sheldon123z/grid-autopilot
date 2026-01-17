/**
 * ErrorInterceptor Unit Tests
 *
 * Tests for error handling response interceptor
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { errorInterceptor, createErrorInterceptor } from '../errorInterceptor';
import { ApiError } from '../../types';

describe('ErrorInterceptor', () => {
  let consoleErrorSpy: ReturnType<typeof vi.spyOn>;
  let consoleWarnSpy: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    vi.clearAllMocks();
    consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    consoleWarnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {});
  });

  describe('errorInterceptor - onFulfilled', () => {
    it('should pass through successful responses', () => {
      const response = { data: { success: true }, status: 200 };

      const result = errorInterceptor.onFulfilled(response as any);

      expect(result).toEqual(response);
    });
  });

  describe('errorInterceptor - onRejected', () => {
    it('should handle 401 Unauthorized error', () => {
      const error = new ApiError('Unauthorized', {
        status: 401,
        statusText: 'Unauthorized',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Unauthorized request, redirecting to login'
      );
    });

    it('should handle 403 Forbidden error', () => {
      const error = new ApiError('Forbidden', {
        status: 403,
        statusText: 'Forbidden',
        data: { message: 'Access denied' },
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 404 Not Found error', () => {
      const error = new ApiError('Not Found', {
        status: 404,
        statusText: 'Not Found',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Resource not found',
        expect.any(Object)
      );
    });

    it('should handle 429 Rate Limit error', () => {
      const headers = new Headers();
      headers.set('Retry-After', '60');

      const error = new ApiError('Too Many Requests', {
        status: 429,
        statusText: 'Too Many Requests',
        data: null,
        headers,
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleWarnSpy).toHaveBeenCalledWith(
        '[HttpClient] Rate limit exceeded',
        expect.any(Object)
      );
    });

    it('should handle 500 Server Error', () => {
      const error = new ApiError('Internal Server Error', {
        status: 500,
        statusText: 'Internal Server Error',
        data: { error: 'Server crashed' },
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Server error',
        expect.any(Object)
      );
    });

    it('should handle 502 Bad Gateway error', () => {
      const error = new ApiError('Bad Gateway', {
        status: 502,
        statusText: 'Bad Gateway',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 503 Service Unavailable error', () => {
      const error = new ApiError('Service Unavailable', {
        status: 503,
        statusText: 'Service Unavailable',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 504 Gateway Timeout error', () => {
      const error = new ApiError('Gateway Timeout', {
        status: 504,
        statusText: 'Gateway Timeout',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle network error (status 0)', () => {
      const error = new ApiError('Network Error', {
        status: 0,
        statusText: 'Network Error',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Network error - check your internet connection'
      );
    });

    it('should handle 408 Request Timeout error', () => {
      const error = new ApiError('Request Timeout', {
        status: 408,
        statusText: 'Request Timeout',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith('[HttpClient] Request timeout');
    });

    it('should handle unhandled error codes', () => {
      const error = new ApiError('Teapot', {
        status: 418,
        statusText: "I'm a teapot",
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Unhandled error',
        expect.any(Object)
      );
    });
  });

  describe('createErrorInterceptor', () => {
    it('should call custom onUnauthorized handler for 401', () => {
      const onUnauthorized = vi.fn();
      const interceptor = createErrorInterceptor({ onUnauthorized });

      const error = new ApiError('Unauthorized', {
        status: 401,
        statusText: 'Unauthorized',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onUnauthorized).toHaveBeenCalled();
    });

    it('should call custom onForbidden handler for 403', () => {
      const onForbidden = vi.fn();
      const interceptor = createErrorInterceptor({ onForbidden });

      const error = new ApiError('Forbidden', {
        status: 403,
        statusText: 'Forbidden',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onForbidden).toHaveBeenCalledWith(error);
    });

    it('should call custom onNotFound handler for 404', () => {
      const onNotFound = vi.fn();
      const interceptor = createErrorInterceptor({ onNotFound });

      const error = new ApiError('Not Found', {
        status: 404,
        statusText: 'Not Found',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onNotFound).toHaveBeenCalledWith(error);
    });

    it('should call custom onServerError handler for 500', () => {
      const onServerError = vi.fn();
      const interceptor = createErrorInterceptor({ onServerError });

      const error = new ApiError('Internal Server Error', {
        status: 500,
        statusText: 'Internal Server Error',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onServerError).toHaveBeenCalledWith(error);
    });

    it('should call custom onNetworkError handler for status 0', () => {
      const onNetworkError = vi.fn();
      const interceptor = createErrorInterceptor({ onNetworkError });

      const error = new ApiError('Network Error', {
        status: 0,
        statusText: 'Network Error',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onNetworkError).toHaveBeenCalled();
    });

    it('should handle multiple handlers', () => {
      const handlers = {
        onUnauthorized: vi.fn(),
        onForbidden: vi.fn(),
        onNotFound: vi.fn(),
      };
      const interceptor = createErrorInterceptor(handlers);

      const error403 = new ApiError('Forbidden', {
        status: 403,
        statusText: 'Forbidden',
        data: null,
        headers: new Headers(),
        url: '/api/test',
      } as any);

      expect(() => interceptor.onRejected(error403)).toThrow(error403);
      expect(handlers.onForbidden).toHaveBeenCalled();
      expect(handlers.onUnauthorized).not.toHaveBeenCalled();
      expect(handlers.onNotFound).not.toHaveBeenCalled();
    });

    it('should pass through successful responses', () => {
      const interceptor = createErrorInterceptor({});
      const response = { data: { success: true }, status: 200 };

      const result = interceptor.onFulfilled(response as any);

      expect(result).toEqual(response);
    });
  });
});
