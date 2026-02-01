/**
 * RequestCache - 请求去重和缓存
 *
 * 提供请求去重（防止重复请求）和响应缓存功能，
 * 减少不必要的网络请求，提升性能。
 */

// ============================================
// Types
// ============================================

export interface CacheEntry<T> {
  /** Cached data */
  data: T;
  /** Timestamp when cached */
  cachedAt: number;
  /** Time-to-live in ms */
  ttl: number;
  /** ETag for conditional requests */
  etag?: string;
}

export interface RequestCacheOptions {
  /** Default TTL in ms (default: 5 minutes) */
  defaultTtl?: number;
  /** Maximum cache size (default: 100) */
  maxSize?: number;
  /** Enable request deduplication (default: true) */
  deduplication?: boolean;
  /** Custom key generator */
  keyGenerator?: (url: string, options?: RequestInit) => string;
}

export interface CachedFetchOptions extends RequestInit {
  /** TTL for this specific request */
  ttl?: number;
  /** Force refresh (bypass cache) */
  forceRefresh?: boolean;
  /** Use stale-while-revalidate strategy */
  staleWhileRevalidate?: boolean;
  /** Skip cache entirely */
  skipCache?: boolean;
}

export interface CacheStats {
  /** Number of cache hits */
  hits: number;
  /** Number of cache misses */
  misses: number;
  /** Number of deduplicated requests */
  deduplicated: number;
  /** Current cache size */
  size: number;
  /** Hit rate percentage */
  hitRate: number;
}

// ============================================
// Request Cache Class
// ============================================

/**
 * Request cache with deduplication support
 *
 * @example
 * ```ts
 * const cache = new RequestCache({ defaultTtl: 60000 });
 *
 * // Cached fetch
 * const data = await cache.fetch('/api/users');
 *
 * // Force refresh
 * const freshData = await cache.fetch('/api/users', { forceRefresh: true });
 *
 * // Custom TTL
 * const shortLived = await cache.fetch('/api/status', { ttl: 5000 });
 * ```
 */
export class RequestCache {
  private cache: Map<string, CacheEntry<unknown>> = new Map();
  private pendingRequests: Map<string, Promise<unknown>> = new Map();
  private options: Required<Omit<RequestCacheOptions, "keyGenerator">> & Pick<RequestCacheOptions, "keyGenerator">;
  private stats: CacheStats = {
    hits: 0,
    misses: 0,
    deduplicated: 0,
    size: 0,
    hitRate: 0,
  };

  constructor(options: RequestCacheOptions = {}) {
    this.options = {
      defaultTtl: options.defaultTtl ?? 5 * 60 * 1000, // 5 minutes
      maxSize: options.maxSize ?? 100,
      deduplication: options.deduplication ?? true,
      keyGenerator: options.keyGenerator,
    };
  }

  /**
   * Generate cache key for a request
   */
  private generateKey(url: string, options?: RequestInit): string {
    if (this.options.keyGenerator) {
      return this.options.keyGenerator(url, options);
    }

    const method = options?.method?.toUpperCase() || "GET";
    const body = options?.body ? JSON.stringify(options.body) : "";
    return `${method}:${url}:${body}`;
  }

  /**
   * Check if cache entry is valid
   */
  private isValid<T>(entry: CacheEntry<T>): boolean {
    return Date.now() - entry.cachedAt < entry.ttl;
  }

  /**
   * Evict oldest entries if cache is full
   */
  private evictIfNeeded(): void {
    if (this.cache.size >= this.options.maxSize) {
      // Remove oldest entries (first 20%)
      const toRemove = Math.ceil(this.options.maxSize * 0.2);
      const keys = Array.from(this.cache.keys()).slice(0, toRemove);
      keys.forEach((key) => this.cache.delete(key));
    }
    this.stats.size = this.cache.size;
  }

  /**
   * Update hit rate statistic
   */
  private updateHitRate(): void {
    const total = this.stats.hits + this.stats.misses;
    this.stats.hitRate = total > 0 ? (this.stats.hits / total) * 100 : 0;
  }

