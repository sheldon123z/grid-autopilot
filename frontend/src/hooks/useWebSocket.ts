/**
 * Generic WebSocket hook with auto-reconnect and degraded mode support.
 *
 * Features:
 * - Automatic reconnection with exponential backoff
 * - Connection state tracking
 * - Degraded mode with background retry
 * - Type-safe message handling
 */

import { useCallback, useEffect, useRef, useState } from 'react';

export type WebSocketState =
  | 'connecting'
  | 'connected'
  | 'disconnected'
  | 'degraded';

export interface WebSocketOptions {
  /** URL to connect to */
  url: string;
  /** Callback when a message is received */
  onMessage?: (data: unknown) => void;
  /** Callback when connection is established */
  onOpen?: () => void;
  /** Callback when connection is closed */
  onClose?: (event: CloseEvent) => void;
  /** Callback when an error occurs */
  onError?: (error: Event) => void;
  /** Callback when state changes */
  onStateChange?: (state: WebSocketState) => void;
  /** Maximum reconnection attempts before degraded mode (default: 5) */
  maxReconnectAttempts?: number;
  /** Initial reconnect delay in ms (default: 1000) */
  initialReconnectDelay?: number;
  /** Maximum reconnect delay in ms (default: 16000) */
  maxReconnectDelay?: number;
  /** Background retry interval in degraded mode in ms (default: 300000 = 5 min) */
  degradedRetryInterval?: number;
  /** Auto-connect on mount (default: true) */
  autoConnect?: boolean;
  /** Protocols to use */
  protocols?: string | string[];
}

export interface WebSocketHookResult {
  /** Current connection state */
  state: WebSocketState;
  /** Send a message (JSON serialized) */
  send: (data: unknown) => boolean;
  /** Send a raw string message */
  sendRaw: (data: string) => boolean;
  /** Manually connect */
  connect: () => void;
  /** Manually disconnect */
  disconnect: () => void;
  /** Whether the connection is usable */
  isConnected: boolean;
  /** Whether in degraded mode */
  isDegraded: boolean;
  /** Number of reconnection attempts */
  reconnectAttempts: number;
}

