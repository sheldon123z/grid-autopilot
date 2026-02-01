/**
 * Height Cache - Dynamic height measurement and caching for virtual lists
 *
 * Features:
 * - Persistent height caching across re-renders
 * - Content-based cache invalidation
 * - Memory-efficient LRU eviction
 * - Batch measurement support
 */

// ============ Types ============

export interface HeightCacheEntry {
  /** Measured height in pixels */
  height: number;
  /** Content hash for invalidation */
  contentHash: string;
  /** Last access timestamp */
  lastAccess: number;
}

export interface HeightCacheOptions {
  /** Maximum number of entries to cache */
  maxSize?: number;
  /** Default height for unmeasured items */
  defaultHeight?: number;
  /** Time-to-live in milliseconds (0 = no expiry) */
  ttl?: number;
}

export interface HeightCacheStats {
  /** Number of cache hits */
  hits: number;
  /** Number of cache misses */
  misses: number;
  /** Current cache size */
  size: number;
  /** Hit rate percentage */
  hitRate: number;
}

// ============ Constants ============

const DEFAULT_MAX_SIZE = 500;
const DEFAULT_HEIGHT = 80;
const DEFAULT_TTL = 0; // No expiry by default

// ============ Utility Functions ============

/**
 * Generate a simple hash from content string
 */
function hashContent(content: string): string {
  let hash = 0;
  for (let i = 0; i < content.length; i++) {
    const char = content.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash; // Convert to 32-bit integer
  }
  return hash.toString(36);
}

// ============ Height Cache Class ============

/**
 * LRU-based height cache for virtual list items
 */
export class HeightCache {
  private cache: Map<string, HeightCacheEntry>;
  private maxSize: number;
  private defaultHeight: number;
  private ttl: number;
  private stats: { hits: number; misses: number };

  constructor(options: HeightCacheOptions = {}) {
    this.cache = new Map();
    this.maxSize = options.maxSize ?? DEFAULT_MAX_SIZE;
    this.defaultHeight = options.defaultHeight ?? DEFAULT_HEIGHT;
    this.ttl = options.ttl ?? DEFAULT_TTL;
    this.stats = { hits: 0, misses: 0 };
  }

  /**
   * Get cached height for an item
   */
  get(key: string, content?: string): number | undefined {
    const entry = this.cache.get(key);

    if (!entry) {
      this.stats.misses++;
      return undefined;
    }

    // Check TTL
    if (this.ttl > 0 && Date.now() - entry.lastAccess > this.ttl) {
      this.cache.delete(key);
      this.stats.misses++;
      return undefined;
    }

    // Check content hash if provided
    if (content && entry.contentHash !== hashContent(content)) {
      this.cache.delete(key);
      this.stats.misses++;
      return undefined;
    }

    // Update LRU timestamp
    entry.lastAccess = Date.now();
    this.stats.hits++;

    return entry.height;
  }

  /**
   * Set cached height for an item
   */
  set(key: string, height: number, content?: string): void {
    // Evict oldest entries if at capacity
    if (this.cache.size >= this.maxSize) {
      this.evictOldest();
    }

    this.cache.set(key, {
      height,
      contentHash: content ? hashContent(content) : "",
      lastAccess: Date.now(),
    });
  }

  /**
   * Check if height is cached for an item
   */
  has(key: string): boolean {
    return this.cache.has(key);
  }

  /**
   * Remove cached height for an item
   */
  delete(key: string): boolean {
    return this.cache.delete(key);
  }

  /**
   * Clear all cached heights
   */
  clear(): void {
    this.cache.clear();
    this.stats = { hits: 0, misses: 0 };
  }

  /**
   * Get cache statistics
   */
  getStats(): HeightCacheStats {
    const total = this.stats.hits + this.stats.misses;
    return {
      ...this.stats,
      size: this.cache.size,
      hitRate: total > 0 ? (this.stats.hits / total) * 100 : 0,
    };
  }

  /**
   * Get default height for unmeasured items
   */
  getDefaultHeight(): number {
    return this.defaultHeight;
  }

  /**
   * Estimate height based on content length
   */
  estimateHeight(content: string): number {
    // Base height for empty content
    if (!content) return this.defaultHeight;

    // Estimate based on content characteristics
    const lines = content.split("\n").length;
    const chars = content.length;

    // Rough estimation: ~20px per line, ~15 chars per line
    const estimatedLines = Math.max(lines, Math.ceil(chars / 50));
    const lineHeight = 20;
    const padding = 24; // Top + bottom padding

    return Math.max(this.defaultHeight, estimatedLines * lineHeight + padding);
  }

  /**
   * Batch get heights for multiple items
   */
  batchGet(keys: string[]): Map<string, number | undefined> {
    const results = new Map<string, number | undefined>();
    for (const key of keys) {
      results.set(key, this.get(key));
    }
    return results;
  }

  /**
   * Batch set heights for multiple items
   */
  batchSet(items: Array<{ key: string; height: number; content?: string }>): void {
    for (const item of items) {
      this.set(item.key, item.height, item.content);
    }
  }

  /**
   * Evict the oldest entry from the cache
   */
  private evictOldest(): void {
    let oldestKey: string | undefined;
    let oldestTime = Infinity;

    for (const [key, entry] of this.cache) {
      if (entry.lastAccess < oldestTime) {
        oldestTime = entry.lastAccess;
        oldestKey = key;
      }
    }

    if (oldestKey) {
      this.cache.delete(oldestKey);
    }
  }
}

// ============ Global Cache Instance ============

// Singleton instance for shared cache across components
let globalHeightCache: HeightCache | null = null;

/**
 * Get the global height cache instance
 */
export function getGlobalHeightCache(): HeightCache {
  if (!globalHeightCache) {
    globalHeightCache = new HeightCache({
      maxSize: 1000,
      defaultHeight: 80,
    });
  }
  return globalHeightCache;
}

/**
 * Create a new height cache instance
 */
export function createHeightCache(options?: HeightCacheOptions): HeightCache {
  return new HeightCache(options);
}

// ============ React Hook ============

import { useRef, useCallback, useMemo } from "react";

/**
 * React hook for height caching in virtual lists
 */
export function useHeightCache(options?: HeightCacheOptions) {
  const cacheRef = useRef<HeightCache | null>(null);

  // Initialize cache lazily
  if (!cacheRef.current) {
    cacheRef.current = new HeightCache(options);
  }

  const cache = cacheRef.current;

  const getHeight = useCallback(
    (key: string, content?: string) => cache.get(key, content),
    [cache]
  );

  const setHeight = useCallback(
    (key: string, height: number, content?: string) =>
      cache.set(key, height, content),
    [cache]
  );

  const estimateHeight = useCallback(
    (content: string) => cache.estimateHeight(content),
    [cache]
  );

  const clear = useCallback(() => cache.clear(), [cache]);

  const getStats = useCallback(() => cache.getStats(), [cache]);

  return useMemo(
    () => ({
      getHeight,
      setHeight,
      estimateHeight,
      clear,
      getStats,
      defaultHeight: cache.getDefaultHeight(),
    }),
    [getHeight, setHeight, estimateHeight, clear, getStats, cache]
  );
}

export default HeightCache;
