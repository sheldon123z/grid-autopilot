/**
 * NotificationProvider - WebSocket-based real-time notification context.
 *
 * Features:
 * - WebSocket connection management with automatic reconnection
 * - Exponential backoff: 1s, 2s, 4s, 8s, 16s (max 5 retries)
 * - Fallback polling when WebSocket unavailable (60s interval)
 * - Degraded mode indicator
 * - Integration with executionStore for state sync
 * - Context provider for child components
 */

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import {
  useNotifications,
  type ExecutionUpdatePayload,
  type UseNotificationsResult,
} from '../../hooks/useNotifications';
import { WebSocketState } from '../../hooks/useWebSocket';
import { useExecutionStore } from '../../stores/executionStore';
import { useAuthStore } from '../../stores/authStore';
import { useChatStore } from '../../stores/chatStore';
import { useNetworkStatus } from '../../utils/network/useNetworkStatus';

// Notification context types
export interface NotificationContextValue {
  /** Current WebSocket connection state */
  connectionState: WebSocketState;
  /** Whether in fallback polling mode */
  isPolling: boolean;
  /** Whether connection is degraded (WebSocket unavailable) */
  isDegraded: boolean;
  /** Whether currently connected */
  isConnected: boolean;
  /** Whether device is offline */
  isOffline: boolean;
  /** Number of messages pending in offline queue */
  offlineQueueCount: number;
  /** Subscribe to specific execution IDs */
  subscribe: (executionIds: string[]) => void;
  /** Unsubscribe (receive all updates) */
  unsubscribe: () => void;
  /** Manually trigger a sync */
  syncNow: () => Promise<void>;
  /** Send ping to test connection */
  ping: () => void;
  /** Last error message if any */
  lastError: string | null;
  /** Clear the last error */
  clearError: () => void;
  /** Process offline queue manually */
  processOfflineQueue: () => Promise<void>;
}

const NotificationContext = createContext<NotificationContextValue | null>(null);

// Props for the provider
export interface NotificationProviderProps {
  children: React.ReactNode;
  /** Enable WebSocket connection (default: true) */
  enabled?: boolean;
  /** Custom WebSocket URL (default: auto-detect from API base) */
  wsUrl?: string;
  /** Enable fallback polling (default: true) */
  enableFallbackPolling?: boolean;
  /** Polling interval in ms (default: 60000) */
  pollingInterval?: number;
}

/**
 * Provider component for real-time execution notifications.
 *
 * Wrap your app with this provider to enable WebSocket-based notifications:
 *
 * ```tsx
 * <NotificationProvider>
 *   <App />
 * </NotificationProvider>
 * ```
 */
