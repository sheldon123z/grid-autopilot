/**
 * useQueryHistory Hook
 *
 * Manages Cypher query history with localStorage persistence.
 * Provides methods to add, remove, and retrieve query history.
 */

import { useState, useCallback, useEffect } from 'react';

// ============================================
// Types
// ============================================

export interface QueryHistoryItem {
  /** The Cypher query string */
  query: string;
  /** When the query was executed */
  timestamp: number;
  /** Execution time in ms (optional) */
  executionTime?: number;
  /** Number of results returned (optional) */
  resultCount?: number;
}

export interface UseQueryHistoryOptions {
  /** Storage key for localStorage (default: 'cypher-query-history') */
  storageKey?: string;
  /** Maximum number of queries to store (default: 20) */
  maxItems?: number;
}

export interface UseQueryHistoryResult {
  /** List of query history items (most recent first) */
  history: QueryHistoryItem[];
  /** Add a query to history */
  addQuery: (query: string, metadata?: { executionTime?: number; resultCount?: number }) => void;
  /** Remove a query from history by index */
  removeQuery: (index: number) => void;
  /** Clear all history */
  clearHistory: () => void;
  /** Get the most recent query */
  getLastQuery: () => string | null;
  /** Check if a query exists in history */
  hasQuery: (query: string) => boolean;
}

// ============================================
// Constants
// ============================================

const DEFAULT_STORAGE_KEY = 'cypher-query-history';
const DEFAULT_MAX_ITEMS = 20;

// ============================================
// Hook Implementation
// ============================================

/**
 * Hook for managing Cypher query history with localStorage persistence
 *
 * @example
 * ```tsx
 * function QueryPanel() {
 *   const { history, addQuery, removeQuery } = useQueryHistory();
 *
 *   const handleExecute = (query: string) => {
 *     // Execute query...
 *     addQuery(query, { executionTime: 23 });
 *   };
 *
 *   return (
 *     <div>
 *       <QueryEditor onExecute={handleExecute} />
 *       <QueryHistoryList
 *         items={history}
 *         onSelect={(item) => setQuery(item.query)}
 *         onRemove={removeQuery}
 *       />
 *     </div>
 *   );
 * }
 * ```
 */
export function useQueryHistory(
  options: UseQueryHistoryOptions = {}
): UseQueryHistoryResult {
  const {
    storageKey = DEFAULT_STORAGE_KEY,
    maxItems = DEFAULT_MAX_ITEMS,
  } = options;

  // Initialize state from localStorage
  const [history, setHistory] = useState<QueryHistoryItem[]>(() => {
    if (typeof window === 'undefined') return [];

    try {
      const stored = localStorage.getItem(storageKey);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed)) {
          return parsed.slice(0, maxItems);
        }
      }
    } catch (error) {
      console.warn('Failed to load query history from localStorage:', error);
    }

    return [];
  });

  // Persist to localStorage when history changes
  useEffect(() => {
    if (typeof window === 'undefined') return;

    try {
      localStorage.setItem(storageKey, JSON.stringify(history));
    } catch (error) {
      console.warn('Failed to save query history to localStorage:', error);
    }
  }, [history, storageKey]);

  /**
   * Add a query to history
   * If the same query exists, move it to the top
   */
  const addQuery = useCallback(
    (
      query: string,
      metadata?: { executionTime?: number; resultCount?: number }
    ) => {
      const trimmedQuery = query.trim();
      if (!trimmedQuery) return;

      setHistory((prev) => {
        // Remove duplicate if exists
        const filtered = prev.filter(
          (item) => item.query.trim() !== trimmedQuery
        );

        // Add new item at the beginning
        const newItem: QueryHistoryItem = {
          query: trimmedQuery,
          timestamp: Date.now(),
          executionTime: metadata?.executionTime,
          resultCount: metadata?.resultCount,
        };

        // Limit to maxItems
        return [newItem, ...filtered].slice(0, maxItems);
      });
    },
    [maxItems]
  );

  /**
   * Remove a query from history by index
   */
  const removeQuery = useCallback((index: number) => {
    setHistory((prev) => {
      if (index < 0 || index >= prev.length) return prev;
      return [...prev.slice(0, index), ...prev.slice(index + 1)];
    });
  }, []);

  /**
   * Clear all history
   */
  const clearHistory = useCallback(() => {
    setHistory([]);
  }, []);

  /**
   * Get the most recent query
   */
  const getLastQuery = useCallback((): string | null => {
    return history.length > 0 ? history[0].query : null;
  }, [history]);

  /**
   * Check if a query exists in history
   */
  const hasQuery = useCallback(
    (query: string): boolean => {
      const trimmedQuery = query.trim();
      return history.some((item) => item.query.trim() === trimmedQuery);
    },
    [history]
  );

  return {
    history,
    addQuery,
    removeQuery,
    clearHistory,
    getLastQuery,
    hasQuery,
  };
}

// ============================================
// Utility Functions
// ============================================

/**
 * Format timestamp for display
 */
export function formatQueryTimestamp(timestamp: number): string {
  const now = Date.now();
  const diff = now - timestamp;

  // Less than 1 minute
  if (diff < 60 * 1000) {
    return '刚刚';
  }

  // Less than 1 hour
  if (diff < 60 * 60 * 1000) {
    const minutes = Math.floor(diff / (60 * 1000));
    return `${minutes}分钟前`;
  }

  // Less than 24 hours
  if (diff < 24 * 60 * 60 * 1000) {
    const hours = Math.floor(diff / (60 * 60 * 1000));
    return `${hours}小时前`;
  }

  // Less than 7 days
  if (diff < 7 * 24 * 60 * 60 * 1000) {
    const days = Math.floor(diff / (24 * 60 * 60 * 1000));
    return `${days}天前`;
  }

  // Older than 7 days - show date
  return new Date(timestamp).toLocaleDateString('zh-CN', {
    month: 'short',
    day: 'numeric',
  });
}

/**
 * Truncate query for display
 */
export function truncateQuery(query: string, maxLength: number = 50): string {
  const trimmed = query.trim().replace(/\s+/g, ' ');
  if (trimmed.length <= maxLength) return trimmed;
  return trimmed.slice(0, maxLength - 3) + '...';
}

export default useQueryHistory;
