/**
 * useAgentStream Hook - Multi-Agent Streaming Connection
 *
 * Provides real-time streaming of agent execution events via WebSocket.
 * Supports automatic reconnection, event buffering, and stream cancellation.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useAgentStore } from '@/stores/agentStore';

// Event types from backend
export type AgentEventType =
  | 'connected'
  | 'text'
  | 'tool_call'
  | 'tool_result'
  | 'ui'
  | 'intervention'
  | 'intervention_resolved'
  | 'progress'
  | 'error'
  | 'done'
  | 'cancelled'
  | 'heartbeat';

export interface AgentStreamEvent {
  type: AgentEventType;
  payload: Record<string, unknown>;
  sequence: number;
  timestamp: string;
}

export interface StreamMessage {
  type: 'user_message' | 'intervention_response' | 'cancel_request' | 'ping';
  payload?: Record<string, unknown>;
}

export type ConnectionState = 'disconnected' | 'connecting' | 'connected' | 'error';

export interface UseAgentStreamOptions {
  /** Auto-connect on mount */
  autoConnect?: boolean;
  /** WebSocket URL (default: derived from current host) */
  wsUrl?: string;
  /** Max reconnection attempts */
  maxRetries?: number;
  /** Reconnection delay in ms */
  retryDelay?: number;
  /** Heartbeat interval in ms */
  heartbeatInterval?: number;
}

export interface UseAgentStreamReturn {
  /** Current connection state */
  connectionState: ConnectionState;
  /** Current session ID */
  sessionId: string | null;
  /** Buffered events */
  events: AgentStreamEvent[];
  /** Last error */
  error: Error | null;
  /** Connect to stream */
  connect: () => void;
  /** Disconnect from stream */
  disconnect: () => void;
  /** Send a user message */
  sendMessage: (message: string, context?: Record<string, unknown>) => void;
  /** Submit intervention response */
  submitIntervention: (interventionId: string, option: string, comment?: string) => void;
  /** Cancel current stream */
  cancelStream: () => void;
  /** Clear event buffer */
  clearEvents: () => void;
}

const DEFAULT_OPTIONS: Required<UseAgentStreamOptions> = {
  autoConnect: false,
  wsUrl: '',
  maxRetries: 5,
  retryDelay: 1000,
  heartbeatInterval: 30000,
};

/**
 * Hook for managing multi-agent streaming connections.
 *
 * @example
 * ```tsx
 * const {
 *   connectionState,
 *   events,
 *   connect,
 *   sendMessage,
 * } = useAgentStream({ autoConnect: true });
 *
 * useEffect(() => {
 *   events.forEach(event => {
 *     if (event.type === 'text') {
 *       console.log('Agent:', event.payload.content);
 *     }
 *   });
 * }, [events]);
 * ```
 */
