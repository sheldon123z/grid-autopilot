// ============================================
// Interceptors Unit Tests
// ============================================

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { authInterceptor, createAuthInterceptor } from "../interceptors/authInterceptor";
import { errorInterceptor, createErrorInterceptor } from "../interceptors/errorInterceptor";
import { createRetryInterceptor } from "../interceptors/retryInterceptor";
import { ApiError, isRetryableError } from "../types";

describe("Auth Interceptor", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("should add Bearer token from localStorage", async () => {
    localStorage.setItem("auth_token", "test-token-123");

    const config = {
      url: "/api/users",
      method: "GET",
      headers: {},
    };

    const result = await authInterceptor.onFulfilled(config);

    expect(result.headers).toHaveProperty("Authorization", "Bearer test-token-123");
  });

  it("should not add token if not in localStorage", async () => {
    const config = {
      url: "/api/users",
      method: "GET",
      headers: {},
    };

    const result = await authInterceptor.onFulfilled(config);

    expect(result.headers).not.toHaveProperty("Authorization");
  });

  it("should create custom auth interceptor with token provider", async () => {
    const tokenProvider = vi.fn().mockResolvedValue("custom-token");
    const customAuth = createAuthInterceptor(tokenProvider);

    const config = {
      url: "/api/users",
      method: "GET",
      headers: {},
    };

    const result = await customAuth.onFulfilled(config);

    expect(tokenProvider).toHaveBeenCalled();
    expect(result.headers).toHaveProperty("Authorization", "Bearer custom-token");
  });

  it("should handle null token from provider", async () => {
    const tokenProvider = vi.fn().mockResolvedValue(null);
    const customAuth = createAuthInterceptor(tokenProvider);

    const config = {
      url: "/api/users",
      method: "GET",
      headers: {},
    };

    const result = await customAuth.onFulfilled(config);

    expect(result.headers).not.toHaveProperty("Authorization");
  });
});

describe("Error Interceptor", () => {
  let consoleErrorSpy: any;
  let consoleWarnSpy: any;

  beforeEach(() => {
    consoleErrorSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    consoleWarnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
  });

  afterEach(() => {
    consoleErrorSpy.mockRestore();
    consoleWarnSpy.mockRestore();
  });

  it("should pass through successful responses", () => {
    const response = new Response(JSON.stringify({ success: true }), {
      status: 200,
      headers: { "content-type": "application/json" },
    });

    const result = errorInterceptor.onFulfilled(response);
    expect(result).toBe(response);
  });

  it("should log 401 Unauthorized errors", () => {
    const error = new ApiError(401, "Unauthorized");

    expect(() => errorInterceptor.onRejected!(error)).toThrow(ApiError);
    expect(consoleErrorSpy).toHaveBeenCalledWith(
      expect.stringContaining("Unauthorized"),
      expect.anything()
    );
  });

  it("should log 404 Not Found errors", () => {
    const error = new ApiError(404, "Not Found");

    expect(() => errorInterceptor.onRejected!(error)).toThrow(ApiError);
    expect(consoleErrorSpy).toHaveBeenCalledWith(
      expect.stringContaining("Resource not found"),
      expect.anything()
    );
  });

  it("should log 429 Rate Limit errors", () => {
    const error = new ApiError(429, "Too Many Requests");

    expect(() => errorInterceptor.onRejected!(error)).toThrow(ApiError);
    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining("Rate limit exceeded"),
      expect.anything()
    );
  });

  it("should log 5xx Server errors", () => {
    const error = new ApiError(500, "Internal Server Error");

    expect(() => errorInterceptor.onRejected!(error)).toThrow(ApiError);
    expect(consoleErrorSpy).toHaveBeenCalledWith(
      expect.stringContaining("Server error"),
      expect.anything()
    );
  });

  it("should log network errors", () => {
    const error = new ApiError(0, "Network Error");

    expect(() => errorInterceptor.onRejected!(error)).toThrow(ApiError);
    expect(consoleErrorSpy).toHaveBeenCalledWith(
      expect.stringContaining("Network error"),
      expect.anything()
    );
  });

  it("should create custom error interceptor with handlers", () => {
    const onUnauthorized = vi.fn();
    const onServerError = vi.fn();

    const customError = createErrorInterceptor({
      onUnauthorized,
      onServerError,
    });

    // Test 401
    const error401 = new ApiError(401, "Unauthorized");
    expect(() => customError.onRejected!(error401)).toThrow(ApiError);
    expect(onUnauthorized).toHaveBeenCalled();

    // Test 500
    const error500 = new ApiError(500, "Internal Server Error");
    expect(() => customError.onRejected!(error500)).toThrow(ApiError);
    expect(onServerError).toHaveBeenCalledWith(error500);
  });
});

