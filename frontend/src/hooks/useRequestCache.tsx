// ============================================
// Request Cache Hook with SWR Pattern
// ============================================
// Implements request caching, deduplication, and Stale-While-Revalidate

import { useState, useEffect, useCallback, useRef, useMemo } from "react";

// ============================================
// Types
// ============================================

export interface CacheEntry<T> {
  data: T;
  timestamp: number;
  expiresAt: number;
  isStale: boolean;
}

export interface RequestCacheOptions {
  /** Time-to-live in milliseconds (default: 5 minutes) */
  ttl?: number;
  /** Stale time in milliseconds - data is fresh until this time (default: 30 seconds) */
  staleTime?: number;
  /** Whether to deduplicate concurrent requests (default: true) */
  deduplicate?: boolean;
  /** Whether to enable SWR - return stale data while revalidating (default: true) */
  swr?: boolean;
  /** Custom cache key generator */
  cacheKey?: string;
  /** Called when data is fetched from cache */
  onCacheHit?: (data: CacheEntry<unknown>) => void;
  /** Called when data is fetched from network */
  onCacheMiss?: () => void;
}

export interface UseRequestCacheResult<T> {
  /** The cached/fetched data */
  data: T | null;
  /** Error if fetch failed */
  error: Error | null;
  /** Whether data is being fetched */
  isLoading: boolean;
  /** Whether data is stale and being revalidated */
  isValidating: boolean;
  /** Whether data is from cache */
  isFromCache: boolean;
  /** Manually refetch data */
  refetch: () => Promise<void>;
  /** Invalidate the cache entry */
  invalidate: () => void;
  /** Mutate the cached data locally */
  mutate: (data: T | ((prev: T | null) => T)) => void;
}

// ============================================
// Global Cache Store
// ============================================

class CacheStore {
  private cache: Map<string, CacheEntry<unknown>> = new Map();
  private pendingRequests: Map<string, Promise<unknown>> = new Map();
  private subscribers: Map<string, Set<() => void>> = new Map();

  get<T>(key: string): CacheEntry<T> | undefined {
    const entry = this.cache.get(key);
    if (!entry) return undefined;

    // Check if expired
    if (Date.now() > entry.expiresAt) {
      this.cache.delete(key);
      return undefined;
    }

    return entry as CacheEntry<T>;
  }

  set<T>(key: string, data: T, ttl: number, staleTime: number): void {
    const now = Date.now();
    const entry: CacheEntry<T> = {
      data,
      timestamp: now,
      expiresAt: now + ttl,
      isStale: false,
    };
    this.cache.set(key, entry);

    // Mark as stale after staleTime
    if (staleTime < ttl) {
      setTimeout(() => {
        const cached = this.cache.get(key);
        if (cached && cached.timestamp === now) {
          cached.isStale = true;
          this.notifySubscribers(key);
        }
      }, staleTime);
    }

    this.notifySubscribers(key);
  }

  invalidate(key: string): void {
    this.cache.delete(key);
    this.notifySubscribers(key);
  }

  invalidatePattern(pattern: RegExp): void {
    for (const key of this.cache.keys()) {
      if (pattern.test(key)) {
        this.cache.delete(key);
        this.notifySubscribers(key);
      }
    }
  }

  getPendingRequest<T>(key: string): Promise<T> | undefined {
    return this.pendingRequests.get(key) as Promise<T> | undefined;
  }

  setPendingRequest<T>(key: string, promise: Promise<T>): void {
    this.pendingRequests.set(key, promise);
    promise.finally(() => {
      // Only delete if it's the same promise (prevent race conditions)
      if (this.pendingRequests.get(key) === promise) {
        this.pendingRequests.delete(key);
      }
    });
  }

  subscribe(key: string, callback: () => void): () => void {
    if (!this.subscribers.has(key)) {
      this.subscribers.set(key, new Set());
    }
    this.subscribers.get(key)!.add(callback);

    return () => {
      this.subscribers.get(key)?.delete(callback);
    };
  }

  private notifySubscribers(key: string): void {
    this.subscribers.get(key)?.forEach((cb) => cb());
  }

  clear(): void {
    this.cache.clear();
    this.pendingRequests.clear();
  }

  getStats(): { entries: number; pending: number; size: number } {
    let size = 0;
    for (const entry of this.cache.values()) {
      size += JSON.stringify(entry.data).length;
    }
    return {
      entries: this.cache.size,
      pending: this.pendingRequests.size,
      size,
    };
  }
}

// Global singleton cache store
export const globalCache = new CacheStore();

// ============================================
// Cache Key Generator
// ============================================

