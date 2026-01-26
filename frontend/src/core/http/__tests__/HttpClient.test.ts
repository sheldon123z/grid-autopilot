// ============================================
// HTTP Client Unit Tests
// ============================================

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { HttpClient } from "../HttpClient";
import { ApiError } from "../types";
import type { RequestInterceptor, ResponseInterceptor } from "../types";

// Mock fetch
global.fetch = vi.fn();

describe("HttpClient", () => {
  let httpClient: HttpClient;

  beforeEach(() => {
    httpClient = new HttpClient({
      baseURL: "http://localhost:3000/api",
      timeout: 5000,
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("Basic HTTP Methods", () => {
    it("should make a GET request", async () => {
      const mockData = { id: 1, name: "Test" };
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => mockData,
      });

      const result = await httpClient.get("/users/1");

      expect(result).toEqual(mockData);
      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users/1",
        expect.objectContaining({
          method: "GET",
        })
      );
    });

    it("should make a POST request with data", async () => {
      const postData = { name: "New User" };
      const mockResponse = { id: 2, ...postData };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 201,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => mockResponse,
      });

      const result = await httpClient.post("/users", postData);

      expect(result).toEqual(mockResponse);
      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify(postData),
        })
      );
    });

    it("should make a PUT request", async () => {
      const putData = { name: "Updated User" };
      const mockResponse = { id: 1, ...putData };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => mockResponse,
      });

      const result = await httpClient.put("/users/1", putData);

      expect(result).toEqual(mockResponse);
      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users/1",
        expect.objectContaining({
          method: "PUT",
        })
      );
    });

    it("should make a DELETE request", async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 204,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await httpClient.delete("/users/1");

      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users/1",
        expect.objectContaining({
          method: "DELETE",
        })
      );
    });

    it("should make a PATCH request", async () => {
      const patchData = { name: "Patched User" };
      const mockResponse = { id: 1, name: "Patched User" };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => mockResponse,
      });

      const result = await httpClient.patch("/users/1", patchData);

      expect(result).toEqual(mockResponse);
      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users/1",
        expect.objectContaining({
          method: "PATCH",
        })
      );
    });
  });

  describe("Query Parameters", () => {
    it("should append query parameters to URL", async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => [],
      });

      await httpClient.get("/users", {
        params: { page: 1, limit: 10, active: true },
      });

      expect(global.fetch).toHaveBeenCalledWith(
        "http://localhost:3000/api/users?page=1&limit=10&active=true",
        expect.anything()
      );
    });
  });

  describe("Error Handling", () => {
    it("should throw ApiError for 404 response", async () => {
      (global.fetch as any).mockResolvedValue({
        ok: false,
        status: 404,
        statusText: "Not Found",
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ message: "User not found" }),
      });

      try {
        await httpClient.get("/users/999");
        expect.fail("Should have thrown ApiError");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        expect((error as ApiError).status).toBe(404);
        expect((error as ApiError).statusText).toBe("Not Found");
      }
    });

    it("should throw ApiError for 500 response", async () => {
      (global.fetch as any).mockResolvedValue({
        ok: false,
        status: 500,
        statusText: "Internal Server Error",
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ message: "Server error" }),
      });

      try {
        await httpClient.get("/users");
        expect.fail("Should have thrown ApiError");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        expect((error as ApiError).status).toBe(500);
      }
    });

    it("should handle network errors", async () => {
      (global.fetch as any).mockRejectedValue(new Error("Network error"));

      try {
        await httpClient.get("/users");
        expect.fail("Should have thrown ApiError");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        expect((error as ApiError).status).toBe(0);
        expect((error as ApiError).statusText).toBe("Network Error");
      }
    });

    it("should handle timeout", async () => {
      const httpClientShortTimeout = new HttpClient({
        baseURL: "http://localhost:3000/api",
        timeout: 100,
      });

      // Create an AbortError to simulate timeout
      const abortError = new Error("The operation was aborted");
      abortError.name = "AbortError";

      (global.fetch as any).mockImplementation(
        () =>
          new Promise((_, reject) => {
            setTimeout(() => reject(abortError), 50);
          })
      );

      try {
        await httpClientShortTimeout.get("/slow-endpoint");
        expect.fail("Should have thrown ApiError");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiError);
        expect((error as ApiError).status).toBe(408);
        expect((error as ApiError).statusText).toBe("Request Timeout");
      }
    });
  });

  describe("Request Interceptors", () => {
    it("should apply request interceptors", async () => {
      const requestInterceptor: RequestInterceptor = {
        onFulfilled: (config) => {
          config.headers = {
            ...config.headers,
            "X-Custom-Header": "test-value",
          };
          return config;
        },
      };

      httpClient.addRequestInterceptor(requestInterceptor);

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await httpClient.get("/test");

      expect(global.fetch).toHaveBeenCalledWith(
        expect.anything(),
        expect.objectContaining({
          headers: expect.objectContaining({
            "X-Custom-Header": "test-value",
          }),
        })
      );
    });

    it("should remove request interceptor", async () => {
      const requestInterceptor: RequestInterceptor = {
        onFulfilled: (config) => {
          config.headers = {
            ...config.headers,
            "X-Custom-Header": "test-value",
          };
          return config;
        },
      };

      const interceptorId = httpClient.addRequestInterceptor(requestInterceptor);
      httpClient.removeRequestInterceptor(interceptorId);

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await httpClient.get("/test");

      expect(global.fetch).toHaveBeenCalledWith(
        expect.anything(),
        expect.not.objectContaining({
          headers: expect.objectContaining({
            "X-Custom-Header": "test-value",
          }),
        })
      );
    });
  });

  describe("Response Interceptors", () => {
    it("should apply response interceptors", async () => {
      const responseHandler = vi.fn((response) => response);
      const responseInterceptor: ResponseInterceptor = {
        onFulfilled: responseHandler,
      };

      httpClient.addResponseInterceptor(responseInterceptor);

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({ data: "test" }),
      });

      await httpClient.get("/test");

      expect(responseHandler).toHaveBeenCalled();
    });

    it("should apply response error interceptors", async () => {
      const errorHandler = vi.fn((error) => {
        throw error;
      });
      const responseInterceptor: ResponseInterceptor = {
        onFulfilled: (response) => response,
        onRejected: errorHandler,
      };

      httpClient.addResponseInterceptor(responseInterceptor);

      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: "Not Found",
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await expect(httpClient.get("/test")).rejects.toThrow();
      expect(errorHandler).toHaveBeenCalled();
    });
  });

  describe("Content Type Handling", () => {
    it("should handle JSON responses", async () => {
      const mockData = { message: "success" };
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => mockData,
      });

      const result = await httpClient.get("/test");
      expect(result).toEqual(mockData);
    });

    it("should handle text responses", async () => {
      const mockText = "Plain text response";
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "text/plain" }),
        text: async () => mockText,
      });

      const result = await httpClient.get("/test");
      expect(result).toBe(mockText);
    });
  });

  describe("Configuration", () => {
    it("should use custom baseURL", async () => {
      const customClient = new HttpClient({
        baseURL: "https://api.example.com",
        timeout: 5000,
      });

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await customClient.get("/users");

      expect(global.fetch).toHaveBeenCalledWith(
        "https://api.example.com/users",
        expect.anything()
      );
    });

    it("should use custom headers", async () => {
      const customClient = new HttpClient({
        baseURL: "http://localhost:3000/api",
        timeout: 5000,
        headers: {
          "X-API-Key": "secret-key",
        },
      });

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        status: 200,
        headers: new Headers({ "content-type": "application/json" }),
        json: async () => ({}),
      });

      await customClient.get("/users");

      expect(global.fetch).toHaveBeenCalledWith(
        expect.anything(),
        expect.objectContaining({
          headers: expect.objectContaining({
            "X-API-Key": "secret-key",
          }),
        })
      );
    });
  });
});
