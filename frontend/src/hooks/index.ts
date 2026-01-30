/**
 * Hooks Index
 *
 * Exports all custom React hooks.
 */

export { useAgentExecution, type UseAgentExecutionReturn } from './useAgentExecution';
export { useQuickActions, type UseQuickActionsReturn } from './useQuickActions';
export { usePlatformChat } from './usePlatformChat';
export { useLocale } from './useLocale';

// API and loading management
export {
  useApiCall,
  useApiGet,
  useApiMutation,
  type UseApiCallOptions,
  type UseApiCallState,
  type UseApiCallActions,
  type UseApiCallReturn,
} from './useApiCall';

export {
  useLoadingState,
  useSimpleLoading,
  useLoadingWithTimeout,
  type LoadingItem,
  type UseLoadingStateOptions,
  type UseLoadingStateReturn,
} from './useLoadingState';

// Request caching and SWR
export {
  useRequestCache,
  useCachedQuery,
  useDedupedRequest,
  prefetch,
  invalidateCache,
  clearCache,
  getCacheStats,
  generateCacheKey,
  globalCache,
  CacheProvider,
  useCacheConfig,
  type CacheEntry,
  type RequestCacheOptions,
  type UseRequestCacheResult,
  type CachedQueryOptions,
} from './useRequestCache';

// Lazy loading and preloading
export {
  createLazyComponent,
  useLazyLoad,
  useLazyImage,
  useRoutePreload,
  usePreloadOnInteraction,
  preloadManager,
  Lazy3D,
  addCriticalPreloads,
  LazyLoadWrapper,
  type LazyLoadOptions,
  type UseLazyLoadOptions,
  type LazyImageOptions,
  type PreloadableComponent,
  type RoutePreloadConfig,
} from './useLazyLoad';

// Memory monitoring
export {
  useMemoryMonitor,
  formatBytes,
  type MemoryStats,
  type UseMemoryMonitorOptions,
  type UseMemoryMonitorReturn,
} from './useMemoryMonitor';

// Mobile and responsive
export {
  useMobile,
  useMediaQuery,
  useBreakpoint,
  useMobileDrawer,
  useSwipeGesture,
  BREAKPOINTS,
  type Breakpoint,
} from './useMobile';

// Permission checking
export {
  usePermission,
  useAnyPermission,
  useAllPermissions,
  useRole,
  useAnyRole,
  useUserPermissions,
  usePermissions,
} from './usePermission';

// Optimistic updates
export {
  useOptimisticUpdate,
  useBatchOptimisticUpdate,
  type OptimisticState,
  type UseOptimisticUpdateResult,
  type UseBatchOptimisticUpdateResult,
} from './useOptimisticUpdate';

// Cross-tab synchronization
export {
  useCrossTabSync,
  type CrossTabSyncOptions,
  type CrossTabMessage,
  type UseCrossTabSyncResult,
} from './useCrossTabSync';

// State consistency checking
export {
  useStateConsistency,
  useStateSync,
  useStateRecovery,
  type UseStateConsistencyOptions,
  type UseStateConsistencyResult,
  type UseStateSyncOptions,
  type UseStateSyncResult,
  type UseStateRecoveryOptions,
  type UseStateRecoveryResult,
} from './useStateConsistency';

// UI interaction hooks
export { useClickOutside } from './useClickOutside';

// Graph visualization hooks
export { useGraphDrag } from './useGraphDrag';