export function useWebSocket(options: WebSocketOptions): WebSocketHookResult {
  const {
    url,
    onMessage,
    onOpen,
    onClose,
    onError,
    onStateChange,
    maxReconnectAttempts = 5,
    initialReconnectDelay = 1000,
    maxReconnectDelay = 16000,
    degradedRetryInterval = 300000, // 5 minutes
    autoConnect = true,
    protocols,
  } = options;

  const [state, setState] = useState<WebSocketState>('disconnected');
  const [reconnectAttempts, setReconnectAttempts] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const degradedRetryTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);
  const manualDisconnectRef = useRef(false);

  // Update state and notify
  const updateState = useCallback(
    (newState: WebSocketState) => {
      if (mountedRef.current) {
        setState(newState);
        onStateChange?.(newState);
      }
    },
    [onStateChange]
  );

  // Clear all timeouts
  const clearTimeouts = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    if (degradedRetryTimeoutRef.current) {
      clearTimeout(degradedRetryTimeoutRef.current);
      degradedRetryTimeoutRef.current = null;
    }
  }, []);

  // Calculate reconnect delay with exponential backoff
  const getReconnectDelay = useCallback(
    (attempt: number): number => {
      const delay = initialReconnectDelay * Math.pow(2, attempt);
      return Math.min(delay, maxReconnectDelay);
    },
    [initialReconnectDelay, maxReconnectDelay]
  );

  // Schedule reconnection
  const scheduleReconnect = useCallback(
    (attempt: number) => {
      if (!mountedRef.current || manualDisconnectRef.current) return;

      if (attempt >= maxReconnectAttempts) {
        // Enter degraded mode
        updateState('degraded');
        console.warn(
          `WebSocket: Max reconnection attempts (${maxReconnectAttempts}) reached. Entering degraded mode.`
        );

        // Schedule background retry
        degradedRetryTimeoutRef.current = setTimeout(() => {
          if (mountedRef.current && !manualDisconnectRef.current) {
            console.log('WebSocket: Attempting background reconnect from degraded mode');
            setReconnectAttempts(0);
            connect();
          }
        }, degradedRetryInterval);
        return;
      }

      const delay = getReconnectDelay(attempt);
      console.log(`WebSocket: Reconnecting in ${delay}ms (attempt ${attempt + 1}/${maxReconnectAttempts})`);

      reconnectTimeoutRef.current = setTimeout(() => {
        if (mountedRef.current && !manualDisconnectRef.current) {
          connect();
        }
      }, delay);
    },
    [maxReconnectAttempts, degradedRetryInterval, getReconnectDelay, updateState]
  );

  // Connect to WebSocket
  const connect = useCallback(() => {
    // Clean up existing connection
    if (wsRef.current) {
      wsRef.current.onclose = null;
      wsRef.current.onerror = null;
      wsRef.current.onmessage = null;
      wsRef.current.onopen = null;
      if (wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.close();
      }
      wsRef.current = null;
    }

    clearTimeouts();
    manualDisconnectRef.current = false;
    updateState('connecting');

    try {
      const ws = new WebSocket(url, protocols);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!mountedRef.current) return;
        console.log('WebSocket: Connected');
        setReconnectAttempts(0);
        updateState('connected');
        onOpen?.();
      };

      ws.onclose = (event) => {
        if (!mountedRef.current) return;
        console.log(`WebSocket: Closed (code=${event.code}, reason=${event.reason})`);

        if (manualDisconnectRef.current) {
          updateState('disconnected');
        } else {
          updateState('disconnected');
          setReconnectAttempts((prev) => {
            const newAttempts = prev + 1;
            scheduleReconnect(newAttempts);
            return newAttempts;
          });
        }

        onClose?.(event);
      };

      ws.onerror = (error) => {
        if (!mountedRef.current) return;
        console.error('WebSocket: Error', error);
        onError?.(error);
      };

      ws.onmessage = (event) => {
        if (!mountedRef.current) return;
        try {
          const data = JSON.parse(event.data);
          onMessage?.(data);
        } catch {
          // Not JSON, pass raw data
          onMessage?.(event.data);
        }
      };
    } catch (error) {
      console.error('WebSocket: Failed to create connection', error);
      updateState('disconnected');
      setReconnectAttempts((prev) => {
        const newAttempts = prev + 1;
        scheduleReconnect(newAttempts);
        return newAttempts;
      });
    }
  }, [url, protocols, onOpen, onClose, onError, onMessage, clearTimeouts, updateState, scheduleReconnect]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    manualDisconnectRef.current = true;
    clearTimeouts();

    if (wsRef.current) {
      wsRef.current.onclose = null;
      wsRef.current.close(1000, 'Manual disconnect');
      wsRef.current = null;
    }

    setReconnectAttempts(0);
    updateState('disconnected');
  }, [clearTimeouts, updateState]);

  // Send JSON message
  const send = useCallback((data: unknown): boolean => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify(data));
        return true;
      } catch (error) {
        console.error('WebSocket: Failed to send message', error);
        return false;
      }
    }
    return false;
  }, []);

  // Send raw string message
  const sendRaw = useCallback((data: string): boolean => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(data);
        return true;
      } catch (error) {
        console.error('WebSocket: Failed to send raw message', error);
        return false;
      }
    }
    return false;
  }, []);

  // Auto-connect on mount
  useEffect(() => {
    mountedRef.current = true;

    if (autoConnect) {
      connect();
    }

    return () => {
      mountedRef.current = false;
      clearTimeouts();
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close(1000, 'Component unmount');
        wsRef.current = null;
      }
    };
  }, [autoConnect, connect, clearTimeouts]);

  return {
    state,
    send,
    sendRaw,
    connect,
    disconnect,
    isConnected: state === 'connected',
    isDegraded: state === 'degraded',
    reconnectAttempts,
  };
}

export default useWebSocket;
