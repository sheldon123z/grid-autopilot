/**
 * Network Utilities Index
 *
 * 网络相关工具导出
 */

export {
  retryFetch,
  createRetryFetch,
  apiRetryFetch,
  uploadRetryFetch,
  streamRetryFetch,
  RetryError,
  type RetryOptions,
  type RetryFetchResult,
} from "./retryFetch";

export {
  WebSocketManager,
  type ConnectionState,
  type WebSocketManagerOptions,
  type WebSocketManagerEvents,
} from "./WebSocketManager";

export {
  useNetworkStatus,
  type NetworkStatus,
  type NetworkEffectiveType,
} from "./useNetworkStatus";

export {
  OfflineQueue,
  type QueuedMessage,
  type OfflineQueueOptions,
  type OfflineQueueEvents,
} from "./OfflineQueue";

export {
  RequestCache,
  requestCache,
  useCachedFetch,
  type CacheEntry,
  type RequestCacheOptions,
  type CachedFetchOptions,
  type CacheStats,
  type UseCachedFetchOptions,
  type UseCachedFetchResult,
} from "./RequestCache";