export function useAgentStream(
  options: UseAgentStreamOptions = {}
): UseAgentStreamReturn {
  const opts = { ...DEFAULT_OPTIONS, ...options };

  const [connectionState, setConnectionState] = useState<ConnectionState>('disconnected');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [events, setEvents] = useState<AgentStreamEvent[]>([]);
  const [error, setError] = useState<Error | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const retryCountRef = useRef(0);
  const heartbeatRef = useRef<number | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);

  // Get agent store actions
  const { setAgentPhase, addAgentMessage, setIntervention } = useAgentStore();

  // Build WebSocket URL
  const getWsUrl = useCallback(() => {
    if (opts.wsUrl) return opts.wsUrl;
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/api/v1/agent/stream`;
  }, [opts.wsUrl]);

  // Process incoming event
  const handleEvent = useCallback((event: AgentStreamEvent) => {
    setEvents(prev => [...prev, event]);

    // Update agent store based on event type
    switch (event.type) {
      case 'connected':
        setSessionId(event.payload.session_id as string);
        break;

      case 'progress':
        setAgentPhase(event.payload.phase as string);
        break;

      case 'text':
        addAgentMessage({
          role: 'assistant',
          content: event.payload.content as string,
          agent: event.payload.agent as string,
        });
        break;

      case 'intervention':
        setIntervention({
          id: event.payload.id as string,
          reason: event.payload.reason as string,
          options: event.payload.options as string[],
          context: event.payload.context as Record<string, unknown>,
        });
        break;

      case 'done':
        setAgentPhase('completed');
        break;

      case 'error':
        setError(new Error(event.payload.message as string));
        break;

      case 'cancelled':
        setAgentPhase('cancelled');
        break;
    }
  }, [setAgentPhase, addAgentMessage, setIntervention]);

  // Start heartbeat
  const startHeartbeat = useCallback(() => {
    if (heartbeatRef.current) {
      clearInterval(heartbeatRef.current);
    }
    heartbeatRef.current = window.setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping' }));
      }
    }, opts.heartbeatInterval);
  }, [opts.heartbeatInterval]);

  // Stop heartbeat
  const stopHeartbeat = useCallback(() => {
    if (heartbeatRef.current) {
      clearInterval(heartbeatRef.current);
      heartbeatRef.current = null;
    }
  }, []);

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setConnectionState('connecting');
    setError(null);

    const ws = new WebSocket(getWsUrl());

    ws.onopen = () => {
      setConnectionState('connected');
      retryCountRef.current = 0;
      startHeartbeat();
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as AgentStreamEvent;
        handleEvent(data);
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e);
      }
    };

    ws.onerror = (event) => {
      console.error('WebSocket error:', event);
      setError(new Error('WebSocket connection error'));
      setConnectionState('error');
    };

    ws.onclose = (event) => {
      setConnectionState('disconnected');
      stopHeartbeat();

      // Attempt reconnection if not intentional close
      if (!event.wasClean && retryCountRef.current < opts.maxRetries) {
        const delay = opts.retryDelay * Math.pow(2, retryCountRef.current);
        retryCountRef.current++;

        reconnectTimeoutRef.current = window.setTimeout(() => {
          connect();
        }, delay);
      }
    };

    wsRef.current = ws;
  }, [getWsUrl, handleEvent, startHeartbeat, stopHeartbeat, opts.maxRetries, opts.retryDelay]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    stopHeartbeat();
    retryCountRef.current = opts.maxRetries; // Prevent reconnection

    if (wsRef.current) {
      wsRef.current.close(1000, 'Client disconnect');
      wsRef.current = null;
    }

    setConnectionState('disconnected');
  }, [stopHeartbeat, opts.maxRetries]);

  // Send message
  const sendMessage = useCallback((message: string, context?: Record<string, unknown>) => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) {
      setError(new Error('WebSocket not connected'));
      return;
    }

    const payload: StreamMessage = {
      type: 'user_message',
      payload: { message, ...(context && { context }) },
    };

    wsRef.current.send(JSON.stringify(payload));
  }, []);

  // Submit intervention response
  const submitIntervention = useCallback((
    interventionId: string,
    option: string,
    comment?: string
  ) => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) {
      setError(new Error('WebSocket not connected'));
      return;
    }

    const payload: StreamMessage = {
      type: 'intervention_response',
      payload: {
        intervention_id: interventionId,
        selected_option: option,
        ...(comment && { comment }),
      },
    };

    wsRef.current.send(JSON.stringify(payload));
  }, []);

  // Cancel current stream
  const cancelStream = useCallback(() => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) {
      return;
    }

    const payload: StreamMessage = { type: 'cancel_request' };
    wsRef.current.send(JSON.stringify(payload));
  }, []);

  // Clear event buffer
  const clearEvents = useCallback(() => {
    setEvents([]);
  }, []);

  // Auto-connect on mount
  useEffect(() => {
    if (opts.autoConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [opts.autoConnect, connect, disconnect]);

  return {
    connectionState,
    sessionId,
    events,
    error,
    connect,
    disconnect,
    sendMessage,
    submitIntervention,
    cancelStream,
    clearEvents,
  };
}

export default useAgentStream;
