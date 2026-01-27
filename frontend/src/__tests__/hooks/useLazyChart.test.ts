/**
 * useLazyChart Hook Tests
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useLazyChart, useLazyChartWithRef } from '../../hooks/useLazyChart';

// ============================================
// Mock IntersectionObserver
// ============================================

type IntersectionCallback = (entries: IntersectionObserverEntry[]) => void;

let mockObserverCallback: IntersectionCallback | null = null;
let mockObserverOptions: IntersectionObserverInit | undefined = undefined;
let mockObservedElements: Set<Element> = new Set();

class MockIntersectionObserver {
  constructor(callback: IntersectionCallback, options?: IntersectionObserverInit) {
    mockObserverCallback = callback;
    mockObserverOptions = options;
  }

  observe(element: Element) {
    mockObservedElements.add(element);
  }

  unobserve(element: Element) {
    mockObservedElements.delete(element);
  }

  disconnect() {
    mockObservedElements.clear();
  }
}

// Helper to simulate intersection
function triggerIntersection(isIntersecting: boolean) {
  if (mockObserverCallback && mockObservedElements.size > 0) {
    const entries = Array.from(mockObservedElements).map((element) => ({
      isIntersecting,
      target: element,
      boundingClientRect: {} as DOMRectReadOnly,
      intersectionRatio: isIntersecting ? 1 : 0,
      intersectionRect: {} as DOMRectReadOnly,
      rootBounds: null,
      time: Date.now(),
    }));
    mockObserverCallback(entries);
  }
}

function resetMockObserver() {
  mockObserverCallback = null;
  mockObserverOptions = undefined;
  mockObservedElements = new Set();
}

// ============================================
// Test Setup
// ============================================

describe('useLazyChart', () => {
  const originalIntersectionObserver = global.IntersectionObserver;

  beforeEach(() => {
    resetMockObserver();
    global.IntersectionObserver = MockIntersectionObserver as unknown as typeof IntersectionObserver;
  });

  afterEach(() => {
    global.IntersectionObserver = originalIntersectionObserver;
    vi.clearAllMocks();
  });

  // ============================================
  // Basic Functionality Tests
  // ============================================

  it('should return shouldRender as false initially', () => {
    const { result } = renderHook(() => useLazyChart());

    expect(result.current.shouldRender).toBe(false);
    expect(result.current.containerRef).toBeDefined();
    expect(result.current.forceRender).toBeInstanceOf(Function);
  });

  it('should return shouldRender as true when initialValue is true', () => {
    const { result } = renderHook(() =>
      useLazyChart({ initialValue: true })
    );

    expect(result.current.shouldRender).toBe(true);
  });

  // ============================================
  // forceRender Tests
  // ============================================

  it('should set shouldRender to true when forceRender is called', () => {
    const { result } = renderHook(() => useLazyChart());

    expect(result.current.shouldRender).toBe(false);

    act(() => {
      result.current.forceRender();
    });

    expect(result.current.shouldRender).toBe(true);
  });

  // ============================================
  // Fallback Tests
  // ============================================

  it('should render immediately if IntersectionObserver is not supported', () => {
    // Remove IntersectionObserver
    (global as unknown as Record<string, unknown>).IntersectionObserver = undefined;

    // Create a mock element
    const mockElement = document.createElement('div');

    const { result } = renderHook(() => useLazyChart());

    // Manually set the ref (simulating component mount with element)
    act(() => {
      Object.defineProperty(result.current.containerRef, 'current', {
        value: mockElement,
        writable: true,
      });
    });

    // Re-render to trigger useEffect
    const { rerender } = renderHook(() => useLazyChart());
    rerender();

    // Should fallback to rendering immediately
    expect(result.current.shouldRender).toBe(true);

    // Restore
    global.IntersectionObserver = MockIntersectionObserver as unknown as typeof IntersectionObserver;
  });

  // ============================================
  // Options Tests (using wrapper for ref access)
  // ============================================

  it('should observe element when ref is attached', () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };

    const { result } = renderHook(() => useLazyChartWithRef(ref));

    // Observer should be created and observing the element
    expect(mockObservedElements.has(mockElement)).toBe(true);
    expect(result.current.shouldRender).toBe(false);
  });

  it('should set shouldRender to true when element becomes visible', async () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };

    const { result } = renderHook(() => useLazyChartWithRef(ref));

    expect(result.current.shouldRender).toBe(false);

    // Simulate intersection
    act(() => {
      triggerIntersection(true);
    });

    await waitFor(() => {
      expect(result.current.shouldRender).toBe(true);
    });
  });

  it('should pass rootMargin option to IntersectionObserver', () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };
    const customMargin = '100px';

    renderHook(() => useLazyChartWithRef(ref, { rootMargin: customMargin }));

    expect(mockObserverOptions?.rootMargin).toBe(customMargin);
  });

  it('should pass threshold option to IntersectionObserver', () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };
    const customThreshold = 0.5;

    renderHook(() => useLazyChartWithRef(ref, { threshold: customThreshold }));

    expect(mockObserverOptions?.threshold).toBe(customThreshold);
  });

  // ============================================
  // Continuous Observation Tests
  // ============================================

  it('should reset shouldRender when element leaves viewport with once=false', async () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };

    const { result } = renderHook(() => useLazyChartWithRef(ref, { once: false }));

    // Enter viewport
    act(() => {
      triggerIntersection(true);
    });

    await waitFor(() => {
      expect(result.current.shouldRender).toBe(true);
    });

    // Leave viewport
    act(() => {
      triggerIntersection(false);
    });

    await waitFor(() => {
      expect(result.current.shouldRender).toBe(false);
    });
  });

  it('should NOT reset shouldRender when element leaves viewport with once=true (default)', async () => {
    const mockElement = document.createElement('div');
    const ref = { current: mockElement };

    const { result } = renderHook(() => useLazyChartWithRef(ref, { once: true }));

    // Enter viewport
    act(() => {
      triggerIntersection(true);
    });

    await waitFor(() => {
      expect(result.current.shouldRender).toBe(true);
    });

    // Leave viewport - should NOT reset when once=true
    act(() => {
      triggerIntersection(false);
    });

    // Wait a bit to ensure state didn't change
    await new Promise((resolve) => setTimeout(resolve, 50));

    expect(result.current.shouldRender).toBe(true);
  });
});

// ============================================
// useLazyChartWithRef Tests
// ============================================

describe('useLazyChartWithRef', () => {
  const originalIntersectionObserver = global.IntersectionObserver;

  beforeEach(() => {
    resetMockObserver();
    global.IntersectionObserver = MockIntersectionObserver as unknown as typeof IntersectionObserver;
  });

  afterEach(() => {
    global.IntersectionObserver = originalIntersectionObserver;
    vi.clearAllMocks();
  });

  it('should work with external ref', () => {
    const externalRef = { current: document.createElement('div') };

    const { result } = renderHook(() => useLazyChartWithRef(externalRef));

    expect(result.current.shouldRender).toBe(false);
    expect(result.current.forceRender).toBeInstanceOf(Function);
  });

  it('should observe external ref element', () => {
    const mockElement = document.createElement('div');
    const externalRef = { current: mockElement };

    renderHook(() => useLazyChartWithRef(externalRef));

    expect(mockObservedElements.has(mockElement)).toBe(true);
  });

  it('should set shouldRender to true when external ref element becomes visible', async () => {
    const mockElement = document.createElement('div');
    const externalRef = { current: mockElement };

    const { result } = renderHook(() => useLazyChartWithRef(externalRef));

    act(() => {
      triggerIntersection(true);
    });

    await waitFor(() => {
      expect(result.current.shouldRender).toBe(true);
    });
  });

  it('should handle null ref gracefully', () => {
    const externalRef = { current: null };

    const { result } = renderHook(() => useLazyChartWithRef(externalRef as { current: HTMLElement }));

    expect(result.current.shouldRender).toBe(false);
    expect(mockObservedElements.size).toBe(0);
  });

  it('should support forceRender with external ref', () => {
    const externalRef = { current: document.createElement('div') };

    const { result } = renderHook(() => useLazyChartWithRef(externalRef));

    expect(result.current.shouldRender).toBe(false);

    act(() => {
      result.current.forceRender();
    });

    expect(result.current.shouldRender).toBe(true);
  });
});
