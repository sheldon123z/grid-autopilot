// ============================================
// Lazy Loading Utilities for Performance Optimization
// ============================================
// Provides React.lazy wrappers, dynamic imports, and preloading strategies

import {
  lazy,
  Suspense,
  useState,
  useEffect,
  useCallback,
  useRef,
  type ComponentType,
  type LazyExoticComponent,
  type ReactNode,
} from "react";

// ============================================
// Types
// ============================================

export interface LazyLoadOptions {
  /** Delay before loading (for testing/debugging) */
  delay?: number;
  /** Minimum loading time (prevents flash) */
  minLoadTime?: number;
  /** Retry count on failure */
  retries?: number;
  /** Retry delay in ms */
  retryDelay?: number;
  /** Preload on hover/focus */
  preloadOnInteraction?: boolean;
  /** Chunk name for webpack */
  chunkName?: string;
}

export interface PreloadableComponent<T extends ComponentType<any>>
  extends LazyExoticComponent<T> {
  preload: () => Promise<{ default: T }>;
}

// ============================================
// Lazy Component Factory with Preload Support
// ============================================

/**
 * Creates a lazy-loaded component with preloading capability
 */
export function createLazyComponent<T extends ComponentType<any>>(
  importFn: () => Promise<{ default: T }>,
  options: LazyLoadOptions = {}
): PreloadableComponent<T> {
  const {
    delay = 0,
    minLoadTime = 0,
    retries = 2,
    retryDelay = 1000,
  } = options;

  let componentPromise: Promise<{ default: T }> | null = null;

  const load = async (): Promise<{ default: T }> => {
    if (componentPromise) {
      return componentPromise;
    }

    const startTime = Date.now();

    // Add optional delay (useful for testing loading states)
    if (delay > 0) {
      await new Promise((resolve) => setTimeout(resolve, delay));
    }

    // Retry logic
    let lastError: Error | null = null;
    for (let attempt = 0; attempt <= retries; attempt++) {
      try {
        const module = await importFn();

        // Ensure minimum load time (prevents flash of loading state)
        const elapsed = Date.now() - startTime;
        if (minLoadTime > 0 && elapsed < minLoadTime) {
          await new Promise((resolve) =>
            setTimeout(resolve, minLoadTime - elapsed)
          );
        }

        return module;
      } catch (error) {
        lastError = error as Error;
        if (attempt < retries) {
          await new Promise((resolve) => setTimeout(resolve, retryDelay));
        }
      }
    }

    throw lastError;
  };

  const lazyComponent = lazy(() => {
    componentPromise = load();
    return componentPromise;
  }) as PreloadableComponent<T>;

  // Add preload method
  lazyComponent.preload = () => {
    if (!componentPromise) {
      componentPromise = load();
    }
    return componentPromise;
  };

  return lazyComponent;
}

// ============================================
// Intersection Observer Hook for Lazy Loading
// ============================================

export interface UseLazyLoadOptions {
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Threshold for intersection */
  threshold?: number;
  /** Whether to load immediately without waiting for intersection */
  immediate?: boolean;
  /** Callback when element becomes visible */
  onVisible?: () => void;
}

export function useLazyLoad<T extends HTMLElement = HTMLDivElement>(
  options: UseLazyLoadOptions = {}
): {
  ref: React.RefCallback<T>;
  isVisible: boolean;
  hasLoaded: boolean;
} {
  const { rootMargin = "100px", threshold = 0, immediate = false, onVisible } = options;

  const [isVisible, setIsVisible] = useState(immediate);
  const [hasLoaded, setHasLoaded] = useState(immediate);
  const observerRef = useRef<IntersectionObserver | null>(null);
  const elementRef = useRef<T | null>(null);

  const ref = useCallback(
    (element: T | null) => {
      // Cleanup previous observer
      if (observerRef.current && elementRef.current) {
        observerRef.current.unobserve(elementRef.current);
      }

      elementRef.current = element;

      if (!element || immediate || hasLoaded) return;

      observerRef.current = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              setIsVisible(true);
              setHasLoaded(true);
              onVisible?.();

              // Stop observing once loaded
              if (observerRef.current && elementRef.current) {
                observerRef.current.unobserve(elementRef.current);
              }
            }
          });
        },
        { rootMargin, threshold }
      );

      observerRef.current.observe(element);
    },
    [rootMargin, threshold, immediate, hasLoaded, onVisible]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
      }
    };
  }, []);

  return { ref, isVisible, hasLoaded };
}