  /**
   * Fetch with caching and deduplication
   */
  async fetch<T>(url: string, options: CachedFetchOptions = {}): Promise<T> {
    const {
      ttl = this.options.defaultTtl,
      forceRefresh = false,
      staleWhileRevalidate = false,
      skipCache = false,
      ...fetchOptions
    } = options;

    // Skip cache for non-GET requests by default
    const method = fetchOptions.method?.toUpperCase() || "GET";
    if (method !== "GET" || skipCache) {
      const response = await fetch(url, fetchOptions);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      return response.json();
    }

    const key = this.generateKey(url, fetchOptions);

    // Check cache (unless force refresh)
    if (!forceRefresh) {
      const cached = this.cache.get(key) as CacheEntry<T> | undefined;
      if (cached && this.isValid(cached)) {
        this.stats.hits++;
        this.updateHitRate();
        return cached.data;
      }

      // Stale-while-revalidate: return stale data and refresh in background
      if (staleWhileRevalidate && cached) {
        this.stats.hits++;
        this.updateHitRate();
        // Refresh in background
        this.refreshInBackground(url, key, ttl, fetchOptions);
        return cached.data;
      }
    }

    this.stats.misses++;
    this.updateHitRate();

    // Check for pending request (deduplication)
    if (this.options.deduplication) {
      const pending = this.pendingRequests.get(key);
      if (pending) {
        this.stats.deduplicated++;
        return pending as Promise<T>;
      }
    }

    // Make the request
    const requestPromise = this.executeRequest<T>(url, key, ttl, fetchOptions);

    // Store as pending for deduplication
    if (this.options.deduplication) {
      this.pendingRequests.set(key, requestPromise);
    }

    try {
      return await requestPromise;
    } finally {
      this.pendingRequests.delete(key);
    }
  }

  /**
   * Execute the actual fetch request
   */
  private async executeRequest<T>(
    url: string,
    key: string,
    ttl: number,
    fetchOptions: RequestInit
  ): Promise<T> {
    const response = await fetch(url, fetchOptions);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const data = await response.json();
    const etag = response.headers.get("ETag") || undefined;

    // Cache the response
    this.evictIfNeeded();
    this.cache.set(key, {
      data,
      cachedAt: Date.now(),
      ttl,
      etag,
    });
    this.stats.size = this.cache.size;

    return data;
  }

  /**
   * Refresh cache in background (for stale-while-revalidate)
   */
  private async refreshInBackground(
    url: string,
    key: string,
    ttl: number,
    fetchOptions: RequestInit
  ): Promise<void> {
    try {
      await this.executeRequest(url, key, ttl, fetchOptions);
    } catch (error) {
      // Silently fail background refresh
      console.warn("[RequestCache] Background refresh failed:", error);
    }
  }

  /**
   * Prefetch a URL into cache
   */
  async prefetch(url: string, options: CachedFetchOptions = {}): Promise<void> {
    const key = this.generateKey(url, options);
    if (!this.cache.has(key)) {
      await this.fetch(url, options);
    }
  }

  /**
   * Invalidate cache entry
   */
  invalidate(url: string, options?: RequestInit): void {
    const key = this.generateKey(url, options);
    this.cache.delete(key);
    this.stats.size = this.cache.size;
  }

  /**
   * Invalidate all entries matching a pattern
   */
  invalidatePattern(pattern: RegExp): number {
    let count = 0;
    for (const key of this.cache.keys()) {
      if (pattern.test(key)) {
        this.cache.delete(key);
        count++;
      }
    }
    this.stats.size = this.cache.size;
    return count;
  }

  /**
   * Clear all cache entries
   */
  clear(): void {
    this.cache.clear();
    this.pendingRequests.clear();
    this.stats.size = 0;
  }

  /**
   * Get cache statistics
   */
  getStats(): CacheStats {
    return { ...this.stats };
  }

  /**
   * Check if URL is cached
   */
  has(url: string, options?: RequestInit): boolean {
    const key = this.generateKey(url, options);
    const entry = this.cache.get(key);
    return entry !== undefined && this.isValid(entry);
  }

