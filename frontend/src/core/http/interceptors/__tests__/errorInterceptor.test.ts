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
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(401, 'Unauthorized', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Unauthorized request, redirecting to login'
      );
    });

    it('should handle 403 Forbidden error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(403, 'Forbidden', { message: 'Access denied' }, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 404 Not Found error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(404, 'Not Found', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Resource not found',
        expect.any(Object)
      );
    });

    it('should handle 429 Rate Limit error', () => {
      const headers = new Headers();
      headers.set('Retry-After', '60');
      const mockResponse = { url: '/api/test', headers } as unknown as Response;
      const error = new ApiError(429, 'Too Many Requests', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleWarnSpy).toHaveBeenCalledWith(
        '[HttpClient] Rate limit exceeded',
        expect.any(Object)
      );
    });

    it('should handle 500 Server Error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(500, 'Internal Server Error', { error: 'Server crashed' }, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Server error',
        expect.any(Object)
      );
    });

    it('should handle 502 Bad Gateway error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(502, 'Bad Gateway', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 503 Service Unavailable error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(503, 'Service Unavailable', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle 504 Gateway Timeout error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(504, 'Gateway Timeout', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('should handle network error (status 0)', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(0, 'Network Error', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith(
        '[HttpClient] Network error - check your internet connection'
      );
    });

    it('should handle 408 Request Timeout error', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(408, 'Request Timeout', null, mockResponse);

      expect(() => errorInterceptor.onRejected(error)).toThrow(error);
      expect(consoleErrorSpy).toHaveBeenCalledWith('[HttpClient] Request timeout');
    });

    it('should handle unhandled error codes', () => {
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(418, "I'm a teapot", null, mockResponse);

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
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(401, 'Unauthorized', null, mockResponse);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onUnauthorized).toHaveBeenCalled();
    });

    it('should call custom onForbidden handler for 403', () => {
      const onForbidden = vi.fn();
      const interceptor = createErrorInterceptor({ onForbidden });
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(403, 'Forbidden', null, mockResponse);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onForbidden).toHaveBeenCalledWith(error);
    });

    it('should call custom onNotFound handler for 404', () => {
      const onNotFound = vi.fn();
      const interceptor = createErrorInterceptor({ onNotFound });
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(404, 'Not Found', null, mockResponse);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onNotFound).toHaveBeenCalledWith(error);
    });

    it('should call custom onServerError handler for 500', () => {
      const onServerError = vi.fn();
      const interceptor = createErrorInterceptor({ onServerError });
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(500, 'Internal Server Error', null, mockResponse);

      expect(() => interceptor.onRejected(error)).toThrow(error);
      expect(onServerError).toHaveBeenCalledWith(error);
    });

    it('should call custom onNetworkError handler for status 0', () => {
      const onNetworkError = vi.fn();
      const interceptor = createErrorInterceptor({ onNetworkError });
      const mockResponse = { url: '/api/test' } as Response;
      const error = new ApiError(0, 'Network Error', null, mockResponse);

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
      const mockResponse = { url: '/api/test' } as Response;
      const error403 = new ApiError(403, 'Forbidden', null, mockResponse);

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