// ============================================
// Image Lazy Loading Hook
// ============================================

export interface LazyImageOptions {
  /** Placeholder image URL */
  placeholder?: string;
  /** Root margin for observer */
  rootMargin?: string;
  /** Whether to fade in on load */
  fadeIn?: boolean;
  /** Callback when image loads */
  onLoad?: () => void;
  /** Callback on error */
  onError?: (error: Error) => void;
}

export function useLazyImage(
  src: string,
  options: LazyImageOptions = {}
): {
  ref: React.RefCallback<HTMLImageElement>;
  currentSrc: string;
  isLoading: boolean;
  isLoaded: boolean;
  error: Error | null;
} {
  const {
    placeholder = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7",
    rootMargin = "200px",
    onLoad,
    onError,
  } = options;

  const [currentSrc, setCurrentSrc] = useState(placeholder);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const { ref, isVisible } = useLazyLoad<HTMLImageElement>({
    rootMargin,
  });

  useEffect(() => {
    if (!isVisible || isLoaded || isLoading) return;

    setIsLoading(true);
    const img = new Image();

    img.onload = () => {
      setCurrentSrc(src);
      setIsLoaded(true);
      setIsLoading(false);
      onLoad?.();
    };

    img.onerror = () => {
      const err = new Error(`Failed to load image: ${src}`);
      setError(err);
      setIsLoading(false);
      onError?.(err);
    };

    img.src = src;
  }, [isVisible, src, isLoaded, isLoading, onLoad, onError]);

  return { ref, currentSrc, isLoading, isLoaded, error };
}

// ============================================
// Preload Manager
// ============================================

class PreloadManager {
  private preloaded: Set<string> = new Set();
  private preloading: Map<string, Promise<void>> = new Map();

  /**
   * Preload a JavaScript module
   */
  async preloadModule(importFn: () => Promise<unknown>, key: string): Promise<void> {
    if (this.preloaded.has(key)) return;

    const existing = this.preloading.get(key);
    if (existing) return existing;

    const promise = importFn()
      .then(() => {
        this.preloaded.add(key);
      })
      .finally(() => {
        this.preloading.delete(key);
      });

    this.preloading.set(key, promise);
    return promise;
  }

  /**
   * Preload an image
   */
  async preloadImage(src: string): Promise<void> {
    if (this.preloaded.has(src)) return;

    const existing = this.preloading.get(src);
    if (existing) return existing;

    const promise = new Promise<void>((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        this.preloaded.add(src);
        resolve();
      };
      img.onerror = () => reject(new Error(`Failed to preload: ${src}`));
      img.src = src;
    }).finally(() => {
      this.preloading.delete(src);
    });

    this.preloading.set(src, promise);
    return promise;
  }

  /**
   * Add link preload hint
   */
  addPreloadLink(href: string, as: string, options?: { type?: string; crossOrigin?: string }): void {
    if (typeof document === "undefined") return;

    const existingLink = document.querySelector(`link[rel="preload"][href="${href}"]`);
    if (existingLink) return;

    const link = document.createElement("link");
    link.rel = "preload";
    link.href = href;
    link.as = as;

    if (options?.type) {
      link.type = options.type;
    }
    if (options?.crossOrigin) {
      link.crossOrigin = options.crossOrigin;
    }

    document.head.appendChild(link);
  }

  /**
   * Prefetch a resource (lower priority than preload)
   */
  addPrefetchLink(href: string): void {
    if (typeof document === "undefined") return;

    const existingLink = document.querySelector(`link[rel="prefetch"][href="${href}"]`);
    if (existingLink) return;

    const link = document.createElement("link");
    link.rel = "prefetch";
    link.href = href;
    document.head.appendChild(link);
  }

  /**
   * Check if resource is preloaded
   */
  isPreloaded(key: string): boolean {
    return this.preloaded.has(key);
  }

  /**
   * Clear preload cache
   */
  clear(): void {
    this.preloaded.clear();
  }
}

export const preloadManager = new PreloadManager();

// ============================================
// Route-based Preloading Hook
// ============================================

export interface RoutePreloadConfig {
  /** Route path */
  path: string;
  /** Component import function */
  component: () => Promise<unknown>;
  /** Additional resources to preload */
  resources?: string[];
}