describe("Retry Interceptor", () => {
  let consoleWarnSpy: any;
  let consoleErrorSpy: any;

  beforeEach(() => {
    consoleWarnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    consoleErrorSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    vi.useFakeTimers();
  });

  afterEach(() => {
    consoleWarnSpy.mockRestore();
    consoleErrorSpy.mockRestore();
    vi.useRealTimers();
  });

  it("should pass through successful responses", () => {
    const retryInterceptor = createRetryInterceptor(3);
    const response = new Response(JSON.stringify({ success: true }), {
      status: 200,
    });

    const result = retryInterceptor.onFulfilled(response);
    expect(result).toBe(response);
  });

  it("should identify retryable errors", () => {
    expect(isRetryableError(new ApiError(500, "Internal Server Error"))).toBe(true);
    expect(isRetryableError(new ApiError(502, "Bad Gateway"))).toBe(true);
    expect(isRetryableError(new ApiError(503, "Service Unavailable"))).toBe(true);
    expect(isRetryableError(new ApiError(408, "Request Timeout"))).toBe(true);
    expect(isRetryableError(new ApiError(429, "Too Many Requests"))).toBe(true);
    expect(isRetryableError(new ApiError(0, "Network Error"))).toBe(true);
  });

  it("should identify non-retryable errors", () => {
    expect(isRetryableError(new ApiError(400, "Bad Request"))).toBe(false);
    expect(isRetryableError(new ApiError(401, "Unauthorized"))).toBe(false);
    expect(isRetryableError(new ApiError(404, "Not Found"))).toBe(false);
  });

  it("should add retry metadata for retryable errors", async () => {
    const retryInterceptor = createRetryInterceptor(3);
    const error = new ApiError(500, "Internal Server Error");
    (error as any).config = {
      url: "/api/test",
      retries: 3,
      currentRetry: 0,
    };

    await expect(retryInterceptor.onRejected!(error)).rejects.toThrow(ApiError);
    expect(consoleWarnSpy).toHaveBeenCalledWith(
      expect.stringContaining("Retrying request"),
      expect.anything()
    );
  });

  it("should not retry non-retryable errors", async () => {
    const retryInterceptor = createRetryInterceptor(3);
    const error = new ApiError(404, "Not Found");
    (error as any).config = {
      url: "/api/test",
      retries: 3,
      currentRetry: 0,
    };

    await expect(retryInterceptor.onRejected!(error)).rejects.toThrow(ApiError);
    expect(consoleWarnSpy).not.toHaveBeenCalled();
  });

  it("should log when max retries reached", async () => {
    const retryInterceptor = createRetryInterceptor(3);
    const error = new ApiError(500, "Internal Server Error");
    (error as any).config = {
      url: "/api/test",
      retries: 3,
      currentRetry: 3,
    };

    await expect(retryInterceptor.onRejected!(error)).rejects.toThrow(ApiError);
    expect(consoleErrorSpy).toHaveBeenCalledWith(
      expect.stringContaining("Max retries"),
      expect.anything()
    );
  });
});