export function generateCacheKey(
  url: string,
  params?: Record<string, unknown>
): string {
  if (!params || Object.keys(params).length === 0) {
    return url;
  }

  const sortedParams = Object.keys(params)
    .sort()
    .map((key) => `${key}=${JSON.stringify(params[key])}`)
    .join("&");

  return `${url}?${sortedParams}`;
}

// ============================================
// Main Hook: useRequestCache
// ============================================

const DEFAULT_TTL = 5 * 60 * 1000; // 5 minutes
const DEFAULT_STALE_TIME = 30 * 1000; // 30 seconds

export function useRequestCache<T>(
  fetcher: () => Promise<T>,
  key: string,
  options: RequestCacheOptions = {}
): UseRequestCacheResult<T> {
  const {
    ttl = DEFAULT_TTL,
    staleTime = DEFAULT_STALE_TIME,
    deduplicate = true,
    swr = true,
    cacheKey = key,
    onCacheHit,
    onCacheMiss,
  } = options;

  const [data, setData] = useState<T | null>(() => {
    const cached = globalCache.get<T>(cacheKey);
    return cached?.data ?? null;
  });
  const [error, setError] = useState<Error | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [isFromCache, setIsFromCache] = useState(false);

  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const fetchData = useCallback(
    async (force = false) => {
      const cached = globalCache.get<T>(cacheKey);

      // Return fresh cached data without revalidating
      if (cached && !cached.isStale && !force) {
        setData(cached.data);
        setIsFromCache(true);
        onCacheHit?.(cached);
        return;
      }

      // SWR: Return stale data immediately while revalidating
      if (cached && swr && !force) {
        setData(cached.data);
        setIsFromCache(true);
        setIsValidating(true);
      } else {
        setIsLoading(true);
      }

      // Deduplicate: Reuse pending request
      if (deduplicate) {
        const pending = globalCache.getPendingRequest<T>(cacheKey);
        if (pending) {
          try {
            const result = await pending;
            setData(result);
            setIsFromCache(false);
            setError(null);
          } catch (err) {
            setError(err as Error);
          } finally {
            setIsLoading(false);
            setIsValidating(false);
          }
          return;
        }
      }

      // Fetch fresh data
      onCacheMiss?.();
      const fetchPromise = fetcherRef.current();

      if (deduplicate) {
        globalCache.setPendingRequest(cacheKey, fetchPromise);
      }

      try {
        const result = await fetchPromise;
        globalCache.set(cacheKey, result, ttl, staleTime);
        setData(result);
        setIsFromCache(false);
        setError(null);
      } catch (err) {
        setError(err as Error);
        // Keep stale data on error if SWR is enabled
        if (!swr || !cached) {
          setData(null);
        }
      } finally {
        setIsLoading(false);
        setIsValidating(false);
      }
    },
    [cacheKey, ttl, staleTime, deduplicate, swr, onCacheHit, onCacheMiss]
  );

  const refetch = useCallback(async () => {
    await fetchData(true);
  }, [fetchData]);

  const invalidate = useCallback(() => {
    globalCache.invalidate(cacheKey);
    setData(null);
    setIsFromCache(false);
  }, [cacheKey]);

  const mutate = useCallback(
    (newData: T | ((prev: T | null) => T)) => {
      const resolvedData =
        typeof newData === "function"
          ? (newData as (prev: T | null) => T)(data)
          : newData;
      setData(resolvedData);
      globalCache.set(cacheKey, resolvedData, ttl, staleTime);
    },
    [cacheKey, data, ttl, staleTime]
  );

  // Initial fetch
  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Subscribe to cache changes
  useEffect(() => {
    return globalCache.subscribe(cacheKey, () => {
      const cached = globalCache.get<T>(cacheKey);
      if (cached) {
        setData(cached.data);
      }
    });
  }, [cacheKey]);

  return {
    data,
    error,
    isLoading,
    isValidating,
    isFromCache,
    refetch,
    invalidate,
    mutate,
  };
}

// ============================================
// Helper Hook: useCachedQuery
// ============================================

export interface CachedQueryOptions<T> extends RequestCacheOptions {
  /** Fetch immediately on mount (default: true) */
  immediate?: boolean;
  /** Refetch on window focus (default: false) */
  refetchOnFocus?: boolean;
  /** Refetch interval in milliseconds (default: none) */
  refetchInterval?: number;
  /** Transform response data */
  transform?: (data: T) => T;
}