  /**
   * Get cached value without fetching
   */
  get<T>(url: string, options?: RequestInit): T | null {
    const key = this.generateKey(url, options);
    const entry = this.cache.get(key) as CacheEntry<T> | undefined;
    if (entry && this.isValid(entry)) {
      return entry.data;
    }
    return null;
  }

  /**
   * Manually set a cache entry
   */
  set<T>(url: string, data: T, options?: RequestInit & { ttl?: number }): void {
    const key = this.generateKey(url, options);
    this.evictIfNeeded();
    this.cache.set(key, {
      data,
      cachedAt: Date.now(),
      ttl: options?.ttl ?? this.options.defaultTtl,
    });
    this.stats.size = this.cache.size;
  }
}

// ============================================
// Singleton Instance
// ============================================

export const requestCache = new RequestCache();

// ============================================
// React Hook
// ============================================

import { useCallback, useEffect, useState } from "react";

export interface UseCachedFetchOptions<T> extends CachedFetchOptions {
  /** Whether to fetch immediately */
  immediate?: boolean;
  /** Dependencies that trigger refetch */
  deps?: unknown[];
  /** Transform response data */
  transform?: (data: unknown) => T;
  /** Fallback data while loading */
  fallback?: T;
}

export interface UseCachedFetchResult<T> {
  /** Fetched data */
  data: T | null;
  /** Loading state */
  isLoading: boolean;
  /** Error if any */
  error: Error | null;
  /** Whether data is from cache */
  isCached: boolean;
  /** Refetch data */
  refetch: (forceRefresh?: boolean) => Promise<void>;
  /** Invalidate cache for this URL */
  invalidate: () => void;
}

/**
 * Hook for cached data fetching
 *
 * @example
 * ```tsx
 * function UserProfile({ userId }) {
 *   const { data, isLoading, error, refetch } = useCachedFetch<User>(
 *     `/api/users/${userId}`,
 *     { ttl: 60000, immediate: true, deps: [userId] }
 *   );
 *
 *   if (isLoading) return <Loading />;
 *   if (error) return <Error message={error.message} />;
 *
 *   return <Profile user={data} onRefresh={() => refetch(true)} />;
 * }
 * ```
 */
export function useCachedFetch<T>(
  url: string,
  options: UseCachedFetchOptions<T> = {}
): UseCachedFetchResult<T> {
  const {
    immediate = true,
    deps = [],
    transform,
    fallback = null,
    ...fetchOptions
  } = options;

  const [data, setData] = useState<T | null>(fallback);
  const [isLoading, setIsLoading] = useState(immediate);
  const [error, setError] = useState<Error | null>(null);
  const [isCached, setIsCached] = useState(false);

  const fetchData = useCallback(
    async (forceRefresh = false) => {
      setIsLoading(true);
      setError(null);

      // Check cache first
      if (!forceRefresh) {
        const cached = requestCache.get<T>(url);
        if (cached !== null) {
          setData(transform ? transform(cached) : cached);
          setIsCached(true);
          setIsLoading(false);
          return;
        }
      }

      try {
        const result = await requestCache.fetch<T>(url, {
          ...fetchOptions,
          forceRefresh,
        });
        setData(transform ? transform(result) : result);
        setIsCached(false);
      } catch (err) {
        setError(err instanceof Error ? err : new Error(String(err)));
      } finally {
        setIsLoading(false);
      }
    },
    [url, transform, ...Object.values(fetchOptions)]
  );

  const refetch = useCallback(
    async (forceRefresh = true) => {
      await fetchData(forceRefresh);
    },
    [fetchData]
  );

  const invalidate = useCallback(() => {
    requestCache.invalidate(url);
  }, [url]);

  // Initial fetch
  useEffect(() => {
    if (immediate) {
      fetchData();
    }
  }, [url, ...deps]);

  return {
    data,
    isLoading,
    error,
    isCached,
    refetch,
    invalidate,
  };
}

export default RequestCache;