export function NotificationProvider({
  children,
  enabled = true,
  wsUrl,
  enableFallbackPolling = true,
  pollingInterval = 60000,
}: NotificationProviderProps) {
  const [lastError, setLastError] = useState<string | null>(null);

  // Get auth state
  const { isAuthenticated } = useAuthStore();

  // Get execution store actions
  const loadExecutions = useExecutionStore((state) => state.loadExecutions);

  // Get network status
  const networkStatus = useNetworkStatus();

  // Get chat store offline management
  const setOfflineStatus = useChatStore((state) => state.setOfflineStatus);
  const processOfflineQueue = useChatStore((state) => state.processOfflineQueue);
  const offlineState = useChatStore((state) => state.offline);

  // Sync offline status with network status
  useEffect(() => {
    setOfflineStatus(!networkStatus.isOnline);
  }, [networkStatus.isOnline, setOfflineStatus]);

  // Process offline queue when coming back online
  useEffect(() => {
    if (networkStatus.isOnline && offlineState.pendingCount > 0) {
      processOfflineQueue();
    }
  }, [networkStatus.isOnline, offlineState.pendingCount, processOfflineQueue]);

  // Handle execution update from WebSocket
  const handleExecutionUpdate = useCallback(
    (payload: ExecutionUpdatePayload) => {
      // The executionStore will handle the update when we reload
      // For now, we trigger a full reload to sync state
      // In the future, we could add a more granular update method
      loadExecutions().catch((err) => {
        console.error('Failed to sync executions after WebSocket update:', err);
      });
    },
    [loadExecutions]
  );

  // Handle execution complete from WebSocket
  const handleExecutionComplete = useCallback(
    (payload: ExecutionUpdatePayload) => {
      // Reload executions to get the final state
      loadExecutions().catch((err) => {
        console.error('Failed to sync executions after completion:', err);
      });
    },
    [loadExecutions]
  );

  // Handle connection established
  const handleConnected = useCallback((userId: string) => {
    console.log('WebSocket connected for user:', userId);
    setLastError(null);
  }, []);

  // Handle state change
  const handleStateChange = useCallback((state: WebSocketState) => {
    if (state === 'degraded') {
      console.warn('WebSocket connection degraded, using fallback polling');
    } else if (state === 'connected') {
      setLastError(null);
    }
  }, []);

  // Handle errors
  const handleError = useCallback((message: string) => {
    console.error('WebSocket error:', message);
    setLastError(message);
  }, []);

  // Use the notifications hook
  const notifications = useNotifications({
    wsUrl,
    enableFallbackPolling,
    pollingInterval,
    handlers: {
      onExecutionUpdate: handleExecutionUpdate,
      onExecutionComplete: handleExecutionComplete,
      onConnected: handleConnected,
      onStateChange: handleStateChange,
      onError: handleError,
    },
  });

  // Derived state
  const isDegraded = notifications.connectionState === 'degraded';
  const isConnected = notifications.connectionState === 'connected';

  // Clear error handler
  const clearError = useCallback(() => {
    setLastError(null);
  }, []);

  // Sync on mount if authenticated
  useEffect(() => {
    if (enabled && isAuthenticated) {
      // Initial sync
      loadExecutions().catch(() => undefined);
    }
  }, [enabled, isAuthenticated, loadExecutions]);

  // Build context value
  const contextValue = useMemo<NotificationContextValue>(
    () => ({
      connectionState: notifications.connectionState,
      isPolling: notifications.isPolling,
      isDegraded,
      isConnected,
      isOffline: offlineState.isOffline,
      offlineQueueCount: offlineState.pendingCount,
      subscribe: notifications.subscribe,
      unsubscribe: notifications.unsubscribe,
      syncNow: notifications.syncNow,
      ping: notifications.ping,
      lastError,
      clearError,
      processOfflineQueue,
    }),
    [
      notifications.connectionState,
      notifications.isPolling,
      notifications.subscribe,
      notifications.unsubscribe,
      notifications.syncNow,
      notifications.ping,
      isDegraded,
      isConnected,
      offlineState.isOffline,
      offlineState.pendingCount,
      lastError,
      clearError,
      processOfflineQueue,
    ]
  );

  return (
    <NotificationContext.Provider value={contextValue}>
      {children}
    </NotificationContext.Provider>
  );
}

/**
 * Hook to access notification context.
 *
 * Must be used within a NotificationProvider.
 *
 * ```tsx
 * function MyComponent() {
 *   const { isConnected, isDegraded, syncNow } = useNotificationContext();
 *
 *   return (
 *     <div>
 *       {isDegraded && <span>Using fallback mode</span>}
 *       <button onClick={syncNow}>Refresh</button>
 *     </div>
 *   );
 * }
 * ```
 */
export function useNotificationContext(): NotificationContextValue {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error(
      'useNotificationContext must be used within a NotificationProvider'
    );
  }
  return context;
}

/**
 * Hook to check if notification context is available.
 * Returns null if not within a provider (safe to use outside provider).
 */
export function useNotificationContextSafe(): NotificationContextValue | null {
  return useContext(NotificationContext);
}

export default NotificationProvider;
