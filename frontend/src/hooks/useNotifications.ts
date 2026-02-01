/**
 * Hook for real-time execution notifications via WebSocket.
 *
 * Features:
 * - Subscribe to execution updates
 * - Handle message types (update, complete, error)
 * - Sync with executionStore on reconnect
 * - Fallback polling when WebSocket unavailable
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useWebSocket, WebSocketState } from './useWebSocket';
import { useAuthStore } from '../stores/authStore';

// WebSocket message types
export interface ExecutionUpdatePayload {
  execution_id: string;
  status: string;
  progress?: number;
  title?: string;
  step_title?: string;
  completed_at?: string;
}

export interface WebSocketMessage {
  type:
    | 'connected'
    | 'execution_update'
    | 'execution_complete'
    | 'ping'
    | 'pong'
    | 'subscribed'
    | 'unsubscribed'
    | 'error';
  payload?: ExecutionUpdatePayload | { user_id?: string; message?: string; execution_ids?: string[] };
  timestamp?: string;
}

export interface NotificationHandlers {
  /** Called when an execution update is received */
  onExecutionUpdate?: (payload: ExecutionUpdatePayload) => void;
  /** Called when an execution completes */
  onExecutionComplete?: (payload: ExecutionUpdatePayload) => void;
  /** Called when connected to WebSocket */
  onConnected?: (userId: string) => void;
  /** Called when WebSocket state changes */
  onStateChange?: (state: WebSocketState) => void;
  /** Called when an error occurs */
  onError?: (message: string) => void;
}

export interface UseNotificationsOptions {
  /** WebSocket server URL (default: auto-detect from API base) */
  wsUrl?: string;
  /** Enable fallback polling when WebSocket fails (default: true) */
  enableFallbackPolling?: boolean;
  /** Fallback polling interval in ms (default: 60000 = 60s) */
  pollingInterval?: number;
  /** Specific execution IDs to subscribe to (null = all) */
  subscribeToExecutions?: string[] | null;
  /** Event handlers */
  handlers?: NotificationHandlers;
}

export interface UseNotificationsResult {
  /** Current WebSocket connection state */
  connectionState: WebSocketState;
  /** Whether in fallback polling mode */
  isPolling: boolean;
  /** Subscribe to specific executions */
  subscribe: (executionIds: string[]) => void;
  /** Unsubscribe (receive all updates) */
  unsubscribe: () => void;
  /** Manually trigger a sync */
  syncNow: () => Promise<void>;
  /** Send ping to server */
  ping: () => void;
}

// Build WebSocket URL from API base
function buildWsUrl(token: string): string {
  const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8110';
  const wsProtocol = apiBase.startsWith('https') ? 'wss' : 'ws';
  const wsHost = apiBase.replace(/^https?:\/\//, '');
  return `${wsProtocol}://${wsHost}/ws/notifications?token=${encodeURIComponent(token)}`;
}

export function useNotifications(
  options: UseNotificationsOptions = {}
): UseNotificationsResult {
  const {
    wsUrl,
    enableFallbackPolling = true,
    pollingInterval = 60000,
    subscribeToExecutions = null,
    handlers = {},
  } = options;

  const { accessToken: token, isAuthenticated } = useAuthStore();
  const [isPolling, setIsPolling] = useState(false);
  const pollingIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const mountedRef = useRef(true);

  // Message handler
  const handleMessage = useCallback(
    (data: unknown) => {
      const message = data as WebSocketMessage;

      switch (message.type) {
        case 'connected': {
          const payload = message.payload as { user_id?: string };
          if (payload?.user_id) {
            handlers.onConnected?.(payload.user_id);
          }
          break;
        }

        case 'execution_update': {
          const payload = message.payload as ExecutionUpdatePayload;
          handlers.onExecutionUpdate?.(payload);
          break;
        }

        case 'execution_complete': {
          const payload = message.payload as ExecutionUpdatePayload;
          handlers.onExecutionComplete?.(payload);
          break;
        }

        case 'pong':
          // Heartbeat response, no action needed
          break;

        case 'error': {
          const payload = message.payload as { message?: string };
          handlers.onError?.(payload?.message || 'Unknown error');
          break;
        }

        case 'subscribed':
        case 'unsubscribed':
          // Confirmation messages, no action needed
          break;

        default:
          console.log('Unknown WebSocket message type:', message.type);
      }
    },
    [handlers]
  );

  // Handle state changes
  const handleStateChange = useCallback(
    (state: WebSocketState) => {
      handlers.onStateChange?.(state);

      // Start/stop fallback polling based on state
      if (enableFallbackPolling) {
        if (state === 'degraded') {
          startPolling();
        } else if (state === 'connected') {
          stopPolling();
          // Sync on reconnect
          syncNow();
        }
      }
    },
    [enableFallbackPolling, handlers]
  );

  // Build URL
  const url = wsUrl || (token ? buildWsUrl(token) : '');

  // WebSocket hook
  const ws = useWebSocket({
    url,
    onMessage: handleMessage,
    onStateChange: handleStateChange,
    maxReconnectAttempts: 5,
    initialReconnectDelay: 1000,
    maxReconnectDelay: 16000,
    degradedRetryInterval: 300000, // 5 minutes
    autoConnect: isAuthenticated && !!url,
  });

  // Start fallback polling
  const startPolling = useCallback(() => {
    if (pollingIntervalRef.current || !mountedRef.current) return;

    console.log('Starting fallback polling mode');
    setIsPolling(true);

    // Do initial poll
    pollExecutions();

    // Set up interval
    pollingIntervalRef.current = setInterval(() => {
      if (mountedRef.current) {
        pollExecutions();
      }
    }, pollingInterval);
  }, [pollingInterval]);

  // Stop fallback polling
  const stopPolling = useCallback(() => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
      pollingIntervalRef.current = null;
    }
    setIsPolling(false);
  }, []);

  // Poll executions via REST API
  const pollExecutions = useCallback(async () => {
    if (!token) return;

    try {
      const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8110';
      const response = await fetch(
        `${apiBase}/api/v1/agent/executions?status=running`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        const executions = await response.json();
        // Emit updates for each running execution
        for (const exec of executions) {
          handlers.onExecutionUpdate?.({
            execution_id: exec.execution_id,
            status: exec.status,
            progress: exec.progress?.percentage,
            title: exec.title,
            step_title: exec.progress?.step_title,
          });
        }
      }
    } catch (error) {
      console.error('Polling failed:', error);
    }
  }, [token, handlers]);

  // Sync state via REST API (on reconnect)
  const syncNow = useCallback(async () => {
    await pollExecutions();
  }, [pollExecutions]);

  // Subscribe to specific executions
  const subscribe = useCallback(
    (executionIds: string[]) => {
      ws.send({
        type: 'subscribe',
        payload: { execution_ids: executionIds },
      });
    },
    [ws]
  );

  // Unsubscribe (receive all)
  const unsubscribe = useCallback(() => {
    ws.send({ type: 'unsubscribe' });
  }, [ws]);

  // Send ping
  const ping = useCallback(() => {
    ws.send({ type: 'ping' });
  }, [ws]);

  // Apply initial subscription
  useEffect(() => {
    if (ws.isConnected && subscribeToExecutions) {
      subscribe(subscribeToExecutions);
    }
  }, [ws.isConnected, subscribeToExecutions, subscribe]);

  // Cleanup on unmount
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      stopPolling();
    };
  }, [stopPolling]);

  return {
    connectionState: ws.state,
    isPolling,
    subscribe,
    unsubscribe,
    syncNow,
    ping,
  };
}

export default useNotifications;