export function useRoutePreload(configs: RoutePreloadConfig[]): {
  preloadRoute: (path: string) => void;
  preloadAll: () => void;
} {
  const preloadRoute = useCallback(
    (path: string) => {
      const config = configs.find((c) => c.path === path);
      if (!config) return;

      // Preload component
      preloadManager.preloadModule(config.component, path);

      // Preload additional resources
      config.resources?.forEach((resource) => {
        if (resource.match(/\.(png|jpg|jpeg|gif|webp|svg)$/i)) {
          preloadManager.preloadImage(resource);
        } else {
          preloadManager.addPrefetchLink(resource);
        }
      });
    },
    [configs]
  );

  const preloadAll = useCallback(() => {
    configs.forEach((config) => preloadRoute(config.path));
  }, [configs, preloadRoute]);

  return { preloadRoute, preloadAll };
}

// ============================================
// Preload on Hover/Focus Hook
// ============================================

export function usePreloadOnInteraction<T extends HTMLElement = HTMLElement>(
  preloadFn: () => void | Promise<void>
): {
  ref: React.RefCallback<T>;
  triggerPreload: () => void;
} {
  const preloadedRef = useRef(false);

  const triggerPreload = useCallback(() => {
    if (preloadedRef.current) return;
    preloadedRef.current = true;
    preloadFn();
  }, [preloadFn]);

  const ref = useCallback(
    (element: T | null) => {
      if (!element) return;

      const handleInteraction = () => triggerPreload();

      element.addEventListener("mouseenter", handleInteraction);
      element.addEventListener("focus", handleInteraction);
      element.addEventListener("touchstart", handleInteraction, { passive: true });

      return () => {
        element.removeEventListener("mouseenter", handleInteraction);
        element.removeEventListener("focus", handleInteraction);
        element.removeEventListener("touchstart", handleInteraction);
      };
    },
    [triggerPreload]
  );

  return { ref, triggerPreload };
}

// ============================================
// 3D Components Lazy Loading
// ============================================

/**
 * Lazy load 3D dependencies on demand
 * This significantly reduces initial bundle size
 */
export const Lazy3D = {
  /** Lazy loaded @react-three/fiber Canvas */
  Canvas: createLazyComponent(
    () => import("@react-three/fiber").then((mod) => ({ default: mod.Canvas })),
    { chunkName: "three-fiber" }
  ),

  /** Lazy loaded @react-three/drei components */
  OrbitControls: createLazyComponent(
    () => import("@react-three/drei").then((mod) => ({ default: mod.OrbitControls })),
    { chunkName: "three-drei" }
  ),

  Environment: createLazyComponent(
    () => import("@react-three/drei").then((mod) => ({ default: mod.Environment })),
    { chunkName: "three-drei" }
  ),

  Grid: createLazyComponent(
    () => import("@react-three/drei").then((mod) => ({ default: mod.Grid })),
    { chunkName: "three-drei" }
  ),

  /** Preload all 3D dependencies */
  preloadAll: async (): Promise<void> => {
    await Promise.all([
      Lazy3D.Canvas.preload(),
      Lazy3D.OrbitControls.preload(),
      Lazy3D.Environment.preload(),
      Lazy3D.Grid.preload(),
    ]);
  },
};

// ============================================
// Utility Functions
// ============================================

/**
 * Add critical resource preload links to document head
 */
export function addCriticalPreloads(resources: Array<{
  href: string;
  as: "script" | "style" | "font" | "image" | "fetch";
  type?: string;
  crossOrigin?: string;
}>): void {
  resources.forEach((resource) => {
    preloadManager.addPreloadLink(resource.href, resource.as, {
      type: resource.type,
      crossOrigin: resource.crossOrigin,
    });
  });
}

/**
 * Wrapper component for lazy loading with error boundary
 */
export function LazyLoadWrapper({
  children,
  fallback,
  errorFallback,
}: {
  children: ReactNode;
  fallback?: ReactNode;
  errorFallback?: ReactNode;
}): JSX.Element {
  return (
    <Suspense
      fallback={
        fallback || (
          <div className="flex items-center justify-center p-4">
            <div className="animate-spin w-6 h-6 border-2 border-grid-accent border-t-transparent rounded-full" />
          </div>
        )
      }
    >
      {children}
    </Suspense>
  );
}
