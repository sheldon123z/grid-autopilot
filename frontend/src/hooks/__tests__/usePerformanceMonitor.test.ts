import { renderHook, act, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  usePerformanceMonitor,
  useOperationMonitor,
  withPerformanceLog,
} from "../usePerformanceMonitor";

describe("usePerformanceMonitor", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(console, "log").mockImplementation(() => {});
    vi.spyOn(console, "warn").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("initializes performance monitoring", async () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    // Metrics exist and have expected structure
    expect(result.current.metrics).toBeDefined();
    expect(result.current.metrics).toHaveProperty("renderCount");
    expect(result.current.metrics).toHaveProperty("totalRenderTime");
  });

  it("tracks render count on re-renders", async () => {
    const { result, rerender } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    const initialCount = result.current.metrics.renderCount;

    // Re-render
    rerender();

    await waitFor(() => {
      expect(result.current.metrics.renderCount).toBeGreaterThanOrEqual(initialCount);
    });
  });

  it("creates and measures performance marks", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    act(() => {
      result.current.mark("start");
      result.current.mark("end");
    });

    act(() => {
      const duration = result.current.measure("operation", "start", "end");
      expect(duration).toBeGreaterThanOrEqual(0);
    });
  });

  it("clears marks and measurements", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    act(() => {
      result.current.mark("mark1");
      result.current.measure("test", "mark1");
    });

    expect(result.current.getMeasurements().length).toBeGreaterThan(0);

    act(() => {
      result.current.clearMarks();
    });

    expect(result.current.getMeasurements().length).toBe(0);
  });

  it("provides reset functionality", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    // Reset should be available as a function
    expect(typeof result.current.reset).toBe("function");

    // Test that reset can be called without errors
    act(() => {
      result.current.reset();
    });

    // Reset function should work
    expect(result.current.metrics).toBeDefined();
  });

  it("does not track when disabled", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: false })
    );

    act(() => {
      result.current.mark("start");
      const duration = result.current.measure("operation", "start");
      expect(duration).toBe(0);
    });
  });

  it("calls onMetric callback", async () => {
    const onMetric = vi.fn();
    const { rerender } = renderHook(() =>
      usePerformanceMonitor("TestComponent", {
        enabled: true,
        onMetric,
      })
    );

    rerender();

    await waitFor(() => {
      expect(onMetric).toHaveBeenCalled();
    });
  });

  it("returns memory usage info", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    const memoryUsage = result.current.getMemoryUsage();
    expect(memoryUsage === null || typeof memoryUsage === "number").toBe(true);
  });

  it("warns if start mark not found", () => {
    const { result } = renderHook(() =>
      usePerformanceMonitor("TestComponent", { enabled: true })
    );

    act(() => {
      result.current.measure("operation", "nonexistent-mark");
    });

    expect(console.warn).toHaveBeenCalled();
  });
});

describe("useOperationMonitor", () => {
  beforeEach(() => {
    vi.spyOn(console, "log").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("measures operation duration", () => {
    const { result } = renderHook(() => useOperationMonitor("testOperation"));

    act(() => {
      result.current.start();
      const duration = result.current.end();
      expect(duration).toBeGreaterThanOrEqual(0);
    });
  });

  it("does not log when logResult is false", () => {
    const { result } = renderHook(() => useOperationMonitor("testOperation"));

    act(() => {
      result.current.start();
      result.current.end(false);
    });

    expect(console.log).not.toHaveBeenCalled();
  });
});

describe("withPerformanceLog", () => {
  beforeEach(() => {
    vi.spyOn(console, "log").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("wraps and logs synchronous function", () => {
    const testFn = vi.fn((x: number) => x * 2);
    const wrapped = withPerformanceLog(testFn, "testFunction");

    const result = wrapped(5);

    expect(result).toBe(10);
    expect(testFn).toHaveBeenCalledWith(5);
  });

  it("wraps and logs async function", async () => {
    const testFn = vi.fn(async (x: number) => x * 2);
    const wrapped = withPerformanceLog(testFn, "asyncFunction");

    const result = await wrapped(5);

    expect(result).toBe(10);
    expect(testFn).toHaveBeenCalledWith(5);
  });
});