export function useCachedQuery<T>(
  url: string,
  fetchFn: (url: string) => Promise<T>,
  options: CachedQueryOptions<T> = {}
): UseRequestCacheResult<T> & { url: string } {
  const {
    immediate = true,
    refetchOnFocus = false,
    refetchInterval,
    transform,
    ...cacheOptions
  } = options;

  const fetcher = useCallback(async () => {
    const result = await fetchFn(url);
    return transform ? transform(result) : result;
  }, [url, fetchFn, transform]);

  const result = useRequestCache<T>(fetcher, url, cacheOptions);

  // Refetch on window focus
  useEffect(() => {
    if (!refetchOnFocus) return;

    const handleFocus = () => {
      result.refetch();
    };

    window.addEventListener("focus", handleFocus);
    return () => window.removeEventListener("focus", handleFocus);
  }, [refetchOnFocus, result]);

  // Refetch interval
  useEffect(() => {
    if (!refetchInterval) return;

    const interval = setInterval(() => {
      result.refetch();
    }, refetchInterval);

    return () => clearInterval(interval);
  }, [refetchInterval, result]);

  // Skip initial fetch if immediate is false
  useEffect(() => {
    if (!immediate) {
      result.invalidate();
    }
  }, [immediate]); // eslint-disable-line react-hooks/exhaustive-deps

  return { ...result, url };
}

// ============================================
// Helper Hook: useDedupedRequest
// ============================================

/**
 * Hook for deduplicating requests without caching
 * Useful for POST/PUT/DELETE operations
 */
export function useDedupedRequest<T, P = void>(
  requestFn: (params: P) => Promise<T>,
  keyFn: (params: P) => string
): {
  execute: (params: P) => Promise<T>;
  isLoading: boolean;
  error: Error | null;
} {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const pendingRef = useRef<Map<string, Promise<T>>>(new Map());

  const execute = useCallback(
    async (params: P): Promise<T> => {
      const key = keyFn(params);

      // Reuse pending request
      const pending = pendingRef.current.get(key);
      if (pending) {
        return pending;
      }

      setIsLoading(true);
      setError(null);

      const promise = requestFn(params);
      pendingRef.current.set(key, promise);

      try {
        const result = await promise;
        return result;
      } catch (err) {
        setError(err as Error);
        throw err;
      } finally {
        pendingRef.current.delete(key);
        setIsLoading(false);
      }
    },
    [requestFn, keyFn]
  );

  return { execute, isLoading, error };
}

// ============================================
// Cache Management Utilities
// ============================================

/**
 * Prefetch data into cache
 */
export async function prefetch<T>(
  key: string,
  fetcher: () => Promise<T>,
  options: { ttl?: number; staleTime?: number } = {}
): Promise<void> {
  const { ttl = DEFAULT_TTL, staleTime = DEFAULT_STALE_TIME } = options;

  // Check if already cached and fresh
  const cached = globalCache.get<T>(key);
  if (cached && !cached.isStale) {
    return;
  }

  // Check if already fetching
  if (globalCache.getPendingRequest(key)) {
    return;
  }

  const promise = fetcher();
  globalCache.setPendingRequest(key, promise);

  try {
    const data = await promise;
    globalCache.set(key, data, ttl, staleTime);
  } catch (error) {
    console.warn(`Prefetch failed for key: ${key}`, error);
  }
}

/**
 * Invalidate cache entries matching a pattern
 */
export function invalidateCache(pattern: string | RegExp): void {
  if (typeof pattern === "string") {
    globalCache.invalidate(pattern);
  } else {
    globalCache.invalidatePattern(pattern);
  }
}

/**
 * Clear entire cache
 */
export function clearCache(): void {
  globalCache.clear();
}

/**
 * Get cache statistics
 */
export function getCacheStats(): {
  entries: number;
  pending: number;
  size: number;
} {
  return globalCache.getStats();
}

// ============================================
// React Context for Cache Configuration
// ============================================

import { createContext, useContext, type ReactNode } from "react";

interface CacheConfig {
  defaultTTL: number;
  defaultStaleTime: number;
  enableSWR: boolean;
  enableDeduplication: boolean;
}

const CacheConfigContext = createContext<CacheConfig>({
  defaultTTL: DEFAULT_TTL,
  defaultStaleTime: DEFAULT_STALE_TIME,
  enableSWR: true,
  enableDeduplication: true,
});

export function CacheProvider({
  children,
  config,
}: {
  children: ReactNode;
  config?: Partial<CacheConfig>;
}): JSX.Element {
  const value = useMemo<CacheConfig>(
    () => ({
      defaultTTL: config?.defaultTTL ?? DEFAULT_TTL,
      defaultStaleTime: config?.defaultStaleTime ?? DEFAULT_STALE_TIME,
      enableSWR: config?.enableSWR ?? true,
      enableDeduplication: config?.enableDeduplication ?? true,
    }),
    [config]
  );

  return (
    <CacheConfigContext.Provider value={value}>
      {children}
    </CacheConfigContext.Provider>
  );
}

export function useCacheConfig(): CacheConfig {
  return useContext(CacheConfigContext);
}
